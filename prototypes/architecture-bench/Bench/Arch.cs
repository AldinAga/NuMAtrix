using System.Data.Common;
using System.Diagnostics;
using System.Net.Http.Json;

namespace Bench;

/// <summary>Client straight to the database against client through a backend, over a delayed link (ADR-0003).</summary>
public static class Arch
{
    public const string ListSql = "select d.id, d.doc_date, d.doc_no, d.kind_id, p.name, p.town, d.total_net, d.total_vat, d.note from n_document d join partners p on p.id = d.partner_id where d.location_id = @loc and d.doc_date between @d1 and @d2 order by d.location_id desc, d.doc_date desc, d.id desc fetch first 200 rows only";
    public const string HeaderSql = "select d.*, p.name, p.town, p.tax_no from n_document d join partners p on p.id = d.partner_id where d.id = @id";
    public const string LinesSql = "select l.*, i.code, i.name, i.unit from n_line l join items i on i.id = l.item_id where l.document_id = @id order by l.line_no";

    /// <summary>What a clerk needs when an item is entered: item data, stock, last selling price here.</summary>
    public static object[] Quote(DbConnection con, int item, int location)
    {
        using var tx = Engine.Begin(con);
        var i = Sql.Rows(con, "select code, name, unit, price, vat_rate from items where id = @i", tx, ("i", item))[0];
        var b = Sql.Rows(con, "select qty, amount from n_balance where item_id = @i and location_id = @l", tx, ("i", item), ("l", location))[0];
        var last = Sql.Rows(con, "select move_date, qty from n_movement where item_id = @i and location_id = @l order by item_id desc, location_id desc, move_date desc, id desc fetch first 1 rows only", tx, ("i", item), ("l", location));
        tx.Commit();
        return [.. i, .. b, last.Count];
    }

    interface IClient : IDisposable
    {
        void List(int location);
        void OpenDocument(long id);
        void Quote(int item, int location);
        void Save(NewDocument doc);
    }

    sealed class Direct(DbConnection con, bool batch, bool legacy) : IClient
    {
        void Query(params (string Sql, (string, object)[] Args)[] queries)
        {
            using var tx = Engine.Begin(con);
            foreach (var (sql, args) in queries) Sql.Rows(con, sql, tx, args);
            tx.Commit();
        }
        public void List(int location) => Query((ListSql, [("loc", location), ("d1", new DateTime(2026, 6, 1)), ("d2", new DateTime(2026, 6, 30))]));
        public void OpenDocument(long id) => Query((HeaderSql, [("id", id)]), (LinesSql, [("id", id)]));
        public void Quote(int item, int location) => Arch.Quote(con, item, location);
        public void Save(NewDocument doc) { if (legacy) Posting.SaveLegacy(con, doc); else Posting.Save(con, doc, batch); }
        public void Dispose() => con.Dispose();
    }

    sealed class ViaBackend(int port) : IClient
    {
        readonly HttpClient http = new(new SocketsHttpHandler { AutomaticDecompression = System.Net.DecompressionMethods.GZip, MaxConnectionsPerServer = 1 })
            { BaseAddress = new Uri($"http://127.0.0.1:{port}") };
        void Get(string url) => http.GetFromJsonAsync<object>(url).GetAwaiter().GetResult();
        public void List(int location) => Get($"/documents?location={location}&from=2026-06-01&to=2026-06-30");
        public void OpenDocument(long id) => Get($"/documents/{id}");
        public void Quote(int item, int location) => Get($"/quote?item={item}&location={location}");
        public void Save(NewDocument doc)
        {
            using var reply = http.PostAsJsonAsync("/documents", doc).GetAwaiter().GetResult();
            reply.EnsureSuccessStatusCode();
            if (reply.Content.ReadFromJsonAsync<Posted>().GetAwaiter().GetResult()!.Number <= 0) throw new InvalidOperationException("no number");
        }
        public void Dispose() => http.Dispose();
    }

    public static void Run(Engine engine, Recorder recorder)
    {
        const string db = "s1";
        using var backend = StartBackend(engine, db, out int backendPort);
        try
        {
            using var toDatabase = new DelayProxy(engine.Port);
            using var toBackend = new DelayProxy(backendPort);
            var clients = new List<(string Name, DelayProxy Proxy, Func<IClient> Open)>();
            if (engine.Name == "fb3") clients.Add(("direct-legacy-shaped", toDatabase, () => new Direct(engine.Open(db, toDatabase.Port), false, true)));
            clients.Add(("direct-row-by-row", toDatabase, () => new Direct(engine.Open(db, toDatabase.Port), false, false)));
            if (engine.HasBatchApi) clients.Add(("direct-batched", toDatabase, () => new Direct(engine.Open(db, toDatabase.Port), true, false)));
            clients.Add(("backend", toBackend, () => new ViaBackend(toBackend.Port)));

            long bigDocument;
            using (var con = engine.Open(db)) bigDocument = Posting.Save(con, Posting.Invent(new Rng(5), 50), false).Id;

            foreach (var (rtt, mbit) in new[] { (0, 0), (10, 20), (30, 20), (60, 20), (30, 4) })
                foreach (var (name, proxy, open) in clients)
                {
                    proxy.OneWayMs = rtt / 2.0;
                    proxy.MegabitPerSecond = mbit;
                    using var client = open();
                    var rng = new Rng(3);
                    // Row-by-row over a slow link takes many seconds per document, so it gets fewer repetitions.
                    int saves = name == "direct-legacy-shaped" ? 3 : name is "backend" or "direct-batched" || rtt == 0 ? 30 : 5;
                    if (name != "direct-legacy-shaped") // only its save differs from the other direct client
                    {
                        Measure("open-list-200", 30, () => client.List(rng.Between(1, 3)));
                        Measure("open-document-50-lines", 30, () => client.OpenDocument(bigDocument));
                        Measure("enter-one-item", 30, () => client.Quote(rng.Skewed(Generator.ItemCount, 1.5), rng.Between(1, 3)));
                    }
                    Measure("save-50-lines", saves, () => client.Save(Posting.Invent(rng, 50)));

                    void Measure(string operation, int count, Action action)
                    {
                        action(); action();
                        Thread.Sleep(rtt + 5);
                        proxy.TakeCounters();
                        var ms = Enumerable.Range(0, count).Select(_ => Recorder.Time(action)).ToArray();
                        Thread.Sleep(rtt + 5);
                        var (trips, up, down) = proxy.TakeCounters();
                        recorder.Add(engine.Name, db, name, operation, $"rtt{rtt}ms-{(mbit == 0 ? "unlimited" : mbit + "mbit")}", ms,
                            $"round_trips={(double)trips / count:0.#} bytes_up={up / count} bytes_down={down / count}");
                    }
                }
        }
        finally { backend.Kill(); }
    }

    /// <summary>A reply is lost after the server has done the work. The client repeats the request with the same ID.</summary>
    public static bool LostReply(Engine engine)
    {
        using var backend = StartBackend(engine, "s1", out int port);
        try
        {
            using var proxy = new DelayProxy(port) { OneWayMs = 15 };
            using var http = new HttpClient { BaseAddress = new Uri($"http://127.0.0.1:{proxy.Port}") };
            var rng = new Rng(99);
            int lost = 0, savedBefore = 0, single = 0, overlapping = 0;
            long[] Saved(NewDocument doc)
            {
                using var con = engine.Open("s1");
                return [.. Sql.Rows(con, "select id from n_document where request_id = @r", null, ("r", doc.RequestId)).Select(r => Convert.ToInt64(r[0]))];
            }
            for (int i = 0; i < 20; i++)
            {
                var doc = Posting.Invent(rng, 5);
                proxy.CutNextReply();
                try { using var _ = http.PostAsJsonAsync("/documents", doc).GetAwaiter().GetResult(); }
                catch (HttpRequestException) { lost++; }
                // The proxy cuts the connection as soon as the reply appears, so the document must already be there.
                var before = Saved(doc);
                if (before.Length == 1) savedBefore++;
                using var retry = http.PostAsJsonAsync("/documents", doc).GetAwaiter().GetResult();
                retry.EnsureSuccessStatusCode();
                long answered = retry.Content.ReadFromJsonAsync<Posted>().GetAwaiter().GetResult()!.Id;
                if (Saved(doc) is [var id] && before is [var first] && id == first && answered == first) single++;

                // The impatient client: the same request five times at once. All must get the same document back.
                var again = Posting.Invent(rng, 5);
                var replies = Task.WhenAll(Enumerable.Range(0, 5).Select(async _ =>
                {
                    using var reply = await http.PostAsJsonAsync("/documents", again);
                    return (await reply.EnsureSuccessStatusCode().Content.ReadFromJsonAsync<Posted>())!.Id;
                })).GetAwaiter().GetResult();
                if (replies.Distinct().Count() == 1 && Saved(again) is [var only] && only == replies[0]) overlapping++;
            }
            Console.WriteLine($"{engine.Name} lost-reply: attempts=20 replies_lost={lost} saved_before_retry={savedBefore} retry_returned_the_same_document={single} five_at_once_saved_once={overlapping}");
            return lost == 20 && savedBefore == 20 && single == 20 && overlapping == 20 && Writes.Totals(engine, "s1").Problems == 0;
        }
        finally { backend.Kill(); }
    }

    /// <summary>Checks that the relay really adds the delay and speed it was asked for.</summary>
    public static void CalibrateProxy(Recorder recorder)
    {
        var echo = new System.Net.Sockets.TcpListener(System.Net.IPAddress.Loopback, 0);
        echo.Start();
        new Thread(() =>
        {
            using var c = echo.AcceptTcpClient();
            c.NoDelay = true;
            var s = c.GetStream();
            var buffer = new byte[65536];
            for (int n; (n = s.Read(buffer)) > 0;) s.Write(buffer, 0, n);
        }) { IsBackground = true }.Start();
        using var proxy = new DelayProxy(((System.Net.IPEndPoint)echo.LocalEndpoint).Port);
        using var client = new System.Net.Sockets.TcpClient("127.0.0.1", proxy.Port) { NoDelay = true };
        var stream = client.GetStream();
        foreach (var (rtt, mbit, size) in new[] { (0, 0, 64), (10, 20, 64), (30, 20, 64), (60, 20, 64), (30, 4, 100_000) })
        {
            proxy.OneWayMs = rtt / 2.0;
            proxy.MegabitPerSecond = mbit;
            var data = new byte[size];
            recorder.Add("none", "none", "proxy", $"echo-{size}-bytes", $"rtt{rtt}ms-{mbit}mbit", [.. Enumerable.Range(0, 30).Select(_ => Recorder.Time(() =>
            {
                stream.Write(data);
                stream.ReadExactly(new byte[size]);
            }))]);
        }
    }

    static Process StartBackend(Engine engine, string db, out int port)
    {
        var probe = new System.Net.Sockets.TcpListener(System.Net.IPAddress.Loopback, 0);
        probe.Start();
        port = ((System.Net.IPEndPoint)probe.LocalEndpoint).Port;
        probe.Stop();
        var process = Process.Start(Environment.ProcessPath!, ["backend", "--engine", engine.Name, "--db", db, "--port", port.ToString()]);
        using var http = new HttpClient { BaseAddress = new Uri($"http://127.0.0.1:{port}") };
        for (int i = 0; ; i++)
            try { http.GetAsync("/ready").GetAwaiter().GetResult().Dispose(); return process; }
            catch (HttpRequestException) when (i < 100) { Thread.Sleep(100); }
    }
}
