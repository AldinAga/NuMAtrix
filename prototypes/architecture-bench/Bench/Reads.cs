using System.Data.Common;
using System.Diagnostics;
using FirebirdSql.Data.FirebirdClient;

namespace Bench;

/// <summary>Read questions B-01, B-03, B-04 and B-07 of the benchmark plan, plus search, item card and sales analysis.</summary>
public static class Reads
{
    public sealed record Query(string Name, string Design, string Text, Func<Rng, int, (string, object)[]> Args);

    static DateTime Day(int year, int month, int day = 1) => new(year, month, day);
    static int Location(Rng r) => r.Skewed(Generator.LocationCount, 2);
    static int BusyItem(Rng r) => r.Skewed(Generator.ItemCount, 2.5);
    static (string, object)[] Month(Rng r, int firstYear, params (string, object)[] more)
    {
        var from = Day(r.Between(firstYear, Generator.LastYear), r.Between(1, 12));
        return [("d1", from), ("d2", from.AddMonths(1).AddDays(-1)), .. more];
    }
    static (string, object)[] Year(Rng r, int firstYear, params (string, object)[] more)
    {
        int year = r.Between(firstYear, Generator.LastYear);
        return [("d1", Day(year, 1)), ("d2", Day(year, 12, 31)), .. more];
    }

    static IEnumerable<Query> Pair(string name, string neu, string legacy, Func<Rng, int, (string, object)[]> args) =>
        [new(name, "new", neu, args), new(name, "legacy", legacy, args)];

    const string Vat = "select vat_rate, count(*), sum(base), sum(vat) from {0} where book_date between @d1 and @d2 group by vat_rate order by vat_rate";
    const string Card = "select id, entry_date, debit, credit, sum(debit - credit) over (order by entry_date, id) from {0} where account = @account and entry_date between @d1 and @d2 order by entry_date, id";
    const string Trial = "select account, sum(debit), sum(credit) from {0} where entry_date between @d1 and @d2 group by account order by account";

    public static readonly Query[] All =
    [
        .. Pair("document-list-month",
            "select d.id, d.doc_date, d.doc_no, d.kind_id, p.name, p.town, d.total_net, d.total_vat, d.note from n_document d join partners p on p.id = d.partner_id where d.location_id = @loc and d.doc_date between @d1 and @d2 order by d.location_id desc, d.doc_date desc, d.id desc fetch first 200 rows only",
            "select d.id, d.doc_date, d.doc_no, d.kind_id, p.name, p.town, d.total_net, d.total_vat, d.note from l_header d join partners p on p.id = d.partner_id where d.location_id = @loc and d.doc_date between @d1 and @d2 order by d.location_id desc, d.doc_date desc, d.id desc fetch first 200 rows only",
            (r, y) => Month(r, y, ("loc", Location(r)))),
        .. Pair("stock-at-location",
            "select i.id, i.code, i.name, b.qty, i.price from n_balance b join items i on i.id = b.item_id where b.location_id = @loc and b.qty <> 0 order by i.id",
            "select i.id, i.code, i.name, b.qty, i.price from l_stock b join items i on i.id = b.item_id where b.location_id = @loc and b.qty <> 0 order by i.id",
            (r, _) => [("loc", Location(r))]),
        .. Pair("balance-from-history",
            "select count(*), sum(qty) from n_movement where item_id = @item and location_id = @loc",
            "select count(*), sum(l.qty_in - l.qty_out) from l_line l join l_header h on h.id = l.header_id where l.item_id = @item and h.location_id = @loc and h.kind_id <= 4",
            (r, _) => [("item", BusyItem(r)), ("loc", Location(r))]),
        new("item-card-year", "new",
            "select id, move_date, qty, amount, sum(qty) over (order by move_date, id) from n_movement where item_id = @item and location_id = @loc and move_date between @d1 and @d2 order by move_date, id",
            (r, y) => Year(r, y, ("item", r.Between(1, 50)), ("loc", r.Between(1, 5)))),
        .. Pair("vat-book-month", string.Format(Vat, "n_salesbook"), string.Format(Vat, "l_salesbook"), (r, y) => Month(r, y)),
        .. Pair("vat-book-year", string.Format(Vat, "n_salesbook"), string.Format(Vat, "l_salesbook"), (r, y) => Year(r, y)),
        .. Pair("account-card-month", string.Format(Card, "n_entry"), string.Format(Card, "l_entry"), (r, y) => Month(r, y, ("account", "2040"))),
        .. Pair("trial-balance-year", string.Format(Trial, "n_entry"), string.Format(Trial, "l_entry"), (r, y) => Year(r, y)),
        .. Pair("sales-analysis-year",
            "select i.group_id, d.location_id, extract(month from d.doc_date) as m, sum(l.value_net), sum(l.value_net - l.qty * l.cost) from n_document d join n_line l on l.document_id = d.id join items i on i.id = l.item_id where d.doc_date between @d1 and @d2 and d.kind_id in (1, 2) group by i.group_id, d.location_id, extract(month from d.doc_date) order by 1, 2, 3",
            "select i.group_id, d.location_id, extract(month from d.doc_date) as m, sum(l.value_net), sum(l.value_net - l.qty_out * l.cost) from l_header d join l_line l on l.header_id = d.id join items i on i.id = l.item_id where d.doc_date between @d1 and @d2 and d.kind_id in (1, 2) group by i.group_id, d.location_id, extract(month from d.doc_date) order by 1, 2, 3",
            (r, y) => Year(r, y)),
        new("item-search", "new",
            "select id, code, name, price from items where name like @q order by id fetch first 50 rows only",
            (r, _) => [("q", $"%{r.Between(100, 9999)}%")]),
    ];

    public static void Run(Engine engine, int scale, Recorder recorder, int repetitions, string only, string variant = "warm")
    {
        string db = $"s{scale}";
        using var con = engine.Open(db);
        foreach (var q in All.Where(q => scale == 1 || q.Design == "new").Where(q => only == "" || q.Name == only))
        {
            // The two yearly reports take up to a second or more each; 30 samples are enough for them.
            int count = q.Name is "sales-analysis-year" or "trial-balance-year" ? Math.Min(30, repetitions) : repetitions;
            var rng = new Rng(7);
            var args = Enumerable.Range(0, count).Select(_ => q.Args(rng, Generator.LastYear - scale + 1)).ToArray();
            using var cmd = Sql.Command(con, q.Text, null, args[0]);
            cmd.Prepare();
            // One unmeasured pass fills the caches; the measured pass repeats the same parameters.
            var results = new List<object[]>[count];
            for (int i = 0; i < count; i++) results[i] = Execute(con, cmd, args[i]);
            var ms = new double[count];
            for (int i = 0; i < count; i++) ms[i] = Recorder.Time(() => Execute(con, cmd, args[i]));
            recorder.Add(engine.Name, db, q.Design, q.Name, variant, ms,
                $"rows={results.Sum(r => r.Count)} digest={Digest.Of(results.SelectMany(r => r))}");
        }
    }

    /// <summary>Does an index that starts with the date help the yearly analysis? Expects a freshly loaded database.</summary>
    public static void DateIndex(Engine engine, int scale, Recorder recorder)
    {
        void Change(string sql) { using var con = engine.Open($"s{scale}"); Sql.Run(con, sql); }
        Run(engine, scale, recorder, 30, "sales-analysis-year", "without-date-index");
        Change("create index ix_n_document_date on n_document (doc_date)");
        if (!engine.IsFirebird) Change("analyze n_document");
        Run(engine, scale, recorder, 30, "sales-analysis-year", "with-date-index");
        Plans(engine, scale, "sales-analysis-year");
        Change("drop index ix_n_document_date");
    }

    /// <summary>First execution after the server and the operating system lost their caches, one restart per sample.</summary>
    public static void Cold(Engine engine, int scale, Recorder recorder, int repetitions, string enginesScript)
    {
        string db = $"s{scale}";
        foreach (string name in new[] { "document-list-month", "stock-at-location", "account-card-month", "sales-analysis-year" })
        {
            var q = All.Single(q => q.Name == name && q.Design == "new");
            var rng = new Rng(7);
            var ms = new double[repetitions];
            for (int i = 0; i < repetitions; i++)
            {
                var args = q.Args(rng, Generator.LastYear - scale + 1);
                using (var restart = Process.Start(enginesScript, ["restart-cold", engine.Name]))
                {
                    restart.WaitForExit();
                    if (restart.ExitCode != 0) throw new InvalidOperationException("restart failed");
                }
                using var con = engine.Open(db);
                using var cmd = Sql.Command(con, q.Text, null, args);
                ms[i] = Recorder.Time(() => Execute(con, cmd, args));
            }
            recorder.Add(engine.Name, db, "new", name, "cold", ms);
        }
    }

    /// <summary>A digest of every value in every row, table by table; equal text means the restored copy holds the same data.</summary>
    public static void Fingerprint(Engine engine, string db)
    {
        var tables = Schema.Common.Concat(Schema.New).ToArray();
        var lines = new string[tables.Length];
        Parallel.For(0, tables.Length, new ParallelOptions { MaxDegreeOfParallelism = 4 }, i =>
        {
            using var con = engine.Open(db);
            string key = tables[i].Columns[0].Name == "id" ? "1" : "1, 2, 3";
            using var cmd = Sql.Command(con, $"select * from {tables[i].Name} order by {key}", null);
            long rows = 0;
            string digest = Digest.Of(Stream());
            lines[i] = $"{tables[i].Name} rows={rows} {digest}";

            IEnumerable<object[]> Stream()
            {
                using var reader = cmd.ExecuteReader();
                var row = new object[reader.FieldCount];
                while (reader.Read()) { reader.GetValues(row); rows++; yield return row; }
            }
        });
        foreach (string line in lines) Console.WriteLine(line);
    }

    /// <summary>How each engine answers each question, to explain the times.</summary>
    public static void Plans(Engine engine, int scale, string only = "")
    {
        using var con = engine.Open($"s{scale}");
        foreach (var q in All.Where(q => q.Design == "new" && (only == "" || q.Name == only)))
        {
            var args = q.Args(new Rng(7), Generator.LastYear - scale + 1);
            Console.WriteLine($"-- {engine.Name} s{scale} {q.Name}");
            if (engine.IsFirebird)
            {
                using var tx = Engine.Begin(con);
                using var cmd = (FbCommand)Sql.Command(con, q.Text, tx, args);
                cmd.Prepare();
                Console.WriteLine(cmd.GetCommandPlan().Trim());
            }
            else foreach (var row in Sql.Rows(con, "explain (costs off) " + q.Text, null, args)) Console.WriteLine(row[0]);
        }
    }

    static List<object[]> Execute(DbConnection con, DbCommand cmd, (string, object)[] args)
    {
        using var tx = Engine.Begin(con);
        cmd.Transaction = tx;
        foreach (var (name, value) in args) cmd.Parameters[name].Value = value;
        var rows = Sql.Rows(cmd);
        tx.Commit();
        return rows;
    }
}
