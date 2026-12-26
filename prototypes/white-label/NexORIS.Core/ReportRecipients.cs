using System.Text.Json;
using System.Text.RegularExpressions;
using Microsoft.Data.Sqlite;

namespace NexORIS.Core;

/// <summary>One line of the settings "who gets the daily reports": a user of the system or a typed address, with the reports, shops and time.</summary>
/// <param name="Id">Belongs to one person: another user or address needs a new line, so that nobody gets reports from before they were on the list. Never used again after the line is removed. See <see cref="NewId"/>.</param>
/// <param name="UserId">Either this or <paramref name="Email"/>. The address of a user is read when a report is sent, so a blocked user gets nothing.</param>
/// <param name="Reports">Names from <see cref="ReportRecipients.Reports"/>.</param>
/// <param name="Shops">Identifiers of shops; empty means every shop, also one that is opened later.</param>
/// <param name="Days">Business days that are reported, not days of sending.</param>
/// <param name="Time">Local time of the company.</param>
/// <param name="PreviousDay">True for a morning message about the day before.</param>
public sealed record ReportRecipient(string Id, string Name, bool Active, string? UserId, string? Email, IReadOnlyList<string> Reports, IReadOnlyList<string> Shops,
    IReadOnlyList<DayOfWeek> Days, TimeOnly Time, bool PreviousDay)
{
    public static string NewId() => Guid.NewGuid().ToString("N");

    public DateOnly SendingDay(DateOnly day) => PreviousDay ? day.AddDays(1) : day;

    /// <summary>The moment when the report on a business day is due.</summary>
    public DateTimeOffset Due(DateOnly day, TimeZoneInfo zone)
    {
        var local = SendingDay(day).ToDateTime(Time);
        // In spring one hour does not exist; the report is then due an hour later. In autumn one hour comes twice; the first one counts.
        if (zone.IsInvalidTime(local))
            local = local.AddHours(1);
        var offset = zone.IsAmbiguousTime(local) ? zone.GetAmbiguousTimeOffsets(local).Max() : zone.GetUtcOffset(local);
        return new DateTimeOffset(local, offset).ToUniversalTime();
    }

    /// <summary>The address to send to, or null when the user is unknown, blocked or has no address.</summary>
    public string? Address(Func<string, (string Email, bool Active)?> user) =>
        UserId is null ? Email : user(UserId) is { Active: true, Email: { Length: > 0 } email } ? email : null;
}

/// <summary>The whole list as it was saved once. Version 0 is the empty list before the first save.</summary>
public sealed record RecipientList(int Version, DateTimeOffset SavedAt, string SavedBy, IReadOnlyList<ReportRecipient> Rows)
{
    public static readonly RecipientList Empty = new(0, DateTimeOffset.MinValue, "", []);

    public ReportRecipient? Row(string id) => Rows.SingleOrDefault(r => r.Id == id);
}

/// <param name="Code">A stable code; the text comes from the language files.</param>
/// <param name="Field">Name of the property in camel case, for display next to the field.</param>
/// <param name="Warning">A warning is shown but does not stop saving.</param>
public sealed record RecipientProblem(string Row, string Field, string Code, bool Warning = false);

public sealed class RecipientListRefusedException(IReadOnlyList<RecipientProblem> problems)
    : Exception(string.Join("; ", problems.Select(p => $"{p.Field}: {p.Code}")))
{
    public IReadOnlyList<RecipientProblem> Problems { get; } = problems;
}

/// <summary>Somebody else saved the list after it was loaded. Load it again.</summary>
public sealed class RecipientListChangedException(int current) : Exception($"The list is already at version {current}");

/// <summary>All saved versions, oldest first. The sender needs them to know what was agreed at the moment when a report fell due.</summary>
public sealed class RecipientHistory(IReadOnlyList<RecipientList> versions)
{
    public RecipientList Current => versions.Count == 0 ? RecipientList.Empty : versions[^1];

    public RecipientList Version(int number) => versions.Single(v => v.Version == number);

    public DateTimeOffset? FirstSaved(string id) => versions.Where(v => v.Row(id) is not null).Min(v => (DateTimeOffset?)v.SavedAt);

    /// <summary>
    /// When the report on a business day became due under the current list, or null when it is not owed.
    /// A line never brings reports that were due before it was saved or while it was switched off, and one that is switched on again starts with the next report.
    /// A change of the time does not lose a report that is still owed, and does not hide that it is late.
    /// </summary>
    public DateTimeOffset? Owed(string id, DateOnly day, TimeZoneInfo zone)
    {
        (DateTimeOffset Due, DateTimeOffset Since)? owed = null;
        for (var i = 0; i < versions.Count; i++)
        {
            var version = versions[i];
            // Every version works no later than the one that followed it, also when it was saved with a clock running ahead.
            var from = versions.Skip(i).Min(v => v.SavedAt);
            if (version.Row(id) is not { Active: true } row || !row.Days.Contains(day.DayOfWeek))
            {
                owed = null;
                continue;
            }
            var due = row.Due(day, zone);
            if (owed is not { } before)
                owed = due >= from ? (due, due) : null;
            else if (before.Due != due)
                owed = (due, before.Since < from ? before.Since : due > from ? due : from);
        }
        return owed?.Since;
    }
}

/// <summary>
/// The list of recipients in the database of the company. It is always saved whole, every save stays as a version with its author,
/// and only a person with <see cref="Manage"/> may save.
/// A new line and a new time work from the next report that falls due. The choice of reports and shops works for every report that is made from then on, also a late or final one.
/// </summary>
/// <param name="shops">Identifiers of the shops of a company that may be chosen.</param>
/// <param name="user">Address and state of a user of a company; the identifier must belong to one person for good. Null when that company has no such user.</param>
public sealed partial class ReportRecipients(TenantDatabases databases, Func<TenantId, IReadOnlyCollection<string>> shops, Func<TenantId, string, (string Email, bool Active)?> user)
{
    public const string Manage = "reports.recipients.manage";
    /// <summary>For the program that sends. The list holds private addresses, so reading it is not free either.</summary>
    public const string Read = "reports.recipients.read";

    public const string Contracts = "contracts", Takings = "takings", Summary = "summary";
    public static readonly IReadOnlyList<string> Reports = [Contracts, Takings, Summary];

    public RecipientHistory History(TenantSession session)
    {
        if (!session.Permissions.Contains(Manage))
            session.Demand(Read);
        using var db = Open(session);
        return new(Load(db, null));
    }

    /// <summary>Everything that is wrong or worth a warning, for display while the person is typing. Saving checks the same again.</summary>
    public IReadOnlyList<RecipientProblem> Check(TenantSession session, IReadOnlyList<ReportRecipient> rows)
    {
        session.Demand(Manage);
        return [.. Problems(rows, shops(session.Tenant), id => user(session.Tenant, id))];
    }

    /// <param name="loaded">The version that the person was looking at.</param>
    /// <returns>The new version, or the current one when nothing was changed.</returns>
    public RecipientList Save(TenantSession session, int loaded, IReadOnlyList<ReportRecipient> rows, DateTimeOffset now)
    {
        if (Check(session, rows).Where(p => !p.Warning).ToList() is { Count: > 0 } errors)
            throw new RecipientListRefusedException(errors);
        using var db = Open(session);
        using var transaction = db.BeginTransaction(deferred: false);
        var versions = Load(db, transaction);
        var current = new RecipientHistory(versions).Current;
        if (current.Version != loaded)
            throw new RecipientListChangedException(current.Version);
        var used = versions.SelectMany(v => v.Rows).Select(r => r.Id).ToHashSet();
        var refused = rows.Where(r => used.Contains(r.Id)).Select(r => current.Row(r.Id) is not { } before ? new RecipientProblem(r.Id, "id", "removed")
            : before.UserId != r.UserId || !string.Equals(before.Email, r.Email, StringComparison.OrdinalIgnoreCase) ? new(r.Id, r.UserId is null ? "email" : "userId", "personChanged") : null).OfType<RecipientProblem>().ToList();
        if (refused.Count > 0)
            throw new RecipientListRefusedException(refused);
        var json = JsonSerializer.Serialize(rows, Json);
        // A list that was saved with a clock running ahead is saved again, so that it starts to work.
        if (json == JsonSerializer.Serialize(current.Rows, Json) && current.SavedAt <= now)
            return current;
        // Milliseconds, because that is what is stored.
        var at = DateTimeOffset.FromUnixTimeMilliseconds(now.ToUnixTimeMilliseconds());
        using var command = db.CreateCommand();
        command.Transaction = transaction;
        command.CommandText = "INSERT INTO report_recipients (version, saved_at, saved_by, rows) VALUES ($version, $at, $by, $rows)";
        command.Parameters.AddWithValue("$version", loaded + 1);
        command.Parameters.AddWithValue("$at", at.ToUnixTimeMilliseconds());
        command.Parameters.AddWithValue("$by", session.UserId);
        command.Parameters.AddWithValue("$rows", json);
        command.ExecuteNonQuery();
        transaction.Commit();
        return new(loaded + 1, at, session.UserId, rows);
    }

    private static IEnumerable<RecipientProblem> Problems(IReadOnlyList<ReportRecipient> rows, IReadOnlyCollection<string> known, Func<string, (string Email, bool Active)?> user)
    {
        foreach (var id in rows.GroupBy(r => r.Id).Where(g => g.Count() > 1).Select(g => g.Key))
            yield return new(id, "id", "duplicate");
        foreach (var row in rows)
        {
            if (!IdPattern().IsMatch(row.Id))
                yield return new(row.Id, "id", "invalid");
            if (string.IsNullOrWhiteSpace(row.Name))
                yield return new(row.Id, "name", "required");
            else if (row.Name.Length > 80 || row.Name.Any(char.IsControl))
                yield return new(row.Id, "name", "invalid");

            if (row.UserId is null && string.IsNullOrWhiteSpace(row.Email))
                yield return new(row.Id, "email", "required");
            else if (row.UserId is not null && row.Email is not null)
                yield return new(row.Id, "email", "userOrEmail");
            else if (row.Email is not null && (row.Email.Length > 254 || !EmailPattern().IsMatch(row.Email)))
                yield return new(row.Id, "email", "invalid");
            else if (row.UserId is not null && user(row.UserId) is null)
                yield return new(row.Id, "userId", "unknown");
            // Not an error: a user may be blocked later, and the rest of the list must still be possible to save.
            else if (row.Active && row.Address(user) is null)
                yield return new(row.Id, "userId", "noAddress", Warning: true);

            if (row.Reports.Count == 0)
                yield return new(row.Id, "reports", "required");
            else if (row.Reports.Except(Reports).Any() || row.Reports.Distinct().Count() != row.Reports.Count)
                yield return new(row.Id, "reports", "invalid");
            else if (row.Active && row.Email is not null && row.Reports.Contains(Contracts))
                yield return new(row.Id, "reports", "buyersToTypedAddress", Warning: true);

            if (row.Shops.Except(known).Any() || row.Shops.Distinct().Count() != row.Shops.Count)
                yield return new(row.Id, "shops", "unknown");
            if (row.Days.Count == 0)
                yield return new(row.Id, "days", "required");
            else if (row.Days.Any(d => !Enum.IsDefined(d)) || row.Days.Distinct().Count() != row.Days.Count)
                yield return new(row.Id, "days", "invalid");
        }
        for (var i = 1; i < rows.Count; i++)
            if (rows.Take(i).Any(other => Overlap(other, rows[i], user)))
                yield return new(rows[i].Id, "reports", "sentTwice", Warning: true);
    }

    private static bool Overlap(ReportRecipient a, ReportRecipient b, Func<string, (string Email, bool Active)?> user) => a.Active && b.Active
        && a.Address(user) is { } address && string.Equals(address, b.Address(user), StringComparison.OrdinalIgnoreCase)
        && a.Reports.Intersect(b.Reports).Any() && a.Days.Intersect(b.Days).Any()
        && (a.Shops.Count == 0 || b.Shops.Count == 0 || a.Shops.Intersect(b.Shops).Any());

    private SqliteConnection Open(TenantSession session)
    {
        var db = databases.Open(session);
        using var command = db.CreateCommand();
        command.CommandText = """
            CREATE TABLE IF NOT EXISTS report_recipients (version INTEGER PRIMARY KEY, saved_at INTEGER NOT NULL, saved_by TEXT NOT NULL, rows TEXT NOT NULL);
            CREATE TRIGGER IF NOT EXISTS report_recipients_keep BEFORE UPDATE ON report_recipients BEGIN SELECT RAISE(ABORT, 'saved versions cannot be changed'); END;
            CREATE TRIGGER IF NOT EXISTS report_recipients_stay BEFORE DELETE ON report_recipients BEGIN SELECT RAISE(ABORT, 'saved versions cannot be changed'); END;
            CREATE TRIGGER IF NOT EXISTS report_recipients_once BEFORE INSERT ON report_recipients WHEN EXISTS (SELECT 1 FROM report_recipients WHERE version = NEW.version)
                BEGIN SELECT RAISE(ABORT, 'saved versions cannot be changed'); END;
            """;
        command.ExecuteNonQuery();
        return db;
    }

    private static List<RecipientList> Load(SqliteConnection db, SqliteTransaction? transaction)
    {
        using var command = db.CreateCommand();
        command.Transaction = transaction;
        command.CommandText = "SELECT version, saved_at, saved_by, rows FROM report_recipients ORDER BY version";
        using var reader = command.ExecuteReader();
        var list = new List<RecipientList>();
        while (reader.Read())
            list.Add(new(reader.GetInt32(0), DateTimeOffset.FromUnixTimeMilliseconds(reader.GetInt64(1)), reader.GetString(2), JsonSerializer.Deserialize<List<ReportRecipient>>(reader.GetString(3), Json)!));
        return list;
    }

    private static readonly JsonSerializerOptions Json = new(JsonSerializerDefaults.Web);

    [GeneratedRegex(@"\A[a-z0-9-]{1,40}\z")]
    private static partial Regex IdPattern();

    /// <summary>One plain address, without a display name and without a second address behind a comma.</summary>
    [GeneratedRegex(@"\A[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+\z")]
    private static partial Regex EmailPattern();
}
