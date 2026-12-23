using System.Data.Common;
using FirebirdSql.Data.FirebirdClient;

namespace Bench;

public sealed record DocumentLine(int ItemId, decimal Qty, decimal Price, decimal Discount);
public sealed record NewDocument(string RequestId, int Kind, int Location, int Partner, DateTime Date, DocumentLine[] Lines);
public sealed record Posted(long Id, int Number, decimal Net, decimal Vat);

/// <summary>Saves one outgoing document. The same facts go in through three different ways of talking to the database.</summary>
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
        using var tx = Engine.Begin(con);
        var old = Sql.Rows(con, "select id, doc_no, total_net, total_vat from n_document where request_id = @r", tx, ("r", doc.RequestId));
        if (old.Count == 1)
            return new Posted(Convert.ToInt64(old[0][0]), Convert.ToInt32(old[0][1]), (decimal)old[0][2], (decimal)old[0][3]);

        var stock = new Dictionary<int, (decimal Qty, decimal Amount, decimal Rate, decimal Cost)>();
        foreach (var chunk in doc.Lines.Chunk(200))
            foreach (var r in Sql.Rows(con, "select b.item_id, b.qty, b.amount, i.vat_rate, i.cost from n_balance b join items i on i.id = b.item_id"
                + $" where b.location_id = @loc and b.item_id in ({string.Join(',', chunk.Select(l => l.ItemId))})", tx, ("loc", doc.Location)))
                stock[Convert.ToInt32(r[0])] = ((decimal)r[1], (decimal)r[2], (decimal)r[3], (decimal)r[4]);

        var lines = doc.Lines.Select(l =>
        {
            var s = stock[l.ItemId];
            decimal cost = s.Qty > 0 && s.Amount > 0 ? Generator.Round(s.Amount / s.Qty, 4) : s.Cost;
            decimal net = Generator.Round(l.Qty * l.Price * (100 - l.Discount) / 100, 2);
            return (Line: l, Cost: cost, s.Rate, Net: net, Vat: Generator.Round(net * s.Rate / 100, 2));
        }).ToArray();
        decimal totalNet = lines.Sum(l => l.Net), totalVat = lines.Sum(l => l.Vat);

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
        using var cmd = Sql.Command(con, text, tx, args[0]);
        cmd.Prepare();
        foreach (var row in args)
        {
            foreach (var (name, value) in row) cmd.Parameters[name].Value = value;
            if (cmd.ExecuteNonQuery() != 1) throw new InvalidOperationException("expected one row: " + text);
        }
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
        using var insert = Sql.Command(con, "insert into l_line (header_id, item_id, tax_id, qty_in, qty_out, price_net, discount, vat_rate) values (@h, @i, 1, 0, 0, @p, @x, 20) returning id", tx,
            ("h", id), ("i", 0), ("p", 0m), ("x", 0m));
        using var read = Sql.Command(con, "select * from l_line where id = @id", tx, ("id", 0L));
        using var change = Sql.Command(con, "update l_line set qty_out = @q where id = @id", tx, ("q", 0m), ("id", 0L));
        using var refresh = Sql.Command(con, con is FbConnection ? "execute procedure l_refresh_stock(@i, @l)" : "call l_refresh_stock(@i, @l)", tx, ("i", 0), ("l", doc.Location));
        foreach (var line in doc.Lines)
        {
            insert.Parameters["i"].Value = line.ItemId;
            insert.Parameters["p"].Value = line.Price;
            insert.Parameters["x"].Value = line.Discount;
            long lineId = Convert.ToInt64(insert.ExecuteScalar());
            read.Parameters["id"].Value = lineId;
            Sql.Rows(read);
            change.Parameters["q"].Value = line.Qty;
            change.Parameters["id"].Value = lineId;
            change.ExecuteNonQuery();
            Sql.Rows(read);
            refresh.Parameters["i"].Value = line.ItemId;
            refresh.ExecuteNonQuery();
        }
        Sql.Run(con, "update l_header set total_net = (select sum(value_net) from l_line where header_id = @a), total_vat = (select sum(value_vat) from l_line where header_id = @b) where id = @c", tx,
            ("a", id), ("b", id), ("c", id));
        tx.Commit();
        return id;
    }
}
