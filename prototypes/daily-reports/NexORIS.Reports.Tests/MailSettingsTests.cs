using MimeKit;

namespace NexORIS.Reports.Tests;

public class MailSettingsTests
{
    private static string Demo => File.ReadAllText(Path.Combine(AppContext.BaseDirectory, "demo.mail.json"));

    [Theory]
    [InlineData("izvestaji@numatrix.test", "izvestaji@example.com", "only to addresses ending in .test")]
    [InlineData("127.0.0.1", "smtp.example.com", "only through this computer")]
    [InlineData("Europe/Belgrade", "Europe/Nowhere", "unknown time zone")]
    [InlineData("\"catchUpDays\": 7", "\"catchUpDays\": 0", "at least 1")]
    [InlineData("\"waitMinutes\": 60", "\"waitMinutes\": -1", "cannot be negative")]
    [InlineData("izvestaji@numatrix.test", "Ana <a@example.com>, b@x.test", "only to addresses ending in .test")]
    [InlineData("\"catchUpDays\"", "\"cathcUpDays\"", "cathcUpDays")]
    public void A_wrong_setting_is_refused_before_use(string before, string after, string reason)
    {
        Assert.Contains(before, Demo);
        Assert.Contains(reason, Assert.ThrowsAny<Exception>(() => MailSettings.Parse(Demo.Replace(before, after))).Message);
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
