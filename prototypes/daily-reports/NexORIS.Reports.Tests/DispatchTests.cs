using MimeKit;
using NexORIS.Core;
using static NexORIS.Reports.Tests.Bench;

namespace NexORIS.Reports.Tests;

public class DispatchTests
{
    private sealed class Answers(params Outcome[] answers) : ITransport
    {
        private int next;
        public List<MimeMessage> Seen { get; } = [];
        public (Outcome, string) Send(MimeMessage message)
        {
            Seen.Add(message);
            return (answers[Math.Min(next++, answers.Length - 1)], "answer");
        }
    }

    private sealed class Broken : IDaySource
    {
        public IReadOnlyList<ShopDay> Read(DateOnly day) => throw new IOException("the source is away");
    }

    [Fact]
    public void A_report_goes_out_once_at_its_time_to_each_recipient()
    {
        using var bench = new Bench();
        bench.Dispatcher().Tick(At(21, 20, 29));
        Assert.Empty(bench.Mailbox.Messages);
        for (var minute = 30; minute < 60; minute++)
            bench.Dispatcher().Tick(At(21, 20, minute));
        Assert.Equal(["a@numatrix.test", "b@numatrix.test"], bench.Mailbox.Messages.Select(m => m.To.ToString()));
        var message = bench.Mailbox.Messages.First();
        Assert.Equal("Zbirni dnevni pregled, sve prodavnice, 21.12.2026.", message.Subject);
        Assert.Contains("Sve prodavnice, 21.12.2026.", message.TextBody!);
        var pdf = (MimePart)Assert.Single(message.Attachments);
        Assert.Equal("zbirni-pregled_2026-12-21.pdf", pdf.FileName);
        using var content = new MemoryStream();
        pdf.Content!.DecodeTo(content);
        Assert.Equal(bench.Store.Files(bench.Store.Runs()[0].Id).Single().Content, content.ToArray());
    }

    [Fact]
    public void Buyers_are_not_named_in_the_text_of_the_message()
    {
        using var bench = new Bench();
        bench.Change(At(21, 9), r => r with { Reports = [ReportRecipients.Contracts] });
        bench.Dispatcher().Tick(At(21, 20, 30));
        Assert.All(bench.Mailbox.Messages, m => Assert.DoesNotContain("Kupac", m.TextBody + m.HtmlBody));
    }

    [Fact]
    public void A_busy_server_is_tried_again_after_growing_pauses_with_the_same_message()
    {
        using var bench = new Bench();
        var answers = new Answers(Outcome.Temporary);
        for (var now = At(21, 20, 30); now < At(23, 0); now = now.AddMinutes(1))
            bench.Dispatcher(answers).SendOnly(now, bench);
        var delivery = bench.Store.Deliveries()[0];
        Assert.Equal(DeliveryState.Failed, delivery.State);
        var attempts = bench.Store.Attempts(delivery.Id);
        Assert.Equal(Dispatcher.Pauses, attempts.Zip(attempts.Skip(1), (a, b) => b.At - a.At));
        Assert.Single(answers.Seen.Where(m => m.To.ToString() == delivery.Recipient).Select(m => m.MessageId).Distinct());
        Assert.Contains(bench.Dispatcher().Problems(At(23, 0)), p => p.Contains("nije isporučeno za a@numatrix.test"));
    }

    [Fact]
    public void An_unknown_address_fails_at_once_and_does_not_stop_the_others()
    {
        using var bench = new Bench();
        bench.Mailbox.Behavior = address => address[0] == 'a' ? Fault.UnknownAddress : Fault.None;
        for (var minute = 30; minute < 60; minute++)
            bench.Dispatcher().Tick(At(21, 20, minute));
        Assert.Equal([DeliveryState.Failed, DeliveryState.Sent], bench.Store.Deliveries().Select(d => d.State));
        Assert.Single(bench.Store.Attempts(bench.Store.Deliveries()[0].Id));

        // A person corrects the cause and asks for another try; the log keeps the first failure.
        bench.Mailbox.Behavior = _ => Fault.None;
        Assert.True(bench.Store.Retry(1, At(21, 21)));
        bench.Dispatcher().Tick(At(21, 21));
        Assert.Equal(DeliveryState.Sent, bench.Store.Deliveries()[0].State);
        Assert.Equal(["permanent", "accepted"], bench.Store.Attempts(1).Select(a => a.Result));
        Assert.False(bench.Store.Retry(1, At(21, 21)));
    }

    [Fact]
    public void A_server_that_cannot_be_reached_is_a_temporary_failure()
    {
        using var bench = new Bench();
        bench.Mailbox.Dispose();
        bench.Dispatcher().Tick(At(21, 20, 30));
        Assert.All(bench.Store.Attempts(), a => Assert.Equal("temporary", a.Result));
        Assert.All(bench.Store.Deliveries(), d => Assert.Equal(DeliveryState.Pending, d.State));
    }

    [Fact]
    public void A_broken_connection_is_recorded_as_unknown_and_the_copy_has_the_same_identifier()
    {
        using var bench = new Bench();
        var first = true;
        bench.Mailbox.Behavior = _ => first && !(first = false) ? Fault.BreakBeforeAnswer : Fault.None;
        bench.Dispatcher().Tick(At(21, 20, 30));
        bench.Dispatcher().Tick(At(21, 20, 31));
        Assert.Equal(["unknown", "accepted"], bench.Store.Attempts(1).Select(a => a.Result));
        Assert.Single(bench.Mailbox.Messages.Where(m => m.To.ToString() == "a@numatrix.test").Select(m => m.MessageId).Distinct());
    }

    [Fact]
    public void A_program_that_died_while_sending_is_replaced_after_the_lease()
    {
        using var bench = new Bench();
        bench.Dispatcher().CreateDue(At(21, 20, 30));
        var lost = bench.Store.Claim(At(21, 20, 30), TimeSpan.FromMinutes(5))!;
        bench.Dispatcher().SendDue(At(21, 20, 34));
        Assert.Equal(DeliveryState.Sending, bench.Store.Deliveries()[0].State);
        bench.Dispatcher().SendDue(At(21, 20, 35));
        Assert.Equal(DeliveryState.Sent, bench.Store.Deliveries()[0].State);
        Assert.Equal(["unknown", "accepted"], bench.Store.Attempts(lost.Id).Select(a => a.Result));
        // The lost program wakes up and reports a failure; the delivery stays sent.
        bench.Store.Finish(lost, At(21, 20, 36), DeliveryState.Pending, At(21, 20, 37), "temporary", "late");
        Assert.Equal(DeliveryState.Sent, bench.Store.Deliveries()[0].State);
    }

    [Fact]
    public async Task Eight_programs_at_once_send_each_message_once()
    {
        using var bench = new Bench();
        await Task.WhenAll(Enumerable.Range(0, 8).Select(_ => Task.Run(() => bench.Dispatcher().Tick(At(24, 20, 30)))));
        Assert.Equal(8, bench.Store.Runs().Count);
        Assert.Equal(8, bench.Mailbox.Messages.Count);
        Assert.Equal(8, bench.Mailbox.Messages.Select(m => m.MessageId).Distinct().Count());
        Assert.Equal(8, bench.Store.Attempts().Count);
    }

    [Fact]
    public void After_a_standstill_missed_days_go_out_marked_and_old_ones_are_listed()
    {
        using var bench = new Bench();
        bench.Dispatcher().Tick(new DateTimeOffset(2026, 12, 31, 9, 0, 0, TimeSpan.FromHours(1)));
        var runs = bench.Store.Runs();
        Assert.Equal(20, runs.Count);
        Assert.Equal(["2026-12-21", "2026-12-22", "2026-12-23"], runs.Where(r => r.Skipped && r.Schedule == "a").Select(r => r.Day.ToString("O")));
        Assert.Equal(14, bench.Mailbox.Messages.Count);
        Assert.All(bench.Mailbox.Messages, m => Assert.Contains("Izveštaj kasni", m.TextBody));
        Assert.Equal(6, bench.Dispatcher().Problems(At(31, 9)).Count);
    }

    [Fact]
    public void An_open_day_waits_then_goes_out_as_provisional_and_is_replaced_once()
    {
        using var bench = new Bench();
        bench.Source.LeaveOpen("prodavnica-2", new(2026, 12, 21));
        bench.Dispatcher().Tick(At(21, 21, 29));
        Assert.Empty(bench.Mailbox.Messages);
        bench.Dispatcher().Tick(At(21, 21, 30));
        bench.Dispatcher().Tick(At(21, 21, 31));
        Assert.Equal(2, bench.Mailbox.Messages.Count);
        Assert.All(bench.Mailbox.Messages, m => Assert.Contains("PRIVREMENO", m.Subject));
        Assert.Contains("PRIVREMENO:poslatoprenegoštosusveprodavnicezaključiledan", Given.TextOf(bench.Store.Files(1).Single().Content));

        bench.Source.Close("prodavnica-2", new(2026, 12, 21));
        bench.Dispatcher().Tick(At(21, 22));
        bench.Dispatcher().Tick(At(21, 22, 1));
        Assert.Equal([1, 2], bench.Store.Runs("a").Select(r => r.Version));
        Assert.Equal(4, bench.Mailbox.Messages.Count);
        Assert.EndsWith("(konačno)", bench.Mailbox.Messages.Last().Subject);
        Assert.Contains("KONAČNO:", Given.TextOf(bench.Store.Files(bench.Store.Runs("a")[1].Id).Single().Content));
    }

    [Fact]
    public void A_report_that_cannot_be_made_is_noticed_and_made_later()
    {
        using var bench = new Bench();
        var problems = new List<string>();
        bench.Dispatcher(source: new Broken()).Tick(At(21, 20, 30), problems.Add);
        Assert.Equal(2, problems.Count);
        Assert.All(problems, p => Assert.Contains("the source is away", p));
        Assert.Empty(bench.Dispatcher().Problems(At(21, 21)));
        Assert.Equal(2, bench.Dispatcher().Problems(At(21, 22)).Count(p => p.Contains("izveštaj nije napravljen")));
        bench.Dispatcher().Tick(At(21, 22));
        Assert.Equal(2, bench.Mailbox.Messages.Count);
    }

    private sealed class Slow(Func<MimeMessage, Outcome> send) : ITransport
    {
        public List<string> Seen { get; } = [];
        public (Outcome, string) Send(MimeMessage message)
        {
            Seen.Add($"{message.To}: {message.Subject}");
            return (send(message), "answer");
        }
    }

    [Fact]
    public void Slow_sending_does_not_wear_out_the_lease_of_the_next_delivery()
    {
        using var bench = new Bench();
        var (now, sent, other) = (At(21, 20, 30), 0, new Answers(Outcome.Accepted));
        var slow = new Slow(_ =>
        {
            // Four minutes each. During the second one, eight minutes after the start, another program looks for work.
            now = now.AddMinutes(4);
            if (++sent == 2)
                bench.Dispatcher(other).Tick(now);
            return Outcome.Accepted;
        });
        bench.Dispatcher(slow).Tick(() => now);
        Assert.Equal(2, slow.Seen.Count);
        Assert.Empty(other.Seen);
        Assert.Equal([At(21, 20, 34), At(21, 20, 38)], bench.Store.Attempts().Select(a => a.At));
    }

    [Fact]
    public void A_delivery_that_always_breaks_the_program_ends_and_does_not_stop_the_others()
    {
        using var bench = new Bench();
        var breaking = new Slow(m => m.To.ToString()[0] == 'a' ? throw new InvalidOperationException("boom") : Outcome.Accepted);
        for (var now = At(21, 20, 30); now < At(22, 20); now = now.AddMinutes(5))
            bench.Dispatcher(breaking).Tick(now);
        Assert.Equal([DeliveryState.Failed, DeliveryState.Sent], bench.Store.Deliveries().Select(d => d.State));
        Assert.Equal(Dispatcher.Pauses.Count + 1, bench.Store.Attempts(1).Count);
        Assert.Contains(bench.Dispatcher().Problems(At(22, 20)), p => p.Contains("boom"));
    }

    [Fact]
    public void A_program_that_dies_on_the_same_delivery_again_and_again_gives_up()
    {
        using var bench = new Bench();
        bench.Dispatcher().CreateDue(At(21, 20, 30));
        var claims = 0;
        for (var now = At(21, 20, 30); now < At(22, 20); now = now.AddMinutes(1))
            if (bench.Store.Claim(now, TimeSpan.FromMinutes(5), 9) is { Id: 1 })
                claims++;
        Assert.Equal(9, claims);
        Assert.All(bench.Store.Deliveries(), d => Assert.Equal(DeliveryState.Failed, d.State));
    }

    [Fact]
    public void A_provisional_report_never_arrives_after_the_final_one()
    {
        using var bench = new Bench();
        bench.Source.LeaveOpen("prodavnica-2", new(2026, 12, 21));
        bench.Mailbox.Behavior = _ => Fault.Busy;
        for (var now = At(21, 21, 30); now < At(21, 23); now = now.AddMinutes(1))
            bench.Dispatcher().Tick(now);
        bench.Source.Close("prodavnica-2", new(2026, 12, 21));
        bench.Mailbox.Behavior = _ => Fault.None;
        for (var now = At(21, 23); now < At(22, 10); now = now.AddMinutes(1))
            bench.Dispatcher().Tick(now);
        Assert.Equal(2, bench.Mailbox.Messages.Count);
        Assert.All(bench.Mailbox.Messages, m => Assert.EndsWith("(konačno)", m.Subject));
        Assert.Equal([DeliveryState.Superseded, DeliveryState.Superseded, DeliveryState.Sent, DeliveryState.Sent], bench.Store.Deliveries().Select(d => d.State));
        Assert.Equal("superseded", bench.Store.Attempts(1)[^1].Result);
    }

    [Fact]
    public void Retries_of_a_hanging_server_wait_for_the_next_tick()
    {
        using var bench = new Bench();
        var now = At(21, 20, 30);
        var hanging = new Slow(_ => { now = now.AddMinutes(2); return Outcome.Temporary; });
        bench.Dispatcher(hanging).Tick(() => now);
        Assert.Equal(2, hanging.Seen.Count);
    }

    [Fact]
    public void A_failure_is_worded_by_what_is_known_and_leaves_the_list_when_the_final_report_arrives()
    {
        using var bench = new Bench();
        bench.Source.LeaveOpen("prodavnica-2", new(2026, 12, 21));
        for (var now = At(21, 21, 30); now < At(22, 20); now = now.AddMinutes(5))
            bench.Dispatcher(new Answers(Outcome.Unknown)).SendOnly(now, bench);
        Assert.Equal(2, bench.Dispatcher().Problems(At(22, 20)).Count(p => p.Contains("možda nije isporučeno")));
        bench.Source.Close("prodavnica-2", new(2026, 12, 21));
        bench.Dispatcher().Tick(At(22, 20));
        Assert.Empty(bench.Dispatcher().Problems(At(22, 20)));
    }

    [Fact]
    public void A_day_that_stays_provisional_is_listed_and_finished_however_late()
    {
        using var bench = new Bench();
        bench.Save(At(21, 9), bench.Rows[0] with { Days = [DayOfWeek.Monday] });
        bench.Source.LeaveOpen("prodavnica-2", new(2026, 12, 21));
        bench.Dispatcher().Tick(At(21, 21, 30));
        Assert.Contains("samo privremeni", Assert.Single(bench.Dispatcher().Problems(At(27, 9))));
        bench.Source.Close("prodavnica-2", new(2026, 12, 21));
        bench.Dispatcher().Tick(At(27, 9));
        Assert.EndsWith("(konačno)", bench.Mailbox.Messages.Last().Subject);
        Assert.Empty(bench.Dispatcher().Problems(At(27, 9)));
    }

    [Fact]
    public void A_late_provisional_report_says_that_it_is_late()
    {
        using var bench = new Bench();
        bench.Source.LeaveOpen("prodavnica-2", new(2026, 12, 21));
        bench.Dispatcher().Tick(At(22, 9));
        Assert.All(bench.Mailbox.Messages, m => Assert.Contains("Izveštaj kasni", m.TextBody));
        Assert.All(bench.Mailbox.Messages, m => Assert.Contains("PRIVREMENO", m.TextBody));
    }

    [Fact]
    public void A_morning_report_goes_out_also_with_the_shortest_catch_up()
    {
        using var bench = new Bench();
        bench.Mail = bench.Mail with { CatchUpDays = 1 };
        bench.Change(At(21, 9), r => r with { PreviousDay = true, Time = new(7, 0) });
        bench.Dispatcher().Tick(At(22, 7));
        Assert.Equal(2, bench.Mailbox.Messages.Count);
    }

    [Fact]
    public void A_server_that_never_answers_is_left_before_the_lease_ends()
    {
        using var silent = new System.Net.Sockets.TcpListener(System.Net.IPAddress.Loopback, 0);
        silent.Start();
        var message = new MimeMessage { Body = new TextPart("plain") { Text = "x" } };
        message.From.Add(MailboxAddress.Parse("a@numatrix.test"));
        message.To.Add(MailboxAddress.Parse("b@numatrix.test"));
        var watch = System.Diagnostics.Stopwatch.StartNew();
        var (result, _) = new LocalSmtp("127.0.0.1", ((System.Net.IPEndPoint)silent.LocalEndpoint).Port, TimeSpan.FromMilliseconds(500)).Send(message);
        Assert.Equal(Outcome.Temporary, result);
        Assert.InRange(watch.ElapsedMilliseconds, 300, 5_000);
    }

    [Fact]
    public void The_delivery_log_cannot_be_changed()
    {
        using var bench = new Bench();
        bench.Dispatcher().Tick(At(21, 20, 30));
        using var db = new Microsoft.Data.Sqlite.SqliteConnection($"Data Source={bench.Database};Pooling=False");
        db.Open();
        foreach (var sql in new[] { "UPDATE attempt SET result = 'x'", "DELETE FROM attempt", "REPLACE INTO attempt VALUES (1, 1, 1, 1, 'x', '')" })
        {
            var command = db.CreateCommand();
            command.CommandText = sql;
            Assert.Contains("append only", Assert.Throws<Microsoft.Data.Sqlite.SqliteException>(() => command.ExecuteNonQuery()).Message);
        }
    }
}

file static class Shortcuts
{
    /// <summary>Only the first day is made, so that later days do not mix with its retries.</summary>
    public static void SendOnly(this Dispatcher dispatcher, DateTimeOffset now, Bench bench)
    {
        if (bench.Store.Runs().Count == 0)
            dispatcher.CreateDue(now);
        dispatcher.SendDue(now);
    }
}
