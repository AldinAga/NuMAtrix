using Microsoft.Data.Sqlite;
using NexORIS.Core;

namespace NexORIS.Prototype.Tests;

public sealed class ReportRecipientsTests : IDisposable
{
    private static readonly TimeZoneInfo Belgrade = TimeZoneInfo.FindSystemTimeZoneById("Europe/Belgrade");
    private static readonly DateTimeOffset Now = new(2026, 12, 21, 9, 0, 0, TimeSpan.FromHours(1));
    private static readonly TenantId A = new("company-a"), B = new("company-b");
    private readonly string _folder = Directory.CreateTempSubdirectory("nexoris-recipients-").FullName;
    private readonly ReportRecipients _recipients;

    public ReportRecipientsTests()
    {
        foreach (var tenant in new[] { A, B })
            TenantDatabases.Create(File(tenant), tenant);
        _recipients = new(new TenantDatabases(new[] { A, B }.ToDictionary(t => t, File)), t => t == A ? ["P1", "P2"] : ["B1"], (t, id) => (t.Value, id) switch
        {
            ("company-a", "u-direktor") => ("direktor@firma.test", true),
            ("company-a", "u-blocked") => ("bivsi@firma.test", false),
            ("company-b", "u-b") => ("b@druga.test", true),
            _ => null,
        });
    }

    public void Dispose() => Directory.Delete(_folder, recursive: true);

    private string File(TenantId tenant) => Path.Combine(_folder, $"{tenant}.db");
    private static TenantSession Session(string permission, TenantId? tenant = null) => new(tenant ?? A, "u-superadmin", new HashSet<string> { permission });
    private static readonly TenantSession Administrator = Session(ReportRecipients.Manage);
    private static ReportRecipient Row(string id = "r1") => new(id, "Direktor", true, "u-direktor", null, ["summary"], [], [DayOfWeek.Monday, DayOfWeek.Saturday], new(20, 30), false);

    [Fact]
    public void Every_save_stays_as_a_version_with_its_author_and_time()
    {
        Assert.Equal(0, _recipients.History(Administrator).Current.Version);
        var first = _recipients.Save(Administrator, 0, [Row()], Now);
        _recipients.Save(Administrator, 1, [Row() with { Time = new(7, 0), PreviousDay = true }], Now.AddHours(1));
        var history = _recipients.History(Session(ReportRecipients.Read));
        Assert.Equal((1, Now, "u-superadmin", new TimeOnly(20, 30)), (first.Version, first.SavedAt, history.Version(1).SavedBy, history.Version(1).Rows[0].Time));
        Assert.Equal((2, Now.AddHours(1), new TimeOnly(7, 0)), (history.Current.Version, history.Current.SavedAt, history.Current.Rows[0].Time));
        // Saving without a change makes no version.
        Assert.Equal(2, _recipients.Save(Administrator, 2, history.Current.Rows, Now.AddHours(2)).Version);
    }

    [Fact]
    public void A_list_saved_with_a_clock_that_ran_ahead_works_after_it_is_saved_again()
    {
        _recipients.Save(Administrator, 0, [Row()], Now);
        ReportRecipient[] rows = [Row() with { Time = new(21, 0) }, Row("r2")];
        _recipients.Save(Administrator, 1, rows, Now.AddYears(1));
        DateTimeOffset? Owed(string id) => _recipients.History(Administrator).Owed(id, new(2026, 12, 21), Belgrade);
        Assert.Null(Owed("r2"));
        Assert.Equal(new DateTimeOffset(2026, 12, 21, 20, 30, 0, TimeSpan.FromHours(1)), Owed("r1"));
        Assert.Equal(3, _recipients.Save(Administrator, 2, _recipients.History(Administrator).Current.Rows, Now.AddMinutes(1)).Version);
        Assert.Equal(new DateTimeOffset(2026, 12, 21, 20, 30, 0, TimeSpan.FromHours(1)), Owed("r2"));
        Assert.Equal(new DateTimeOffset(2026, 12, 21, 21, 0, 0, TimeSpan.FromHours(1)), Owed("r1"));
        Assert.Equal(Now.AddMinutes(1), _recipients.History(Administrator).FirstSaved("r2"));
    }

    [Fact]
    public void Two_people_cannot_overwrite_each_other()
    {
        _recipients.Save(Administrator, 0, [Row()], Now);
        Assert.Throws<RecipientListChangedException>(() => _recipients.Save(Administrator, 0, [Row("r2")], Now));
        Assert.Equal("r1", _recipients.History(Administrator).Current.Rows.Single().Id);
    }

    [Fact]
    public void Only_the_permission_opens_the_list_and_only_in_the_own_company()
    {
        Assert.Throws<UnauthorizedAccessException>(() => _recipients.Save(Session(ReportRecipients.Read), 0, [Row()], Now));
        Assert.Throws<UnauthorizedAccessException>(() => _recipients.History(Session("reports.view")));
        Assert.Throws<UnauthorizedAccessException>(() => _recipients.Check(Session(ReportRecipients.Read), [Row()]));
        _recipients.Save(Administrator, 0, [Row()], Now);
        var other = Session(ReportRecipients.Manage, B);
        Assert.Empty(_recipients.History(other).Current.Rows);
        // Users and shops of one company are unknown in the other.
        Assert.Equal([new("r1", "userId", "unknown"), new("r1", "shops", "unknown")], _recipients.Check(other, [Row() with { Shops = ["P1"] }]));
        Assert.Empty(_recipients.Check(other, [Row() with { UserId = "u-b", Shops = ["B1"] }]));
    }

    [Fact]
    public void Another_person_needs_a_new_line()
    {
        _recipients.Save(Administrator, 0, [Row()], Now);
        var other = Row() with { UserId = null, Email = "nova@firma.test" };
        Assert.Equal([new("r1", "email", "personChanged")], Assert.Throws<RecipientListRefusedException>(() => _recipients.Save(Administrator, 1, [other], Now)).Problems);
        Assert.Equal([new("r1", "userId", "personChanged")], Assert.Throws<RecipientListRefusedException>(() => _recipients.Save(Administrator, 1, [Row() with { UserId = "u-blocked" }], Now)).Problems);
        _recipients.Save(Administrator, 1, [other with { Id = "r2" }], Now);
        Assert.Equal(3, _recipients.Save(Administrator, 2, [other with { Id = "r2", Email = "Nova@firma.test" }], Now).Version);
    }

    [Fact]
    public void Saved_versions_cannot_be_changed()
    {
        _recipients.Save(Administrator, 0, [Row()], Now);
        using var db = new SqliteConnection($"Data Source={File(A)};Pooling=False");
        db.Open();
        foreach (var sql in new[] { "UPDATE report_recipients SET saved_by = 'x'", "DELETE FROM report_recipients", "REPLACE INTO report_recipients VALUES (1, 1, 'x', '[]')" })
        {
            using var command = db.CreateCommand();
            command.CommandText = sql;
            Assert.Contains("cannot be changed", Assert.Throws<SqliteException>(() => command.ExecuteNonQuery()).Message);
        }
    }

    [Fact]
    public void The_identifier_of_a_removed_line_is_not_used_again()
    {
        _recipients.Save(Administrator, 0, [Row()], Now);
        _recipients.Save(Administrator, 1, [], Now);
        Assert.Equal([new("r1", "id", "removed")], Assert.Throws<RecipientListRefusedException>(() => _recipients.Save(Administrator, 2, [Row()], Now)).Problems);
        Assert.Empty(_recipients.Check(Administrator, [Row(ReportRecipient.NewId())]));
    }

    public static TheoryData<ReportRecipient, string, string> Wrong => new()
    {
        { Row("Red 1"), "id", "invalid" },
        { Row() with { Name = " " }, "name", "required" },
        { Row() with { Name = "a\nb" }, "name", "invalid" },
        { Row() with { UserId = null }, "email", "required" },
        { Row() with { Email = "a@firma.test" }, "email", "userOrEmail" },
        { Row() with { UserId = null, Email = "Ana <a@firma.test>" }, "email", "invalid" },
        { Row() with { UserId = null, Email = "a@firma.test,b@firma.test" }, "email", "invalid" },
        { Row() with { UserId = null, Email = "a@firma.test\n" }, "email", "invalid" },
        { Row() with { UserId = null, Email = "a@firma" }, "email", "invalid" },
        { Row() with { UserId = "u-nobody" }, "userId", "unknown" },
        { Row() with { Reports = [] }, "reports", "required" },
        { Row() with { Reports = ["payroll"] }, "reports", "invalid" },
        { Row() with { Shops = ["P9"] }, "shops", "unknown" },
        { Row() with { Days = [] }, "days", "required" },
        { Row() with { Days = [DayOfWeek.Monday, DayOfWeek.Monday] }, "days", "invalid" },
    };

    [Theory, MemberData(nameof(Wrong))]
    public void A_wrong_line_is_named_with_its_field_and_not_saved(ReportRecipient row, string field, string code)
    {
        Assert.Equal([new(row.Id, field, code)], _recipients.Check(Administrator, [row]));
        Assert.Throws<RecipientListRefusedException>(() => _recipients.Save(Administrator, 0, [row], Now));
        Assert.Equal(0, _recipients.History(Administrator).Current.Version);
    }

    [Fact]
    public void Warnings_are_shown_but_do_not_stop_saving()
    {
        ReportRecipient[] rows =
        [
            Row("r1") with { UserId = "u-blocked" },
            Row("r2") with { UserId = null, Email = "spolja@drugde.test", Reports = ["contracts"] },
            Row("r3"),
            // The same address typed by hand, one common report, day and shop.
            Row("r4") with { UserId = null, Email = "Direktor@firma.test", Reports = ["summary", "takings"], Shops = ["P1"], Days = [DayOfWeek.Monday] },
            Row("r5") with { Reports = ["takings"], Shops = ["P2"] },
        ];
        Assert.Equal([new("r1", "userId", "noAddress", true), new("r2", "reports", "buyersToTypedAddress", true), new("r4", "reports", "sentTwice", true)], _recipients.Check(Administrator, rows));
        Assert.Equal(1, _recipients.Save(Administrator, 0, rows, Now).Version);
        Assert.Equal([new("r1", "id", "duplicate")], _recipients.Check(Administrator, [Row(), Row() with { Reports = ["takings"] }]));
    }

    [Theory]
    [InlineData("2026-12-23", 20, 30, "2026-12-23T19:30:00Z")] // winter
    [InlineData("2026-07-01", 20, 30, "2026-07-01T18:30:00Z")] // summer
    [InlineData("2026-03-29", 2, 30, "2026-03-29T01:30:00Z")]  // 02:30 does not exist, so 03:30
    [InlineData("2026-10-25", 2, 30, "2026-10-25T00:30:00Z")]  // 02:30 comes twice, the first one
    public void Local_time_holds_through_the_year(string day, int hour, int minute, string expected) =>
        Assert.Equal(DateTimeOffset.Parse(expected), (Row() with { Time = new(hour, minute) }).Due(DateOnly.Parse(day), Belgrade));

    [Fact]
    public void A_morning_report_covers_the_day_before_and_the_days_are_business_days()
    {
        _recipients.Save(Administrator, 0, [Row() with { PreviousDay = true, Time = new(7, 0) }], Now);
        var history = _recipients.History(Administrator);
        Assert.Equal(DateTimeOffset.Parse("2026-12-27T06:00:00Z"), history.Owed("r1", new(2026, 12, 26), Belgrade));
        Assert.Null(history.Owed("r1", new(2026, 12, 27), Belgrade));
    }

    [Fact]
    public void Moving_the_time_keeps_the_original_moment_of_a_report_that_is_already_late()
    {
        _recipients.Save(Administrator, 0, [Row()], Now);
        // Wednesday noon: Monday's report was due at 20:30 and has not gone out. Another line is saved as well.
        _recipients.Save(Administrator, 1, [Row() with { Time = new(20, 0) }, Row("r2")], Now.AddDays(2));
        var history = _recipients.History(Administrator);
        Assert.Equal(new DateTimeOffset(2026, 12, 21, 20, 30, 0, TimeSpan.FromHours(1)), history.Owed("r1", new(2026, 12, 21), Belgrade));
        Assert.Null(history.Owed("r2", new(2026, 12, 21), Belgrade));

        // On the day itself: from 20:30 to 08:00, which has passed, so it is due at the moment of the change.
        _recipients.Save(Administrator, 2, [Row() with { Time = new(8, 0) }], Now.AddDays(5));
        Assert.Equal(Now.AddDays(5), _recipients.History(Administrator).Owed("r1", new(2026, 12, 26), Belgrade));
    }

    [Fact]
    public void A_day_that_is_added_later_is_not_sent_for_the_past()
    {
        _recipients.Save(Administrator, 0, [Row()], Now);
        _recipients.Save(Administrator, 1, [Row() with { Days = [DayOfWeek.Tuesday] }], Now.AddDays(2));
        Assert.Null(_recipients.History(Administrator).Owed("r1", new(2026, 12, 22), Belgrade));
        Assert.NotNull(_recipients.History(Administrator).Owed("r1", new(2026, 12, 29), Belgrade));
    }
}
