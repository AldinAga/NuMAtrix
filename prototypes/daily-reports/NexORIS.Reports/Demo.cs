using NexORIS.Branding;
using NexORIS.Core;

namespace NexORIS.Reports;

/// <summary>Plays four days with a clock of its own: an ordinary day, the failures that a real mail server and a real shop cause, and changes in the list of recipients.</summary>
public static class Demo
{
    public static void Play(string folder, BrandProfile brand, Paper paper)
    {
        var database = Path.Combine(folder, "outbox.db");
        var company = Path.Combine(folder, "company.db");
        foreach (var old in new[] { database, database + "-wal", database + "-shm", company })
            File.Delete(old);
        using var mailbox = new TestMailbox();
        var mail = Setup.DemoMail with { SmtpPort = mailbox.Port };
        var users = new Dictionary<string, (string Email, bool Active)>
        {
            ["u-direktor"] = ("direktor@numatrix.test", true),
            ["u-zamenik"] = ("zamenik@numatrix.test", true),
            ["u-racunovodja"] = ("racunovodstvo@numatrix.test", true),
            ["u-sef-2"] = ("prodavnica2@numatrix.test", true),
        };
        (string, bool)? User(string id) => users.TryGetValue(id, out var user) ? user : null;
        var tenant = new TenantId("demo");
        TenantDatabases.Create(company, tenant);
        var recipients = new ReportRecipients(new TenantDatabases(new Dictionary<TenantId, string> { [tenant] = company }), _ => DemoSource.ShopIds, (_, id) => User(id));
        var administrator = new TenantSession(tenant, "u-superadmin", new HashSet<string> { ReportRecipients.Manage });
        var job = new TenantSession(tenant, "job:daily-reports", new HashSet<string> { ReportRecipients.Read });
        var (source, store) = (new DemoSource(), new Store(database));
        var dispatcher = new Dispatcher(mail, () => recipients.History(job), User, source, store, paper, brand, new LocalSmtp(mail.SmtpHost, mail.SmtpPort), Setup.Sample);
        DateTimeOffset At(int day, int hour, int minute = 0) => new(2026, 12, day, hour, minute, 0, TimeSpan.FromHours(1));
        void Until(DateTimeOffset from, DateTimeOffset to)
        {
            for (var now = from; now < to; now = now.AddMinutes(1))
                dispatcher.Tick(now, Console.Error.WriteLine);
        }

        // Monday morning: the administrator fills in the list.
        DayOfWeek[] days = [DayOfWeek.Monday, DayOfWeek.Tuesday, DayOfWeek.Wednesday, DayOfWeek.Thursday, DayOfWeek.Friday, DayOfWeek.Saturday];
        ReportRecipient Row(string id, string name, string? user, string? email, string[] reports, string[] shops, TimeOnly time, bool previousDay = false) => new(id, name, true, user, email, reports, shops, days, time, previousDay);
        ReportRecipient[] rows =
        [
            Row("direktor", "Direktor", "u-direktor", null, [ReportRecipients.Summary, ReportRecipients.Contracts], [], new(20, 30)),
            Row("zamenik", "Zamenik direktora", "u-zamenik", null, [ReportRecipients.Summary], [], new(20, 30)),
            Row("racunovodstvo", "Računovodstvo", "u-racunovodja", null, [ReportRecipients.Takings], [], new(7, 0), previousDay: true),
            Row("sef-2", "Šef prodavnice 2", "u-sef-2", null, [ReportRecipients.Contracts], ["prodavnica-2"], new(20, 15)),
        ];
        var list = recipients.Save(administrator, 0, rows, At(21, 9));
        // Monday evening: nothing goes wrong.
        Until(At(21, 20), At(21, 21));
        // Tuesday: the server is busy for ten minutes, one address does not exist, one connection breaks before the answer.
        var broken = false;
        mailbox.Behavior = _ => Fault.Busy;
        Until(At(22, 7), At(22, 7, 10));
        mailbox.Behavior = address => address.StartsWith("zamenik") ? Fault.UnknownAddress : address.StartsWith("prodavnica2") && !broken && (broken = true) ? Fault.BreakBeforeAnswer : Fault.None;
        Until(At(22, 7, 10), At(22, 7, 30));
        Until(At(22, 20), At(22, 21));
        mailbox.Behavior = _ => Fault.None;
        // Wednesday: shop 4 closes its day only at 22:10.
        source.LeaveOpen("prodavnica-4", new(2026, 12, 23));
        Until(At(23, 7), At(23, 7, 10));
        // At noon the administrator moves the director to 20:00 and adds an adviser by address. The deputy is blocked.
        rows[0] = rows[0] with { Time = new(20, 0) };
        recipients.Save(administrator, list.Version, [.. rows, Row("savetnik", "Spoljni savetnik", null, "savetnik@primer.test", [ReportRecipients.Summary], [], new(20, 45))], At(23, 12));
        users["u-zamenik"] = users["u-zamenik"] with { Active = false };
        Until(At(23, 20), At(23, 22, 10));
        source.Close("prodavnica-4", new(2026, 12, 23));
        Until(At(23, 22, 10), At(23, 22, 20));
        // The program stands still from Wednesday night to Friday morning.
        Until(At(25, 9), At(25, 9, 5));

        File.WriteAllLines(Path.Combine(folder, "dnevnik-slanja.txt"), Log(mail.Zone, recipients.History(job), store, dispatcher, At(25, 9, 5)));
        foreach (var (message, i) in mailbox.Messages.Select((m, i) => (m, i)))
            message.WriteTo(Path.Combine(folder, $"poruka-{i + 1:00}.eml"));
    }

    private static IEnumerable<string> Log(TimeZoneInfo zone, RecipientHistory history, Store store, Dispatcher dispatcher, DateTimeOffset now)
    {
        foreach (var run in store.Runs().OrderBy(r => r.Created))
        {
            var name = history.Version(run.ListVersion).Row(run.Schedule)!.Name;
            if (run.Skipped)
            {
                yield return $"{name}, {Written.Date(run.Day)}: nije poslato, {run.Body}";
                continue;
            }
            yield return $"{run.Subject} [{name}, verzija {run.Version}] rok {Written.Moment(run.Due, zone)}, napravljen {Written.Moment(run.Created, zone)}, PDF: {store.Files(run.Id).Count}";
            foreach (var delivery in store.Deliveries(run.Id))
            {
                yield return $"  {delivery.Recipient}: {delivery.State switch { DeliveryState.Sent => "predato serveru", DeliveryState.Failed => "NIJE ISPORUČENO", DeliveryState.Superseded => "zamenjen novijom verzijom", DeliveryState.Cancelled => "povučeno zbog izmene podešavanja", _ => "čeka" }}";
                foreach (var a in store.Attempts(delivery.Id))
                    yield return $"    {Written.Moment(a.At, zone)}  pokušaj {a.Number}: {a.Result}, {a.Detail}";
            }
        }
        yield return "";
        yield return "Za pregled:";
        foreach (var problem in dispatcher.Problems(now))
            yield return "  " + problem;
    }
}
