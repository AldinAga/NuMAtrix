using Npgsql;

namespace Bench;

/// <summary>ADR-0006: one-way copy from a legacy-shaped Firebird 3 database into PostgreSQL, with reconciliation.</summary>
public static class Feed
{
    public static void Run(Recorder recorder)
    {
        Engine source = Engine.Get("fb3"), target = Engine.Get("pg18");
        using var from = source.Open("s1");
        using var to = (NpgsqlConnection)target.Open("s1");
        Sql.Run(to, "drop table if exists feed_line");
        Sql.Run(to, "drop table if exists feed_staging");
        Sql.Run(to, "create table feed_line (id bigint primary key, header_id bigint, item_id integer, location_id integer, qty numeric(18,4), amount numeric(18,4))");
        Sql.Run(to, "create unlogged table feed_staging (like feed_line)");
        const string query = "select l.id, l.header_id, l.item_id, h.location_id, l.qty_in - l.qty_out, l.value_net from l_line l join l_header h on h.id = l.header_id where l.id > @after and h.id > 0";

        long copied = 0;
        recorder.Add("fb3-to-pg18", "s1", "feed", "full-copy", "all-lines", [Recorder.Time(() => copied = Copy(0))], $"rows={copied}");
        Console.WriteLine($"after full copy: differences={Differences()}");
        long mark = Convert.ToInt64(Sql.Scalar(to, "select max(id) from feed_line"));
        var rng = new Rng(77);
        for (int i = 0; i < 100; i++) Posting.SaveLegacy(from, Posting.Invent(rng, 3));
        recorder.Add("fb3-to-pg18", "s1", "feed", "copy-new-rows", "300-new-lines", [Recorder.Time(() => copied = Copy(mark))], $"rows={copied}");
        Console.WriteLine($"after copying new rows: differences={Differences()}");
        // An old line changed in the source has no new ID, so copying by ID cannot see it.
        Sql.Run(from, "update l_line set qty_out = qty_out + 1 where id in (1000, 2000, 3000)");
        copied = Copy(Convert.ToInt64(Sql.Scalar(to, "select max(id) from feed_line")));
        long found = 0;
        recorder.Add("fb3-to-pg18", "s1", "feed", "reconcile", "sum-per-item-and-location", [.. Enumerable.Range(0, 5).Select(_ => Recorder.Time(() => found = Differences()))], $"differences={found}");
        Console.WriteLine($"after changing 3 old lines: rows copied by ID={copied}, differences found by reconciliation={found}");

        long Copy(long after)
        {
            Sql.Run(to, "truncate feed_staging");
            long n = 0;
            using (var tx = Engine.Begin(from))
            {
                using var cmd = Sql.Command(from, query, tx, ("after", after));
                using var reader = cmd.ExecuteReader();
                using var writer = to.BeginBinaryImport("copy feed_staging from stdin (format binary)");
                while (reader.Read())
                {
                    writer.StartRow();
                    writer.Write(reader.GetInt64(0)); writer.Write(reader.GetInt64(1)); writer.Write(reader.GetInt32(2));
                    writer.Write(reader.GetInt32(3)); writer.Write(reader.GetDecimal(4)); writer.Write(reader.GetDecimal(5));
                    n++;
                }
                writer.Complete();
            }
            Sql.Run(to, "insert into feed_line select * from feed_staging on conflict (id) do update set qty = excluded.qty, amount = excluded.amount");
            return n;
        }

        long Differences()
        {
            static Dictionary<(int, int), (decimal, decimal)> Sums(System.Data.Common.DbConnection con, string sql) =>
                Sql.Rows(con, sql).ToDictionary(r => (Convert.ToInt32(r[0]), Convert.ToInt32(r[1])), r => (Convert.ToDecimal(r[2]), Convert.ToDecimal(r[3])));
            var a = Sums(from, "select l.item_id, h.location_id, sum(l.qty_in - l.qty_out), sum(l.value_net) from l_line l join l_header h on h.id = l.header_id group by l.item_id, h.location_id");
            var b = Sums(to, "select item_id, location_id, sum(qty), sum(amount) from feed_line group by item_id, location_id");
            return a.Keys.Union(b.Keys).Count(k => a.GetValueOrDefault(k) != b.GetValueOrDefault(k));
        }
    }
}
