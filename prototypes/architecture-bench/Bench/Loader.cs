using System.Data.Common;
using Npgsql;

namespace Bench;

public static class Loader
{
    /// <summary>Writes each table once as CSV for PostgreSQL and once as fixed-width text for Firebird external tables.</summary>
    public static void Generate(int scale)
    {
        // An interrupted run leaves only the temporary folder, so it is never mistaken for complete data.
        string final = Path.Combine(Engine.Exchange, $"s{scale}"), dir = final + ".tmp";
        if (Directory.Exists(dir)) Directory.Delete(dir, true);
        Directory.CreateDirectory(dir);
        bool legacy = scale == 1;
        var tables = Tables(legacy).ToDictionary(t => t.Name);
        var writers = tables.Keys.ToDictionary(n => n, n =>
            (Csv: new StreamWriter(Path.Combine(dir, n + ".csv")), Fixed: new StreamWriter(Path.Combine(dir, n + ".txt"))));
        var counts = tables.Keys.ToDictionary(n => n, _ => 0);
        new Generator(scale).Run(legacy, (name, row) =>
        {
            var (csv, fix) = writers[name];
            var columns = tables[name].Columns;
            if (columns.Length != row.Length) throw new InvalidOperationException(name);
            for (int i = 0; i < row.Length; i++)
            {
                string text = Generator.Text(row[i]);
                if (text.Length > columns[i].Width) throw new InvalidOperationException($"{name}.{columns[i].Name}: {text}");
                if (i > 0) csv.Write(',');
                csv.Write(text);
                fix.Write(text.PadRight(columns[i].Width));
            }
            csv.Write('\n');
            fix.Write('\n');
            counts[name]++;
        });
        foreach (var (csv, fix) in writers.Values) { csv.Dispose(); fix.Dispose(); }
        Directory.Move(dir, final);
        foreach (var (name, count) in counts) Console.WriteLine($"{name},{count}");
    }

    static IEnumerable<Table> Tables(bool legacy) => Schema.Common.Concat(Schema.New).Concat(legacy ? Schema.Legacy : []);

    public static void Load(Engine engine, int scale, Recorder recorder)
    {
        string db = $"s{scale}";
        bool legacy = scale == 1;
        engine.CreateDatabase(db);
        using var con = engine.Open(db);
        foreach (var table in Tables(legacy)) Sql.Run(con, Schema.Create(table));
        double load = Recorder.Time(() => { foreach (var table in Tables(legacy)) Fill(engine, con, db, table); });
        double index = Recorder.Time(() =>
        {
            foreach (string sql in Schema.CommonKeys.Concat(Schema.NewKeys).Concat(Schema.EngineKeys(engine.IsFirebird)).Concat(legacy ? Schema.LegacyKeys : [])) Sql.Run(con, sql);
        });
        foreach (var table in Tables(legacy).Where(t => t.Identity))
        {
            long max = Convert.ToInt64(Sql.Scalar(con, $"select max(id) from {table.Name}"));
            Sql.Run(con, $"alter table {table.Name} alter column id restart with {max + 1}");
        }
        if (legacy) foreach (string sql in Schema.Routines(engine.IsFirebird)) Sql.Run(con, sql);
        // Read every row once: Firebird settles transaction states then, PostgreSQL needs visibility and statistics.
        if (engine.IsFirebird) foreach (var table in Tables(legacy)) Sql.Scalar(con, $"select count(*) from {table.Name}");
        else Sql.Run(con, "vacuum analyze");
        recorder.Add(engine.Name, db, "both", "load", "rows", [load]);
        recorder.Add(engine.Name, db, "both", "load", "keys-and-indexes", [index]);
    }

    static void Fill(Engine engine, DbConnection con, string db, Table t)
    {
        string names = string.Join(", ", t.Columns.Select(c => c.Name).Concat(t.Filler.Select(f => f.Name)));
        string filler = string.Concat(t.Filler.Select(f => ", " + f.Expression));
        string file = Path.Combine(Engine.Exchange, db, t.Name);
        string source;
        if (engine.IsFirebird)
        {
            var external = t.Columns.Select(c => $"{c.Name} char({c.Width}) character set ascii").Append("nl char(1) character set ascii");
            Sql.Run(con, $"create table x_{t.Name} external file '{file}.txt' ({string.Join(", ", external)})");
            source = $"select {string.Join(", ", t.Columns.Select(c => $"cast(trim({c.Name}) as {c.Type}) as {c.Name}"))} from x_{t.Name}";
        }
        else
        {
            Sql.Run(con, $"create temp table x_{t.Name} ({string.Join(", ", t.Columns.Select(c => $"{c.Name} {c.Type}"))})");
            using (var copy = ((NpgsqlConnection)con).BeginTextImport($"copy x_{t.Name} from stdin (format csv)"))
            using (var reader = new StreamReader(file + ".csv"))
            {
                var buffer = new char[1 << 16];
                for (int n; (n = reader.Read(buffer)) > 0;) copy.Write(buffer, 0, n);
            }
            source = $"select * from x_{t.Name}";
        }
        Sql.Run(con, $"insert into {t.Name} ({names}) select e.*{filler} from ({source}) e");
        Sql.Run(con, $"drop table x_{t.Name}");
    }
}
