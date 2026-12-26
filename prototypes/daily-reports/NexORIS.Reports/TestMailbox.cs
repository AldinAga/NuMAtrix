using System.Collections.Concurrent;
using System.Net;
using System.Net.Sockets;
using System.Text;
using MimeKit;

namespace NexORIS.Reports;

public enum Fault { None, Busy, UnknownAddress, BreakBeforeAnswer }

/// <summary>A mail server on this computer that keeps every message in memory and never passes one on. It can fail on request.</summary>
public sealed class TestMailbox : IDisposable
{
    private readonly TcpListener listener = new(IPAddress.Loopback, 0);

    public TestMailbox()
    {
        listener.Start();
        _ = Accept();
    }

    public int Port => ((IPEndPoint)listener.LocalEndpoint).Port;

    public ConcurrentQueue<MimeMessage> Messages { get; } = [];

    /// <summary>Asked once for each message, with the address of the recipient.</summary>
    public Func<string, Fault> Behavior { get; set; } = _ => Fault.None;

    private async Task Accept()
    {
        try
        {
            while (true)
                _ = Serve(await listener.AcceptTcpClientAsync());
        }
        catch (Exception e) when (e is ObjectDisposedException or SocketException) { /* The mailbox was closed. */ }
    }

    private async Task Serve(TcpClient client)
    {
        using var connection = client;
        using var stream = client.GetStream();
        using var reader = new StreamReader(stream, Encoding.Latin1);
        Task Say(string text) => stream.WriteAsync(Encoding.ASCII.GetBytes(text + "\r\n")).AsTask();
        var fault = Fault.None;
        try
        {
            await Say("220 test mailbox");
            while (await reader.ReadLineAsync() is { } line)
            {
                var command = line.Split(' ', ':')[0].ToUpperInvariant();
                if (command == "RCPT")
                    fault = Behavior(line.Split('<', '>')[1]);
                if (command == "DATA" && fault != Fault.Busy)
                {
                    await Say("354 go on");
                    var text = new StringBuilder();
                    while (await reader.ReadLineAsync() is { } part && part != ".")
                        text.Append(part.StartsWith('.') ? part[1..] : part).Append("\r\n");
                    Messages.Enqueue(MimeMessage.Load(new MemoryStream(Encoding.Latin1.GetBytes(text.ToString()))));
                    if (fault == Fault.BreakBeforeAnswer)
                        return;
                    await Say("250 stored");
                    continue;
                }
                await Say(command switch
                {
                    "RCPT" when fault == Fault.UnknownAddress => "550 no such mailbox",
                    "DATA" => "451 busy, try later",
                    "QUIT" => "221 bye",
                    _ => "250 ok",
                });
                if (command == "QUIT")
                    return;
            }
        }
        catch (IOException) { /* The client left. */ }
    }

    public void Dispose() => listener.Stop();
}
