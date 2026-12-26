using System.Net;
using MimeKit;

namespace NexORIS.Reports;

/// <summary>
/// Keeps the prototype away from real people: it speaks only to a mail server on this computer,
/// and only to addresses that end in .test, which can never exist on the internet (RFC 2606).
/// </summary>
public static class TestOnly
{
    public static string? Refuse(string address) =>
        MailboxAddress.TryParse(address, out var parsed) && parsed.Address == address && address.EndsWith(".test", StringComparison.OrdinalIgnoreCase)
            ? null : $"the prototype sends only to addresses ending in .test, not to {address}";

    public static string? RefuseHost(string host) =>
        IPAddress.TryParse(host, out var ip) && IPAddress.IsLoopback(ip) ? null : $"the prototype sends only through this computer (127.0.0.1), not through {host}";
}
