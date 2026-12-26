using Microsoft.Data.Sqlite;
using NexORIS.Core;

namespace NexORIS.Prototype.Tests;

/// <summary>
/// The same cases must run against the real backend and database engine; see docs/architecture/TENANT-ISOLATION.md.
/// </summary>
public sealed class TenantIsolationTests : IDisposable
{
    private static readonly TenantId A = new("company-a"), B = new("company-b");
    private readonly TempFolder _folder = new();
    private readonly TenantDatabases _databases;

    public TenantIsolationTests()
    {
        foreach (var tenant in new[] { A, B })
        {
            TenantDatabases.Create(_folder.File($"{tenant}.db"), tenant);
            using var connection = Files(tenant, tenant).Open(Session(tenant));
            Execute(connection, $"CREATE TABLE customer (name TEXT); INSERT INTO customer VALUES ('customer of {tenant}')");
        }
        _databases = new(new Dictionary<TenantId, string> { [A] = _folder.File("company-a.db"), [B] = _folder.File("company-b.db") });
    }

    public void Dispose() => _folder.Dispose();

    private TenantDatabases Files(TenantId tenant, TenantId file) => new(new Dictionary<TenantId, string> { [tenant] = _folder.File($"{file}.db") });

    private static TenantSession Session(TenantId tenant, params string[] permissions) => new(tenant, "user", permissions.ToHashSet());

    private static object? Execute(SqliteConnection connection, string sql)
    {
        using var command = connection.CreateCommand();
        command.CommandText = sql;
        return command.ExecuteScalar();
    }

    [Fact]
    public void Each_company_sees_only_its_own_rows()
    {
        foreach (var tenant in new[] { A, B })
        {
            using var connection = _databases.Open(Session(tenant));
            Assert.Equal($"customer of {tenant}", Execute(connection, "SELECT group_concat(name) FROM customer"));
        }
    }

    [Fact]
    public void Wrong_database_mapping_is_detected_on_open() =>
        Assert.Throws<TenantIsolationException>(() => Files(A, B).Open(Session(A)));

    [Fact]
    public void Unknown_company_gets_no_default_database() =>
        Assert.Throws<TenantIsolationException>(() => _databases.Open(Session(new("company-c"))));

    [Fact]
    public void Same_cache_key_does_not_cross_companies()
    {
        var cache = new TenantCache();
        Assert.Equal("a", cache.GetOrAdd(Session(A), "customer/1", () => "a"));
        Assert.Equal("b", cache.GetOrAdd(Session(B), "customer/1", () => "b"));
    }

    [Theory]
    [InlineData("../company-b/report.pdf")]
    [InlineData("..\\company-b\\report.pdf")]
    [InlineData("../company-a-old/report.pdf")]
    [InlineData("/etc/passwd")]
    [InlineData("")]
    [InlineData(".")]
    [InlineData("report.pdf:hidden")]
    public void File_name_cannot_leave_the_company_folder(string name) =>
        Assert.Throws<TenantIsolationException>(() => new TenantFiles(_folder.Path).Resolve(Session(A), name));

    [Fact]
    public void Link_to_another_company_is_refused()
    {
        Directory.CreateDirectory(_folder.File("company-a"));
        File.CreateSymbolicLink(_folder.File("company-a/report.pdf"), _folder.File("company-b.db"));
        Assert.Throws<TenantIsolationException>(() => new TenantFiles(_folder.Path).Resolve(Session(A), "report.pdf"));
        Assert.EndsWith("company-a/2026/report.pdf", new TenantFiles(_folder.Path).Resolve(Session(A), "2026/report.pdf"));
    }

    [Fact]
    public void Session_without_a_company_cannot_exist() => Assert.Throws<ArgumentNullException>(() => Session(null!));

    [Fact]
    public void Database_has_exactly_one_owner()
    {
        using var connection = _databases.Open(Session(A));
        Assert.Throws<SqliteException>(() => Execute(connection, "INSERT INTO tenant_identity VALUES (2, 'company-b')"));
    }

    [Fact]
    public void Background_job_gets_only_the_permissions_it_was_given() =>
        new TenantJobRunner(_databases).Run(new(A, "daily-report"), new HashSet<string> { "report.read" }, (session, _) =>
        {
            session.Demand("report.read");
            Assert.Throws<UnauthorizedAccessException>(() => session.Demand("report.write"));
            return true;
        });

    [Fact]
    public async Task Parallel_background_jobs_stay_in_their_company()
    {
        var runner = new TenantJobRunner(_databases);
        var results = await Task.WhenAll(Enumerable.Range(0, 100).Select(i => Task.Run(() =>
        {
            var tenant = i % 2 == 0 ? A : B;
            return (tenant, Name: runner.Run(new(tenant, "daily-report"), new HashSet<string>(), (_, c) => Execute(c, "SELECT name FROM customer")));
        })));
        Assert.All(results, r => Assert.Equal($"customer of {r.tenant}", r.Name));
    }

    [Theory]
    [InlineData("")]
    [InlineData("Company-A")]
    [InlineData("a/b")]
    [InlineData("company-a\n")]
    public void Malformed_company_id_is_refused(string id) => Assert.Throws<ArgumentException>(() => new TenantId(id));
}
