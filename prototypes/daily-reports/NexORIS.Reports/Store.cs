using Microsoft.Data.Sqlite;

namespace NexORIS.Reports;

public enum DeliveryState
{
    Pending, Sending, Sent, Failed,
    /// <summary>A provisional report that was still waiting when the final one was made. Sent now, it would arrive after the final one.</summary>
    Superseded,
    /// <summary>The recipient was removed, switched off, blocked or given fewer reports or shops while the message was waiting.</summary>
    Cancelled,
}

public sealed record ReportFile(string Name, byte[] Content);

/// <param name="Version">1 for the first report on a day; 2 replaces a provisional one.</param>
/// <param name="Schedule">The line in the list of recipients.</param>
/// <param name="Skipped">Not sent, for the reason in <c>Body</c>; recorded so that the gap can be seen.</param>
/// <param name="ListVersion">The version of the list of recipients that decided the content.</param>
public sealed record Run(long Id, string Schedule, DateOnly Day, int Version, DateTimeOffset Due, DateTimeOffset Created, bool Provisional, bool Skipped, string Subject, string Body, int ListVersion);

public sealed record Delivery(long Id, long RunId, string Recipient, string MessageId, DeliveryState State, int Attempts, DateTimeOffset Next, string Error);

public sealed record Attempt(string Recipient, int Number, DateTimeOffset At, string Result, string Detail);

/// <summary>
/// The outbox. A report, its files and its deliveries are written in one transaction, so nothing is sent that is not recorded.
/// SQLite stands in for the database that ADR-0005 will choose; only plain SQL is used.
/// </summary>
public sealed class Store
{
    private readonly string connection;

    public Store(string path)
    {
        connection = new SqliteConnectionStringBuilder { DataSource = path, ForeignKeys = true, Pooling = false, DefaultTimeout = 30 }.ToString();
        using var db = Open();
        Command(db, """
            PRAGMA journal_mode = WAL;
            CREATE TABLE IF NOT EXISTS run (id INTEGER PRIMARY KEY, schedule TEXT NOT NULL, day TEXT NOT NULL, version INTEGER NOT NULL, due INTEGER NOT NULL, created INTEGER NOT NULL,
                provisional INTEGER NOT NULL, skipped INTEGER NOT NULL, subject TEXT NOT NULL, body TEXT NOT NULL, list_version INTEGER NOT NULL, UNIQUE (schedule, day, version));
            CREATE TABLE IF NOT EXISTS file (run INTEGER NOT NULL REFERENCES run, position INTEGER NOT NULL, name TEXT NOT NULL, content BLOB NOT NULL, PRIMARY KEY (run, position));
            CREATE TABLE IF NOT EXISTS delivery (id INTEGER PRIMARY KEY, run INTEGER NOT NULL REFERENCES run, recipient TEXT NOT NULL COLLATE NOCASE, message_id TEXT NOT NULL UNIQUE,
                state TEXT NOT NULL, attempts INTEGER NOT NULL DEFAULT 0, next INTEGER NOT NULL, error TEXT NOT NULL DEFAULT '', UNIQUE (run, recipient));
            CREATE TABLE IF NOT EXISTS attempt (id INTEGER PRIMARY KEY, delivery INTEGER NOT NULL REFERENCES delivery, number INTEGER NOT NULL, at INTEGER NOT NULL, result TEXT NOT NULL, detail TEXT NOT NULL);
            CREATE TRIGGER IF NOT EXISTS attempt_keep BEFORE UPDATE ON attempt BEGIN SELECT RAISE(ABORT, 'the delivery log is append only'); END;
            CREATE TRIGGER IF NOT EXISTS attempt_stay BEFORE DELETE ON attempt BEGIN SELECT RAISE(ABORT, 'the delivery log is append only'); END;
            CREATE TRIGGER IF NOT EXISTS attempt_once BEFORE INSERT ON attempt WHEN EXISTS (SELECT 1 FROM attempt WHERE id = NEW.id) BEGIN SELECT RAISE(ABORT, 'the delivery log is append only'); END;
            """).ExecuteNonQuery();
    }

    /// <summary>False when another process has already written the same report.</summary>
    public bool Add(Run run, IReadOnlyList<ReportFile> files, IReadOnlyList<string> recipients, string domain)
    {
        using var db = Open();
        using var transaction = db.BeginTransaction();
        var id = Command(db, "INSERT INTO run (schedule, day, version, due, created, provisional, skipped, subject, body, list_version) VALUES ($0, $1, $2, $3, $4, $5, $6, $7, $8, $9) ON CONFLICT DO NOTHING RETURNING id",
            run.Schedule, run.Day.ToString("O"), run.Version, Ms(run.Due), Ms(run.Created), run.Provisional, run.Skipped, run.Subject, run.Body, run.ListVersion).ExecuteScalar();
        if (id is null)
            return false;
        foreach (var (file, i) in files.Select((f, i) => (f, i)))
            Command(db, "INSERT INTO file (run, position, name, content) VALUES ($0, $1, $2, $3)", id, i, file.Name, file.Content).ExecuteNonQuery();
        foreach (var recipient in recipients)
            Command(db, "INSERT INTO delivery (run, recipient, message_id, state, next) VALUES ($0, $1, $2, 'Pending', $3)", id, recipient, $"{Guid.NewGuid():N}@{domain}", Ms(run.Created)).ExecuteNonQuery();
        transaction.Commit();
        return true;
    }

    public IReadOnlyList<Run> Runs(string? schedule = null, DateOnly? day = null) => Read(
        "SELECT id, schedule, day, version, due, created, provisional, skipped, subject, body, list_version FROM run WHERE ($0 IS NULL OR schedule = $0) AND ($1 IS NULL OR day = $1) ORDER BY due, id, version",
        r => new Run(r.GetInt64(0), r.GetString(1), DateOnly.Parse(r.GetString(2)), r.GetInt32(3), At(r.GetInt64(4)), At(r.GetInt64(5)), r.GetBoolean(6), r.GetBoolean(7), r.GetString(8), r.GetString(9), r.GetInt32(10)),
        schedule, day?.ToString("O"));

    public Run Run(long id) => Runs().Single(r => r.Id == id);

    public IReadOnlyList<ReportFile> Files(long run) => Read("SELECT name, content FROM file WHERE run = $0 ORDER BY position", r => new ReportFile(r.GetString(0), r.GetFieldValue<byte[]>(1)), run);

    public IReadOnlyList<Delivery> Deliveries(long? run = null) => Read($"SELECT {DeliveryColumns} FROM delivery WHERE $0 IS NULL OR run = $0 ORDER BY id", ToDelivery, run);

    public IReadOnlyList<Attempt> Attempts(long? delivery = null) => Read(
        "SELECT d.recipient, a.number, a.at, a.result, a.detail FROM attempt a JOIN delivery d ON d.id = a.delivery WHERE $0 IS NULL OR d.id = $0 ORDER BY a.id",
        r => new Attempt(r.GetString(0), r.GetInt32(1), At(r.GetInt64(2)), r.GetString(3), r.GetString(4)), delivery);

    /// <summary>
    /// Takes one due delivery, so that two processes never send it at the same time. When a process dies while sending,
    /// the lease runs out and the delivery is taken again, with the same message identifier, up to the limit of attempts.
    /// With <c>dueBy</c> only deliveries that were due by then are taken.
    /// </summary>
    public Delivery? Claim(DateTimeOffset now, TimeSpan lease, int limit = int.MaxValue, DateTimeOffset? dueBy = null)
    {
        using var db = Open();
        while (true)
        {
            using var transaction = db.BeginTransaction(deferred: false);
            var (found, claimed) = Take(db, now, lease, limit, dueBy ?? now);
            transaction.Commit();
            if (!found || claimed is not null)
                return claimed;
        }
    }

    /// <summary>Looks at the first due delivery: takes it, or closes it when it must not be sent any more.</summary>
    private static (bool Found, Delivery? Claimed) Take(SqliteConnection db, DateTimeOffset now, TimeSpan lease, int limit, DateTimeOffset dueBy)
    {
        long id;
        int attempts;
        bool interrupted, superseded;
        using (var due = Command(db, """
            SELECT d.id, d.attempts, d.state = 'Sending', EXISTS (SELECT 1 FROM run n WHERE n.schedule = r.schedule AND n.day = r.day AND n.version > r.version)
            FROM delivery d JOIN run r ON r.id = d.run WHERE d.state IN ('Pending', 'Sending') AND d.next <= $0 ORDER BY d.next, d.id LIMIT 1
            """, Ms(dueBy)).ExecuteReader())
        {
            if (!due.Read())
                return (false, null);
            (id, attempts, interrupted, superseded) = (due.GetInt64(0), due.GetInt32(1), due.GetBoolean(2), due.GetBoolean(3));
        }
        if (interrupted)
            Log(db, id, attempts, now, "unknown", Interrupted);
        if (superseded)
        {
            Log(db, id, attempts, now, "superseded", "a newer version of the report exists");
            Close(DeliveryState.Superseded, "");
            return (true, null);
        }
        if (interrupted && attempts >= limit)
        {
            Close(DeliveryState.Failed, Interrupted);
            return (true, null);
        }
        Command(db, "UPDATE delivery SET state = 'Sending', attempts = attempts + 1, next = $1 WHERE id = $0", id, Ms(now + lease)).ExecuteNonQuery();
        using var row = Command(db, $"SELECT {DeliveryColumns} FROM delivery WHERE id = $0", id).ExecuteReader();
        row.Read();
        return (true, ToDelivery(row));

        void Close(DeliveryState state, string error) => Command(db, "UPDATE delivery SET state = $1, error = $2 WHERE id = $0", id, state.ToString(), error).ExecuteNonQuery();
    }

    private const string Interrupted = "the program stopped while sending; the message may have been delivered";

    /// <summary>Ends the attempt that was claimed. A process whose lease has run out no longer owns the delivery: its result goes to the log only.</summary>
    public void Finish(Delivery claimed, DateTimeOffset now, DeliveryState state, DateTimeOffset next, string result, string detail)
    {
        using var db = Open();
        using var transaction = db.BeginTransaction(deferred: false);
        Log(db, claimed.Id, claimed.Attempts, now, result, detail);
        // An accepted message is final even when it is reported late. Anything else needs the attempt to be the current one.
        Command(db, "UPDATE delivery SET state = $1, next = $2, error = $3 WHERE id = $0 AND state <> 'Sent' AND ($1 = 'Sent' OR (state = 'Sending' AND attempts = $4))",
            claimed.Id, state.ToString(), Ms(next), state == DeliveryState.Sent ? "" : detail, claimed.Attempts).ExecuteNonQuery();
        transaction.Commit();
    }

    /// <summary>A person has removed the cause of a failure, for example a full mailbox.</summary>
    public bool Retry(long delivery, DateTimeOffset now)
    {
        using var db = Open();
        return Command(db, "UPDATE delivery SET state = 'Pending', attempts = 0, next = $1 WHERE id = $0 AND state = 'Failed'", delivery, Ms(now)).ExecuteNonQuery() == 1;
    }

    private const string DeliveryColumns = "id, run, recipient, message_id, state, attempts, next, error";

    private static Delivery ToDelivery(SqliteDataReader r) => new(r.GetInt64(0), r.GetInt64(1), r.GetString(2), r.GetString(3), Enum.Parse<DeliveryState>(r.GetString(4)), r.GetInt32(5), At(r.GetInt64(6)), r.GetString(7));

    private static void Log(SqliteConnection db, long delivery, int number, DateTimeOffset at, string result, string detail) =>
        Command(db, "INSERT INTO attempt (delivery, number, at, result, detail) VALUES ($0, $1, $2, $3, $4)", delivery, number, Ms(at), result, detail).ExecuteNonQuery();

    private List<T> Read<T>(string sql, Func<SqliteDataReader, T> map, params object?[] values)
    {
        using var db = Open();
        using var reader = Command(db, sql, values).ExecuteReader();
        var list = new List<T>();
        while (reader.Read())
            list.Add(map(reader));
        return list;
    }

    private SqliteConnection Open()
    {
        var db = new SqliteConnection(connection);
        db.Open();
        return db;
    }

    private static SqliteCommand Command(SqliteConnection db, string sql, params object?[] values)
    {
        var command = db.CreateCommand();
        command.CommandText = sql;
        foreach (var (value, i) in values.Select((v, i) => (v, i)))
            command.Parameters.AddWithValue($"${i}", value ?? DBNull.Value);
        return command;
    }

    private static long Ms(DateTimeOffset at) => at.ToUnixTimeMilliseconds();
    private static DateTimeOffset At(long ms) => DateTimeOffset.FromUnixTimeMilliseconds(ms);
}
