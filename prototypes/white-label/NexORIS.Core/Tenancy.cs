using System.Collections.Concurrent;
using System.Text.RegularExpressions;
using Microsoft.Data.Sqlite;

namespace NexORIS.Core;

/// <summary>A request that would cross from one company to another. Never caught and ignored.</summary>
public sealed class TenantIsolationException(string message) : Exception(message);

/// <summary>A class, not a struct: a struct could exist without passing the check in the constructor.</summary>
public sealed partial record TenantId
{
    public string Value { get; }

    public TenantId(string value) =>
        Value = Pattern().IsMatch(value) ? value : throw new ArgumentException("Invalid tenant id", nameof(value));

    public override string ToString() => Value;

    [GeneratedRegex(@"\A[a-z][a-z0-9-]{1,39}\z")]
    private static partial Regex Pattern();
}

/// <summary>
/// Created by the server after sign-in, and by the job runner. Its tenant never comes from a request body,
/// a query string or a branding profile.
/// </summary>
public sealed class TenantSession(TenantId tenant, string userId, IReadOnlySet<string> permissions)
{
    public TenantId Tenant { get; } = tenant ?? throw new ArgumentNullException(nameof(tenant));
    public string UserId { get; } = userId;
    public IReadOnlySet<string> Permissions { get; } = permissions;

    public void Demand(string permission)
    {
        if (!Permissions.Contains(permission))
            throw new UnauthorizedAccessException($"Permission required: {permission}");
    }
}

/// <summary>One database per company. Each database carries the id of its owner, checked on every open.</summary>
public sealed class TenantDatabases(IReadOnlyDictionary<TenantId, string> files)
{
    public SqliteConnection Open(TenantSession session)
    {
        if (!files.TryGetValue(session.Tenant, out var file))
            throw new TenantIsolationException($"No database is registered for {session.Tenant}");
        var connection = new SqliteConnection(new SqliteConnectionStringBuilder { DataSource = file, Mode = SqliteOpenMode.ReadWrite, Pooling = false }.ConnectionString);
        try
        {
            connection.Open();
            using var command = connection.CreateCommand();
            command.CommandText = "SELECT tenant_id FROM tenant_identity";
            var owner = command.ExecuteScalar() as string;
            if (owner != session.Tenant.Value)
                throw new TenantIsolationException($"The database registered for {session.Tenant} belongs to another company");
            return connection;
        }
        catch
        {
            connection.Dispose();
            throw;
        }
    }

    public static void Create(string file, TenantId owner)
    {
        using var connection = new SqliteConnection(new SqliteConnectionStringBuilder { DataSource = file, Pooling = false }.ConnectionString);
        connection.Open();
        using var command = connection.CreateCommand();
        command.CommandText = """
            CREATE TABLE tenant_identity (only_row INTEGER PRIMARY KEY CHECK (only_row = 1), tenant_id TEXT NOT NULL);
            INSERT INTO tenant_identity VALUES (1, $owner);
            """;
        command.Parameters.AddWithValue("$owner", owner.Value);
        command.ExecuteNonQuery();
    }
}

/// <summary>The caller cannot build a key without a session, so a key without a tenant cannot exist.</summary>
public sealed class TenantCache
{
    private readonly ConcurrentDictionary<(TenantId Tenant, string Key), object> _items = new();

    public T GetOrAdd<T>(TenantSession session, string key, Func<T> load) where T : notnull =>
        (T)_items.GetOrAdd((session.Tenant, key), _ => load());
}

/// <summary>Reports, logos and archives. Names that leave the folder of the company are refused.</summary>
public sealed class TenantFiles(string root)
{
    public string Resolve(TenantSession session, string name) =>
        SafePath.Inside(Path.Combine(root, session.Tenant.Value), name) ?? throw new TenantIsolationException("The file is outside the company folder");
}

public sealed record TenantJob(TenantId Tenant, string Name);

/// <summary>Background work gets a session for exactly the company of the job, never an ambient or shared one.</summary>
public sealed class TenantJobRunner(TenantDatabases databases)
{
    public T Run<T>(TenantJob job, IReadOnlySet<string> permissions, Func<TenantSession, SqliteConnection, T> work)
    {
        var session = new TenantSession(job.Tenant, $"job:{job.Name}", permissions);
        using var connection = databases.Open(session);
        return work(session, connection);
    }
}
