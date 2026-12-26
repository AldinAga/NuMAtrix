using NexORIS.Branding;

namespace NexORIS.Reports;

/// <summary>Plays four days with a clock of its own: an ordinary day and the failures that a real mail server and a real shop cause.</summary>
public static class Demo
{
    public static void Play(string folder, BrandProfile brand, Paper paper)
    {
        var database = Path.Combine(folder, "outbox.db");
        foreach (var old in new[] { database, database + "-wal", database + "-shm" })
            File.Delete(old);
        using var mailbox = new TestMailbox();
        var book = Setup.DemoBook with { SmtpPort = mailbox.Port };
        var (source, store) = (new DemoSource(), new Store(database));
        var dispatcher = new Dispatcher(book, source, store, paper, brand, new LocalSmtp(book.SmtpHost, book.SmtpPort), Setup.Sample);
        DateTimeOffset At(int day, int hour, int minute = 0) => new(2026, 12, day, hour, minute, 0, TimeSpan.FromHours(1));
        void Until(DateTimeOffset from, DateTimeOffset to)
        {
            for (var now = from; now < to; now = now.AddMinutes(1))
                dispatcher.Tick(now, Console.Error.WriteLine);
        }

        // Monday: nothing goes wrong.
        Until(At(21, 20), At(21, 21));
        // Tuesday: the server is busy for ten minutes, one address does not exist, one connection breaks before the answer.
        var broken = false;
        mailbox.Behavior = _ => Fault.Busy;
        Until(At(22, 7), At(22, 7, 10));
        mailbox.Behavior = address => address.StartsWith("vlasnik") ? Fault.UnknownAddress : address.StartsWith("prodavnica2") && !broken && (broken = true) ? Fault.BreakBeforeAnswer : Fault.None;
        Until(At(22, 7, 10), At(22, 7, 30));
        Until(At(22, 20), At(22, 21));
        mailbox.Behavior = _ => Fault.None;
        // Wednesday: shop 4 closes its day only at 22:10.
        source.LeaveOpen("prodavnica-4", new(2026, 12, 23));
        Until(At(23, 7), At(23, 7, 10));
        Until(At(23, 20), At(23, 22, 10));
        source.Close("prodavnica-4", new(2026, 12, 23));
        Until(At(23, 22, 10), At(23, 22, 20));
        // The program stands still from Wednesday night to Friday morning.
        Until(At(25, 9), At(25, 9, 5));

        File.WriteAllLines(Path.Combine(folder, "dnevnik-slanja.txt"), Log(book, store, dispatcher, At(25, 9, 5)));
        foreach (var (message, i) in mailbox.Messages.Select((m, i) => (m, i)))
            message.WriteTo(Path.Combine(folder, $"poruka-{i + 1:00}.eml"));
    }

    private static IEnumerable<string> Log(ScheduleBook book, Store store, Dispatcher dispatcher, DateTimeOffset now)
    {
        foreach (var run in store.Runs().OrderBy(r => r.Created))
        {
            yield return $"{run.Subject} [{run.Schedule}, verzija {run.Version}] rok {Written.Moment(run.Due, book.Zone)}, napravljen {Written.Moment(run.Created, book.Zone)}, PDF: {store.Files(run.Id).Count}";
            foreach (var delivery in store.Deliveries(run.Id))
            {
                yield return $"  {delivery.Recipient}: {delivery.State switch { DeliveryState.Sent => "predato serveru", DeliveryState.Failed => "NIJE ISPORUČENO", DeliveryState.Superseded => "zamenjen novijom verzijom", _ => "čeka" }}";
                foreach (var a in store.Attempts(delivery.Id))
                    yield return $"    {Written.Moment(a.At, book.Zone)}  pokušaj {a.Number}: {a.Result}, {a.Detail}";
            }
        }
        yield return "";
        yield return "Za pregled:";
        foreach (var problem in dispatcher.Problems(now))
            yield return "  " + problem;
    }
}
