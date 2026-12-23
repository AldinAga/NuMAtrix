using System.Data;
using System.Data.Common;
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

    public string ConnectionString(string db, int? port = null, bool pooling = false) => IsFirebird
        ? new FbConnectionStringBuilder
        {
            DataSource = "127.0.0.1", Port = port ?? Port, Database = DatabasePath(db), UserID = "SYSDBA",
            Password = Password, Charset = "UTF8", Pooling = pooling, MaxPoolSize = 100, PacketSize = 32767,
            // Neither engine encrypts here, so that the driver comparison is like for like. In production both must.
            WireCrypt = FbWireCrypt.Disabled,
        }.ToString()
        : new NpgsqlConnectionStringBuilder
        {
            Host = "127.0.0.1", Port = port ?? Port, Database = db, Username = "bench", Password = Password,
            Pooling = pooling, MaxPoolSize = 100, MaxAutoPrepare = 100, AutoPrepareMinUsages = 2,
            CommandTimeout = 600, SslMode = SslMode.Disable,
        }.ToString();

    public DbConnection Open(string db, int? port = null, bool pooling = false)
    {
        DbConnection con = IsFirebird
            ? new FbConnection(ConnectionString(db, port, pooling))
            : new NpgsqlConnection(ConnectionString(db, port, pooling));
        con.Open();
        return con;
    }

    /// <summary>Read committed on every engine; a blocked writer waits instead of failing at once.</summary>
    public static DbTransaction Begin(DbConnection con) => con is FbConnection fb
        ? fb.BeginTransaction(new FbTransactionOptions
        {
            TransactionBehavior = FbTransactionBehavior.ReadCommitted | FbTransactionBehavior.RecVersion
                | FbTransactionBehavior.Write | FbTransactionBehavior.Wait,
        })
        : con.BeginTransaction(IsolationLevel.ReadCommitted);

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
    {
        using var cmd = Command(con, text, tx, args);
        return cmd.ExecuteNonQuery();
    }

    public static object? Scalar(DbConnection con, string text, DbTransaction? tx = null, params (string, object)[] args)
    {
        using var cmd = Command(con, text, tx, args);
        return cmd.ExecuteScalar();
    }

    public static List<object[]> Rows(DbConnection con, string text, DbTransaction? tx = null, params (string, object)[] args)
    {
        using var cmd = Command(con, text, tx, args);
        return Rows(cmd);
    }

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
