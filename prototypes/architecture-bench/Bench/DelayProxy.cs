using System.Collections.Concurrent;
using System.Diagnostics;
using System.Net;
using System.Net.Sockets;

namespace Bench;

/// <summary>
/// TCP relay that adds a one-way delay and a line speed in each direction and counts round trips.
/// It stands in for `tc netem`, which this kernel lacks. It does not imitate loss, jitter or TCP slow start,
/// and the delay does not apply to opening the TCP connection itself.
/// </summary>
public sealed class DelayProxy : IDisposable
{
    readonly TcpListener listener = new(IPAddress.Loopback, 0);
    readonly int target;
    long turns, up, down;
    int lastDirection;
    readonly Lock gate = new();
    volatile bool cutNextReply;

    public double OneWayMs { get; set; }
    public double MegabitPerSecond { get; set; }
    public int Port => ((IPEndPoint)listener.LocalEndpoint).Port;

    public DelayProxy(int target)
    {
        this.target = target;
        listener.Start();
        new Thread(Accept) { IsBackground = true }.Start();
    }

    /// <summary>Loses the next reply from the server and drops that connection, as a failed link would.</summary>
    public void CutNextReply() => cutNextReply = true;

    /// <summary>Requests that followed a reply since the last call, and bytes in each direction. One connection at a time.</summary>
    public (long RoundTrips, long Up, long Down) TakeCounters()
    {
        lock (gate)
        {
            var result = (turns, up, down);
            turns = up = down = 0;
            lastDirection = 0;
            return result;
        }
    }

    void Accept()
    {
        try
        {
            while (true)
            {
                var client = listener.AcceptTcpClient();
                var server = new TcpClient("127.0.0.1", target);
                client.NoDelay = server.NoDelay = true;
                Relay(client, server, 1);
                Relay(server, client, 2);
            }
        }
        catch (SocketException) { }
    }

    void Relay(TcpClient from, TcpClient to, int direction)
    {
        var queue = new BlockingCollection<(byte[] Data, long Due)>(4096);
        new Thread(() =>
        {
            var buffer = new byte[65536];
            long lineFree = 0;
            try
            {
                var stream = from.GetStream();
                for (int n; (n = stream.Read(buffer)) > 0;)
                {
                    long now = Stopwatch.GetTimestamp();
                    if (direction == 2 && cutNextReply)
                    {
                        cutNextReply = false;
                        break;
                    }
                    lock (gate)
                    {
                        if (direction == 1 && lastDirection != 1) turns++;
                        lastDirection = direction;
                        if (direction == 1) up += n; else down += n;
                    }
                    double sendMs = MegabitPerSecond > 0 ? n * 8 / (MegabitPerSecond * 1000) : 0;
                    lineFree = Math.Max(now, lineFree) + (long)(sendMs * Stopwatch.Frequency / 1000);
                    queue.Add((buffer[..n], lineFree + (long)(OneWayMs * Stopwatch.Frequency / 1000)));
                }
            }
            catch (IOException) { }
            catch (ObjectDisposedException) { }
            queue.CompleteAdding();
            // Closing the sending side as well ends the opposite relay.
            from.Close();
        }) { IsBackground = true }.Start();

        new Thread(() =>
        {
            try
            {
                var stream = to.GetStream();
                foreach (var (data, due) in queue.GetConsumingEnumerable())
                {
                    WaitUntil(due);
                    stream.Write(data);
                }
            }
            catch (IOException) { }
            catch (ObjectDisposedException) { }
            to.Close();
        }) { IsBackground = true }.Start();
    }

    static void WaitUntil(long due)
    {
        while (true)
        {
            double ms = (due - Stopwatch.GetTimestamp()) * 1000.0 / Stopwatch.Frequency;
            if (ms <= 0) return;
            if (ms > 1.5) Thread.Sleep((int)(ms - 1)); else Thread.SpinWait(50);
        }
    }

    public void Dispose() => listener.Stop();
}
