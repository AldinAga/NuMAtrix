using System.Net;
using MailKit;
using MailKit.Net.Smtp;
using MailKit.Security;
using MimeKit;

namespace NexORIS.Reports;

public enum Outcome
{
    /// <summary>The mail server took over the message. That does not prove that a person received it.</summary>
    Accepted,
    /// <summary>Nothing was delivered; trying again may help.</summary>
    Temporary,
    /// <summary>Nothing was delivered and trying again cannot help.</summary>
    Permanent,
    /// <summary>The connection broke during sending, so the message may or may not have been delivered.</summary>
    Unknown,
}

public interface ITransport
{
    (Outcome Result, string Detail) Send(MimeMessage message);
}

public static class Mail
{
    /// <summary>One message for one recipient: a wrong address does not hold up the others, and nobody sees the list.</summary>
    public static MimeMessage Compose(Run run, IReadOnlyList<ReportFile> files, Delivery delivery, string sender, string senderName)
    {
        var body = new BodyBuilder { TextBody = run.Body, HtmlBody = $"<div style=\"font-family:Nunito,Segoe UI,Arial,sans-serif;font-size:15px;line-height:1.5;color:#1C1A20;white-space:pre-line\">{WebUtility.HtmlEncode(run.Body)}</div>" };
        foreach (var file in files)
            body.Attachments.Add(file.Name, file.Content, new ContentType("application", "pdf"));
        var message = new MimeMessage { Subject = run.Subject, MessageId = delivery.MessageId, Date = run.Created, Body = body.ToMessageBody() };
        message.From.Add(new MailboxAddress(senderName, sender));
        message.To.Add(MailboxAddress.Parse(delivery.Recipient));
        // Tells an automatic reply, such as "out of office", to stay silent (RFC 3834).
        message.Headers.Add("Auto-Submitted", "auto-generated");
        return message;
    }
}

/// <summary>Sends to a mail server on this computer. A real server also needs TLS and sign-in, which the prototype leaves out on purpose.</summary>
public sealed class LocalSmtp : ITransport
{
    private readonly string host;
    private readonly int port;
    private readonly TimeSpan limit;

    public LocalSmtp(string host, int port, TimeSpan? limit = null)
    {
        if (TestOnly.RefuseHost(host) is { } reason)
            throw new InvalidOperationException(reason);
        (this.host, this.port, this.limit) = (host, port, limit ?? TimeSpan.FromMinutes(2));
    }

    public (Outcome, string) Send(MimeMessage message)
    {
        // Every address is checked here again, because this is the last place before the network. The envelope is made of the checked
        // addresses only; left to itself, MailKit would also read others, such as Resent-To.
        var sender = message.From.Mailboxes.Single();
        MailboxAddress[] recipients = [.. message.To.Mailboxes, .. message.Cc.Mailboxes, .. message.Bcc.Mailboxes];
        if (recipients.Append(sender).Select(m => TestOnly.Refuse(m.Address)).OfType<string>().FirstOrDefault() is { } reason)
            return (Outcome.Permanent, reason);
        // The limit covers the whole conversation and is shorter than the lease of a delivery, so that nobody else sends the same message meanwhile.
        using var stop = new CancellationTokenSource(limit);
        using var client = new SmtpClient { Timeout = (int)limit.TotalMilliseconds };
        var sending = false;
        try
        {
            client.Connect(host, port, SecureSocketOptions.None, stop.Token);
            sending = true;
            var answer = client.Send(message, sender, recipients, stop.Token);
            sending = false;
            try { client.Disconnect(true, stop.Token); }
            catch (Exception e) when (IsNetwork(e)) { /* The message is already accepted. */ }
            return (Outcome.Accepted, answer.ResponseText);
        }
        catch (SmtpCommandException e)
        {
            return ((int)e.StatusCode >= 500 ? Outcome.Permanent : Outcome.Temporary, $"{(int)e.StatusCode} {e.Message}");
        }
        catch (Exception e) when (IsNetwork(e))
        {
            return (sending ? Outcome.Unknown : Outcome.Temporary, e.Message);
        }
    }

    private static bool IsNetwork(Exception e) => e is IOException or System.Net.Sockets.SocketException or ProtocolException or ServiceNotConnectedException or TimeoutException or OperationCanceledException;
}
