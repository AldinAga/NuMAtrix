using MimeKit;

namespace NexORIS.Reports.Tests;

public class ScheduleTests
{
    private static readonly TimeZoneInfo Belgrade = TimeZoneInfo.FindSystemTimeZoneById("Europe/Belgrade");
    private static Schedule At(int hour, int minute = 0) => new("s", "S", [ReportKind.Summary], [], [DayOfWeek.Saturday], new(hour, minute), new(2026, 1, 1), ["g"]);

    [Theory]
    [InlineData("2026-12-23", 20, 30, "2026-12-23T19:30:00Z")] // winter
    [InlineData("2026-07-01", 20, 30, "2026-07-01T18:30:00Z")] // summer
    [InlineData("2026-03-29", 2, 30, "2026-03-29T01:30:00Z")]  // 02:30 does not exist, so 03:30
    [InlineData("2026-10-25", 2, 30, "2026-10-25T00:30:00Z")]  // 02:30 comes twice, the first one
    public void Local_time_holds_through_the_year(string day, int hour, int minute, string expected) =>
        Assert.Equal(DateTimeOffset.Parse(expected), At(hour, minute).Due(DateOnly.Parse(day), Belgrade));

    [Fact]
    public void A_morning_report_covers_the_day_before()
    {
        var schedule = At(7) with { PreviousDay = true };
        Assert.Equal(DateTimeOffset.Parse("2026-12-27T06:00:00Z"), schedule.Due(new(2026, 12, 26), Belgrade));
        // The chosen days are business days: Saturday is reported although it is sent on Sunday.
        Assert.True(schedule.Covers(new(2026, 12, 26)));
        Assert.False(schedule.Covers(new(2026, 12, 27)));
    }

    private static string Demo => File.ReadAllText(Path.Combine(AppContext.BaseDirectory, "demo.schedules.json"));

    [Theory]
    [InlineData("vlasnik@numatrix.test", "vlasnik@example.com", "only to addresses ending in .test")]
    [InlineData("vlasnik@numatrix.test", "Ana <a@example.com>, b@x.test", "only to addresses ending in .test")]
    [InlineData("izvestaji@numatrix.test", "izvestaji@example.com", "only to addresses ending in .test")]
    [InlineData("127.0.0.1", "smtp.example.com", "only through this computer")]
    [InlineData("Europe/Belgrade", "Europe/Nowhere", "unknown time zone")]
    [InlineData("\"recipients\": [\"racunovodstvo\"]", "\"recipients\": [\"nema\"]", "unknown group")]
    [InlineData("[\"racunovodstvo@numatrix.test\"]", "[]", "is empty")]
    [InlineData("\"id\": \"uprava-vece\"", "\"id\": \"prodavnica-2-vece\"", "appears twice")]
    [InlineData("\"catchUpDays\": 7", "\"catchUpDays\": 0", "at least 1")]
    [InlineData("\"catchUpDays\"", "\"cathcUpDays\"", "cathcUpDays")]
    public void A_wrong_setting_is_refused_before_use(string before, string after, string reason)
    {
        Assert.Contains(before, Demo);
        Assert.Contains(reason, Assert.ThrowsAny<Exception>(() => ScheduleBook.Parse(Demo.Replace(before, after))).Message);
    }

    [Fact]
    public void The_transport_refuses_real_people_on_its_own()
    {
        Assert.Throws<InvalidOperationException>(() => new LocalSmtp("smtp.example.com", 25));
        using var mailbox = new TestMailbox();
        var message = new MimeMessage { Body = new TextPart("plain") { Text = "x" } };
        message.From.Add(MailboxAddress.Parse("a@numatrix.test"));
        message.To.Add(MailboxAddress.Parse("b@numatrix.test"));
        message.Bcc.Add(MailboxAddress.Parse("person@example.com"));
        Assert.Equal(Outcome.Permanent, new LocalSmtp("127.0.0.1", mailbox.Port).Send(message).Item1);
        Assert.Empty(mailbox.Messages);

        // An address that only a header names does not get into the envelope, and neither does a real sender.
        message.Bcc.Clear();
        message.ResentTo.Add(MailboxAddress.Parse("person@example.com"));
        message.ResentFrom.Add(MailboxAddress.Parse("a@numatrix.test"));
        var asked = new List<string>();
        mailbox.Behavior = address => { asked.Add(address); return Fault.None; };
        Assert.Equal(Outcome.Accepted, new LocalSmtp("127.0.0.1", mailbox.Port).Send(message).Item1);
        Assert.Equal(["b@numatrix.test"], asked);
        message.From.Clear();
        message.From.Add(MailboxAddress.Parse("person@example.com"));
        Assert.Equal(Outcome.Permanent, new LocalSmtp("127.0.0.1", mailbox.Port).Send(message).Item1);
    }
}
