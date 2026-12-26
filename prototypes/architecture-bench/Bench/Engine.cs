using System.Data;
using System.Data.Common;
using System.Runtime.CompilerServices;
using FirebirdSql.Data.FirebirdClient;
using Npgsql;

namespace Bench;

/// <summary>One database engine on localhost. Password comes from BENCH_PASSWORD, never from the repository.</summary>
public sealed record Engine(string Name, bool IsFirebird, int Port)
{
    public static readonly Engine[] All =
        [new("fb3", true, 3051), new("fb5", true, 3055), new("pg18", false, 5418)];

    static readonly string Root = Environment.GetEnvironmentVariable("BENCH_ROOT") ?? "/opt/bench";
    static readonly string Password = Environment.GetEnvironmentVariable("BENCH_PASSWORD")
        ?? throw new InvalidOperationException("BENCH_PASSWORD is not set; source the env file made by engines.sh");

    public static Engine Get(string name) => All.Single(e => e.Name == name);
    public static string Exchange => Path.Combine(Root, "exchange");
    public bool HasBatchApi => Name != "fb3";
    public string DatabasePath(string db) => $"{Root}/data/{Name}_{db}.fdb";

    public string ConnectionString(string db, int? port = null) => IsFirebird
        ? new FbConnectionStringBuilder
        {
            DataSource = "127.0.0.1", Port = port ?? Port, Database = DatabasePath(db), UserID = "SYSDBA",
            Password = Password, Charset = "UTF8", Pooling = false, PacketSize = 32767,
            // Neither engine encrypts here, so that the driver comparison is like for like. In production both must.
            WireCrypt = FbWireCrypt.Disabled,
            // Otherwise the driver asks the server for the row count after every statement, one more round trip.
            ReturnRecordsAffected = false,
        }.ToString()
        : new NpgsqlConnectionStringBuilder
        {
            Host = "127.0.0.1", Port = port ?? Port, Database = db, Username = "bench", Password = Password,
            Pooling = false, MaxAutoPrepare = 100, AutoPrepareMinUsages = 2,
            CommandTimeout = 600, SslMode = SslMode.Disable,
        }.ToString();

    public DbConnection Open(string db, int? port = null)
    {
        DbConnection con = IsFirebird
            ? new FbConnection(ConnectionString(db, port))
            : new NpgsqlConnection(ConnectionString(db, port));
        con.Open();
        return con;
    }

    /// <summary>
    /// Read committed on every engine, with waiting. After the wait PostgreSQL continues with the new row version;
    /// Firebird may report a conflict instead, so contended rows are locked first (see <see cref="ForUpdate"/>).
    /// </summary>
    public static DbTransaction Begin(DbConnection con) => con is FbConnection fb
        ? fb.BeginTransaction(new FbTransactionOptions
        {
            TransactionBehavior = FbTransactionBehavior.ReadCommitted | FbTransactionBehavior.RecVersion
                | FbTransactionBehavior.Write | FbTransactionBehavior.Wait,
        })
        : con.BeginTransaction(IsolationLevel.ReadCommitted);

    /// <summary>Clause that locks the rows a SELECT returns, so that a waiting writer sees the latest version.</summary>
    public static string ForUpdate(DbConnection con) => con is FbConnection ? "with lock" : "for update";

    public static bool IsConflict(DbException e) => State(e) is "40001" or "40P01";
    public static bool IsDuplicate(DbException e) => State(e) is "23505" or "23000";

    // The Firebird driver leaves the standard SqlState property empty.
    static string? State(DbException e) => e is FbException fb ? fb.SQLSTATE : e.SqlState;

    public void CreateDatabase(string db)
    {
        if (IsFirebird)
        {
            FbConnection.CreateDatabase(ConnectionString(db), pageSize: 16384, forcedWrites: true, overwrite: true);
            return;
        }
        using var con = Open("postgres");
        Sql.Run(con, $"DROP DATABASE IF EXISTS {db}");
        Sql.Run(con, $"CREATE DATABASE {db}");
    }
}

public static class Sql
{
    /// <summary>Prepared Firebird statements per connection. Npgsql does the same by itself (MaxAutoPrepare).</summary>
    static readonly ConditionalWeakTable<DbConnection, Dictionary<string, DbCommand>> prepared = [];

    static T Execute<T>(DbConnection con, string text, DbTransaction? tx, (string, object)[] args, Func<DbCommand, T> run)
    {
        // Statements without parameters are one-off scripts, or carry a changing list of values.
        if (con is not FbConnection || args.Length == 0 || tx is null || text.Contains(" in ("))
        {
            using var once = Command(con, text, tx, args);
            return run(once);
        }
        var cache = prepared.GetOrCreateValue(con);
        if (!cache.TryGetValue(text, out var cmd))
        {
            cmd = cache[text] = Command(con, text, tx, args);
            cmd.Prepare();
        }
        cmd.Transaction = tx;
        foreach (var (name, value) in args) cmd.Parameters[name].Value = value;
        return run(cmd);
    }

    public static DbCommand Command(DbConnection con, string text, DbTransaction? tx = null, params (string, object)[] args)
    {
        var cmd = con.CreateCommand();
        cmd.CommandText = text;
        cmd.CommandTimeout = 600;
        cmd.Transaction = tx;
        foreach (var (name, value) in args)
        {
            var p = cmd.CreateParameter();
            p.ParameterName = name;
            p.Value = value;
            cmd.Parameters.Add(p);
        }
        return cmd;
    }

    public static int Run(DbConnection con, string text, DbTransaction? tx = null, params (string, object)[] args)
        => Execute(con, text, tx, args, cmd => cmd.ExecuteNonQuery());

    public static object? Scalar(DbConnection con, string text, DbTransaction? tx = null, params (string, object)[] args)
        => Execute(con, text, tx, args, cmd => cmd.ExecuteScalar());

    public static List<object[]> Rows(DbConnection con, string text, DbTransaction? tx = null, params (string, object)[] args)
        => Execute(con, text, tx, args, Rows);

    public static List<object[]> Rows(DbCommand cmd)
    {
        using var reader = cmd.ExecuteReader();
        var rows = new List<object[]>();
        while (reader.Read())
        {
            var row = new object[reader.FieldCount];
            reader.GetValues(row);
            rows.Add(row);
        }
        return rows;
    }
}
