using System.Data.Common;
using FirebirdSql.Data.FirebirdClient;

namespace Bench;

public sealed record DocumentLine(int ItemId, decimal Qty, decimal Price, decimal Discount);
public sealed record NewDocument(string RequestId, int Kind, int Location, int Partner, DateTime Date, DocumentLine[] Lines);
public sealed record Posted(long Id, int Number, decimal Net, decimal Vat);

/// <summary>Saves one outgoing document. Header, lines, stock, finance entries and sales book are written by every way of saving.</summary>
public static class Posting
{
    public static NewDocument Invent(Rng rng, int lines, string? requestId = null, int? location = null)
    {
        var items = new HashSet<int>();
        while (items.Count < lines) items.Add(rng.Skewed(Generator.ItemCount, 1.5));
        return new NewDocument(requestId ?? Guid.NewGuid().ToString(), Generator.Wholesale, location ?? rng.Skewed(Generator.LocationCount, 2),
            rng.Skewed(Generator.PartnerCount, 2), new DateTime(Generator.LastYear, 12, 31),
            [.. items.Order().Select(i => new DocumentLine(i, rng.Between(1, 6), 1000 + rng.Below(900_000) / 100m, rng.Below(3) * 5))]);
    }

    /// <summary>
    /// New design: number from a locked counter row, lines, stock ledger, balances, finance entries and sales book in one transaction.
    /// <paramref name="batch"/> groups equal statements into one network message where the driver can (not on Firebird 3).
    /// </summary>
    public static Posted Save(DbConnection con, NewDocument doc, bool batch)
    {
        try { return SaveOnce(con, doc, batch); }
        catch (DbException e) when (Engine.IsDuplicate(e))
        {
            // The same request was still being saved when this copy arrived; answer with that document.
            using var tx = Engine.Begin(con);
            return Find(con, tx, doc.RequestId) ?? throw new InvalidOperationException("duplicate key, but not for this request", e);
        }
    }

    static Posted? Find(DbConnection con, DbTransaction tx, string requestId)
    {
        var r = Sql.Rows(con, "select id, doc_no, total_net, total_vat from n_document where request_id = @r", tx, ("r", requestId));
        return r.Count == 0 ? null : new Posted(Convert.ToInt64(r[0][0]), Convert.ToInt32(r[0][1]), (decimal)r[0][2], (decimal)r[0][3]);
    }

    static Posted SaveOnce(DbConnection con, NewDocument doc, bool batch)
    {
        using var tx = Engine.Begin(con);
        if (Find(con, tx, doc.RequestId) is { } saved) return saved;

        // Balances are locked in item order before they are read, so the average cost cannot go stale and two savers cannot deadlock.
        string list = string.Join(',', doc.Lines.Select(l => l.ItemId));
        var balances = Sql.Rows(con, $"select item_id, qty, amount from n_balance where location_id = @loc and item_id in ({list}) order by item_id {Engine.ForUpdate(con)}", tx, ("loc", doc.Location))
            .ToDictionary(r => Convert.ToInt32(r[0]));
        var stock = Sql.Rows(con, $"select id, vat_rate, cost from items where id in ({list})", tx).ToDictionary(r => Convert.ToInt32(r[0]), r =>
        {
            var b = balances[Convert.ToInt32(r[0])];
            return (Qty: (decimal)b[1], Amount: (decimal)b[2], Rate: (decimal)r[1], Cost: (decimal)r[2]);
        });

        var lines = doc.Lines.Select(l =>
        {
            var s = stock[l.ItemId];
            decimal cost = s.Qty > 0 && s.Amount > 0 ? Generator.Round(s.Amount / s.Qty, 4) : s.Cost;
            decimal net = Generator.Round(l.Qty * l.Price * (100 - l.Discount) / 100, 2);
            return (Line: l, Cost: cost, s.Rate, Net: net, Vat: Generator.Round(net * s.Rate / 100, 2));
        }).ToArray();
        decimal totalNet = lines.Sum(l => l.Net), totalVat = lines.Sum(l => l.Vat);

        if (con is FbConnection)
            Sql.Rows(con, "select last_no from n_counter where kind_id = @k and location_id = @l and doc_year = @y with lock", tx, ("k", doc.Kind), ("l", doc.Location), ("y", doc.Date.Year));
        int number = Convert.ToInt32(Sql.Scalar(con, "update n_counter set last_no = last_no + 1 where kind_id = @k and location_id = @l and doc_year = @y returning last_no",
            tx, ("k", doc.Kind), ("l", doc.Location), ("y", doc.Date.Year)));
        long id = Convert.ToInt64(Sql.Scalar(con, "insert into n_document (kind_id, location_id, partner_id, doc_year, doc_no, doc_date, pay_kind, total_net, total_vat, note, request_id)"
            + " values (@k, @l, @p, @y, @n, @d, 1, @net, @vat, 'NAPOMENA', @r) returning id", tx,
            ("k", doc.Kind), ("l", doc.Location), ("p", doc.Partner), ("y", doc.Date.Year), ("n", number), ("d", doc.Date),
            ("net", totalNet), ("vat", totalVat), ("r", doc.RequestId)));

        var steps = new (string Text, (string, object)[][] Args)[]
        {
            ("insert into n_line (document_id, line_no, item_id, qty, price_net, discount, vat_rate, value_net, value_vat, cost) values (@d, @n, @i, @q, @p, @x, @r, @net, @vat, @c)",
                [.. lines.Select((l, n) => new (string, object)[] { ("d", id), ("n", n + 1), ("i", l.Line.ItemId), ("q", l.Line.Qty), ("p", l.Line.Price), ("x", l.Line.Discount),
                    ("r", l.Rate), ("net", l.Net), ("vat", l.Vat), ("c", l.Cost) })]),
            ("insert into n_movement (document_id, item_id, location_id, move_date, qty, amount) values (@d, @i, @l, @m, @q, @a)",
                [.. lines.Select(l => new (string, object)[] { ("d", id), ("i", l.Line.ItemId), ("l", doc.Location), ("m", doc.Date), ("q", -l.Line.Qty), ("a", Generator.Round(-l.Line.Qty * l.Cost, 2)) })]),
            ("update n_balance set qty = qty + @q, amount = amount + @a where item_id = @i and location_id = @l",
                [.. lines.Select(l => new (string, object)[] { ("q", -l.Line.Qty), ("a", Generator.Round(-l.Line.Qty * l.Cost, 2)), ("i", l.Line.ItemId), ("l", doc.Location) })]),
            ("insert into n_entry (document_id, account, partner_id, entry_date, debit, credit) values (@d, @a, @p, @e, @db, @cr)",
                [.. new (string Account, decimal Debit, decimal Credit)[] { ("2040", totalNet + totalVat, 0), ($"6040{doc.Location:00}", 0, totalNet), ("4700", 0, totalVat) }
                    .Select(e => new (string, object)[] { ("d", id), ("a", e.Account), ("p", doc.Partner), ("e", doc.Date), ("db", e.Debit), ("cr", e.Credit) })]),
            ("insert into n_salesbook (document_id, book_date, location_id, partner_id, vat_rate, base, vat) values (@d, @b, @l, @p, 20, @net, @vat)",
                [[("d", id), ("b", doc.Date), ("l", doc.Location), ("p", doc.Partner), ("net", totalNet), ("vat", totalVat)]]),
        };
        if (!batch) foreach (var (text, args) in steps) RunEach(con, tx, text, args);
        else if (con is FbConnection fb) foreach (var (text, args) in steps) RunFirebirdBatch(fb, (FbTransaction)tx, text, args);
        else RunPostgresBatch(con, tx, steps);
        tx.Commit();
        return new Posted(id, number, totalNet, totalVat);
    }

    static void RunEach(DbConnection con, DbTransaction tx, string text, (string, object)[][] args)
    {
        foreach (var row in args) Sql.Run(con, text, tx, row);
    }

    static void RunFirebirdBatch(FbConnection con, FbTransaction tx, string text, (string, object)[][] args)
    {
        if (args.Length == 1) { RunEach(con, tx, text, args); return; }
        using var cmd = new FbBatchCommand(text, con, tx);
        foreach (var row in args)
        {
            var parameters = cmd.AddBatchParameters();
            foreach (var (name, value) in row) parameters.Add(name, value);
        }
        cmd.ExecuteNonQuery().EnsureSuccess();
    }

    static void RunPostgresBatch(DbConnection con, DbTransaction tx, (string Text, (string, object)[][] Args)[] steps)
    {
        using var batch = con.CreateBatch();
        batch.Transaction = tx;
        foreach (var (text, args) in steps)
            foreach (var row in args)
            {
                var cmd = batch.CreateBatchCommand();
                cmd.CommandText = text;
                foreach (var (name, value) in row)
                {
                    var p = cmd.CreateParameter();
                    p.ParameterName = name;
                    p.Value = value;
                    cmd.Parameters.Add(p);
                }
                batch.BatchCommands.Add(cmd);
            }
        int expected = steps.Sum(s => s.Args.Length), done = batch.ExecuteNonQuery();
        if (done != expected) throw new InvalidOperationException($"{done} rows instead of {expected}");
    }

    /// <summary>
    /// Legacy-shaped design: per line insert, read back, change, read back, recalculate stock. How the real client
    /// sequences this is unknown; this order is a stated model, to be replaced by a trace on the copy.
    /// </summary>
    public static long SaveLegacy(DbConnection con, NewDocument doc)
    {
        using var tx = Engine.Begin(con);
        long id = Convert.ToInt64(Sql.Scalar(con, "insert into l_header (kind_id, location_id, partner_id, doc_date, pay_kind, note) values (@k, @l, @p, @d, 1, 'NAPOMENA') returning id", tx,
            ("k", doc.Kind), ("l", doc.Location), ("p", doc.Partner), ("d", doc.Date)));
        string refresh = con is FbConnection ? "execute procedure l_refresh_stock(@i, @l)" : "call l_refresh_stock(@i, @l)";
        foreach (var line in doc.Lines)
        {
            long lineId = Convert.ToInt64(Sql.Scalar(con, "insert into l_line (header_id, item_id, tax_id, qty_in, qty_out, price_net, discount, vat_rate) values (@h, @i, 1, 0, 0, @p, @x, 20) returning id", tx,
                ("h", id), ("i", line.ItemId), ("p", line.Price), ("x", line.Discount)));
            Sql.Rows(con, "select * from l_line where id = @id", tx, ("id", lineId));
            Sql.Run(con, "update l_line set qty_out = @q where id = @id", tx, ("q", line.Qty), ("id", lineId));
            Sql.Rows(con, "select * from l_line where id = @id", tx, ("id", lineId));
            Sql.Run(con, refresh, tx, ("i", line.ItemId), ("l", doc.Location));
        }
        foreach (var (account, debit) in new[] { ("2040", true), ("6040", false), ("4700", false) })
            Sql.Run(con, "insert into l_entry (order_id, account, partner_id, entry_date, debit, credit) values (@o, @a, @p, @d, @db, @cr)", tx,
                ("o", id), ("a", account), ("p", doc.Partner), ("d", doc.Date), ("db", debit ? 1m : 0m), ("cr", debit ? 0m : 0.5m));
        Sql.Run(con, "insert into l_salesbook (header_id, book_date, location_id, partner_id, vat_rate, base, vat) values (@h, @d, @l, @p, 20, 1, 0.2)", tx,
            ("h", id), ("d", doc.Date), ("l", doc.Location), ("p", doc.Partner));
        Sql.Run(con, "update l_header set total_net = (select sum(value_net) from l_line where header_id = @a), total_vat = (select sum(value_vat) from l_line where header_id = @b) where id = @c", tx,
            ("a", id), ("b", id), ("c", id));
        tx.Commit();
        return id;
    }
}
