using NexORIS.Branding;
using NexORIS.Core;

namespace NexORIS.Reports;

/// <summary>
/// The background work: writes the reports that are due and sends what waits in the outbox.
/// It keeps nothing in memory between two calls, so it may stop at any moment and run in two processes at once.
/// </summary>
/// <param name="history">Reads the list of recipients. It is read again before every message, so that a change in the settings works at once.</param>
/// <param name="user">Address and state of a user.</param>
public sealed class Dispatcher(MailSettings mail, Func<RecipientHistory> history, Func<string, (string Email, bool Active)?> user, IDaySource source, Store store, Paper paper, BrandProfile brand, ITransport transport, string sample = "")
{
    private static readonly TimeSpan Lease = TimeSpan.FromMinutes(5), Late = TimeSpan.FromMinutes(30), AddressWait = TimeSpan.FromDays(1);

    /// <summary>Waiting time after each failed attempt. When the list ends, the delivery has failed and needs a person.</summary>
    public static readonly IReadOnlyList<TimeSpan> Pauses = [.. new[] { 1, 5, 15, 30, 60, 120, 240, 480 }.Select(m => TimeSpan.FromMinutes(m))];

    /// <param name="problem">Receives reports that could not be made. One broken report does not stop the others.</param>
    public void Tick(DateTimeOffset now, Action<string>? problem = null) => Tick(() => now, problem);

    /// <param name="clock">Read again for every delivery: sending may take long, and a lease counted from the start of the tick would already be over.</param>
    public void Tick(Func<DateTimeOffset> clock, Action<string>? problem = null)
    {
        try
        {
            CreateDue(clock(), problem);
        }
        catch (Exception e) when (problem is not null && e is not OutOfMemoryException)
        {
            // Without the list nobody may get anything, so nothing is sent either.
            problem($"The list of recipients or the outbox cannot be read: {e.Message}");
            return;
        }
        SendDue(clock);
    }

    public void CreateDue(DateTimeOffset now, Action<string>? problem = null)
    {
        var (list, today) = (history(), Today(now));
        foreach (var row in list.Current.Rows.Where(r => r.Active))
        {
            var known = store.Runs(row.Id).ToLookup(r => r.Day);
            for (var day = FirstDay(list, row); day <= today; day = day.AddDays(1))
            {
                var last = known[day].MaxBy(r => r.Version);
                if (last is { Provisional: false })
                    continue;
                // A provisional report has already gone out, so its final version is owed whatever has changed since.
                var due = last?.Due ?? list.Owed(row.Id, day, mail.Zone);
                if (due is null || due > now)
                    continue;
                try
                {
                    Create(row, list.Current.Version, day, last, due.Value, now, tooOld: row.SendingDay(day) < today.AddDays(-mail.CatchUpDays));
                }
                catch (Exception e) when (e is not OutOfMemoryException)
                {
                    problem?.Invoke($"{row.Name}, {day:yyyy-MM-dd}: {e.Message}");
                }
            }
        }
    }

    private DateOnly Today(DateTimeOffset now) => DateOnly.FromDateTime(TimeZoneInfo.ConvertTime(now, mail.Zone).DateTime);

    /// <summary>The day before the line was first saved: a morning message reports the day before.</summary>
    private DateOnly FirstDay(RecipientHistory list, ReportRecipient row) => Today(list.FirstSaved(row.Id)!.Value).AddDays(-1);

    /// <summary>The address, when it may be used: the user is active, and the prototype is allowed to write to it.</summary>
    private string? Address(ReportRecipient row) => row.Address(user) is { } address && TestOnly.Refuse(address) is null ? address : null;

    private void Create(ReportRecipient row, int listVersion, DateOnly day, Run? provisional, DateTimeOffset due, DateTimeOffset now, bool tooOld)
    {
        var address = Address(row);
        // The final version waits until the user has an address again.
        if (address is null && provisional is not null)
            return;
        if (tooOld && provisional is null)
        {
            Skip(Standstill);
            return;
        }
        var all = source.Read(day);
        var shops = row.Shops.Count == 0 ? all : [.. row.Shops.Select(id => all.SingleOrDefault(s => s.ShopId == id) ?? throw new InvalidDataException($"unknown shop {id}"))];
        if (shops.Count == 0)
            throw new InvalidDataException("the source has no shops for this day");
        var closed = shops.All(s => s.Closed);
        if (!closed && (provisional is not null || now < due.AddMinutes(mail.WaitMinutes)))
            return;
        if (address is null)
        {
            // A user without an address for a moment does not lose the day.
            if (now - due > AddressWait)
                Skip(NoAddress);
            return;
        }

        var notice = provisional is not null ? "KONAČNO: važi umesto ranijeg privremenog izveštaja."
            : now - due > (closed ? Late : Late + TimeSpan.FromMinutes(mail.WaitMinutes)) ? $"Izveštaj kasni: trebalo je da bude poslat {Written.Moment(due, mail.Zone)}." : "";
        if (!closed)
            notice = ("PRIVREMENO: poslato pre nego što su sve prodavnice zaključile dan. " + notice).Trim();
        var reports = row.Reports.Select(name => Enum.Parse<ReportKind>(name, ignoreCase: true)).SelectMany(kind => Reports.Create(kind, day, shops, notice)).ToList();
        var files = reports.Select(r => new ReportFile(r.FileName + (closed ? "" : "_privremeno") + ".pdf", paper.Pdf(r, now, sample))).ToList();
        var state = closed ? provisional is null ? "" : " (konačno)" : " (PRIVREMENO)";
        var subject = $"{Subject(row, shops)}, {Written.Date(day)}{state}";
        store.Add(new(0, row.Id, day, (provisional?.Version ?? 0) + 1, due, now, !closed, false, subject, Body(reports), listVersion), files, [address], mail.Sender.Split('@')[1]);

        void Skip(string reason) => store.Add(new(0, row.Id, day, 1, due, now, false, true, row.Name, reason, listVersion), [], [], "");
    }

    private static string Subject(ReportRecipient row, IReadOnlyList<ShopDay> shops)
    {
        var reports = row.Reports is [var only] ? only switch
        {
            ReportRecipients.Contracts => "Dnevni pregled ugovora",
            ReportRecipients.Takings => "Dnevni pazar",
            _ => "Zbirni dnevni pregled",
        } : "Dnevni izveštaji";
        return $"{reports}, {(row.Shops.Count == 0 ? "sve prodavnice" : string.Join(", ", shops.Take(3).Select(s => s.Shop)) + (shops.Count > 3 ? $" i još {shops.Count - 3}" : ""))}";
    }

    /// <summary>The main figures and the warnings, to be read on a phone. Names of buyers stay in the PDF.</summary>
    private string Body(IReadOnlyList<Report> reports) => string.Join("\n\n", reports.Select(r =>
        string.Join("\n", [$"{r.Title}, {r.Subtitle}", .. r.Warnings.Select(w => "! " + w), .. r.Facts.Select(f => $"{f.Label}: {f.Value}")])))
        + $"\n\nDetalji su u prilogu. Poruku je automatski poslao {brand.Identity.ProductName}.{(sample == "" ? "" : "\n" + sample)}\n";

    public void SendDue(DateTimeOffset now) => SendDue(() => now);

    public void SendDue(Func<DateTimeOffset> clock)
    {
        // Only what is due now. Retries that fall due meanwhile wait for the next tick, so that a hanging server does not hold up new reports.
        var start = clock();
        while (store.Claim(clock(), Lease, Pauses.Count + 1, start) is { } delivery)
        {
            var (result, detail) = Send(delivery);
            var now = clock();
            var (state, next) = result switch
            {
                Outcome.Accepted => (DeliveryState.Sent, now),
                null => (DeliveryState.Cancelled, now),
                Outcome.Permanent => (DeliveryState.Failed, now),
                _ when delivery.Attempts > Pauses.Count => (DeliveryState.Failed, now),
                _ => (DeliveryState.Pending, now + Pauses[delivery.Attempts - 1]),
            };
            store.Finish(delivery, now, state, next, result?.ToString().ToLowerInvariant() ?? "cancelled", detail);
        }
    }

    /// <summary>
    /// The list may have changed since the report was made. A message waits only as long as the same address may still see all of its reports and shops.
    /// </summary>
    private bool StillWanted(Run run, Delivery delivery)
    {
        var list = history();
        if (list.Current.Row(run.Schedule) is not { Active: true } now || !string.Equals(Address(now), delivery.Recipient, StringComparison.OrdinalIgnoreCase))
            return false;
        var then = list.Version(run.ListVersion).Row(run.Schedule)!;
        return !then.Reports.Except(now.Reports).Any() && (now.Shops.Count == 0 || (then.Shops.Count > 0 && !then.Shops.Except(now.Shops).Any()));
    }

    /// <summary>One delivery that cannot be sent must not stop the ones behind it, whatever the reason. No outcome means that it was not to be sent any more.</summary>
    private (Outcome? Result, string Detail) Send(Delivery delivery)
    {
        var composed = false;
        try
        {
            var run = store.Run(delivery.RunId);
            if (!StillWanted(run, delivery))
                return (null, "the list of recipients or the user has changed");
            var message = Mail.Compose(run, store.Files(run.Id), delivery, mail.Sender, brand.Identity.CompanyName ?? brand.Identity.ProductName);
            composed = true;
            return transport.Send(message);
        }
        catch (Exception e) when (e is not OutOfMemoryException)
        {
            return (composed ? Outcome.Unknown : Outcome.Temporary, $"{e.GetType().Name}: {e.Message}");
        }
    }

    private const string Standstill = "preskočeno posle zastoja", NoAddress = "primalac nije imao adresu";

    /// <summary>
    /// What a person must look at, for the lines that are switched on: users without an address, failed and withdrawn deliveries, skipped days,
    /// days that stay provisional, and reports that are due but do not exist. The last one also finds a report that could never be made.
    /// </summary>
    public IReadOnlyList<string> Problems(DateTimeOffset now)
    {
        var problems = new List<string>();
        var (list, today) = (history(), Today(now));
        if (list.Current.SavedAt > now.AddMinutes(5))
            problems.Add($"Spisak primalaca je sačuvan sa vremenom u budućnosti ({Written.Moment(list.Current.SavedAt, mail.Zone)}), pa do tada ne važe novi redovi ni nova vremena. Ispravite sat servera, pa ponovo sačuvajte spisak.");
        foreach (var row in list.Current.Rows.Where(r => r.Active))
        {
            void Add(DateOnly day, string text) => problems.Add($"{row.Name}, {Written.Date(day)}: {text}");
            var address = Address(row);
            if (address is null)
                problems.Add($"{row.Name}: izveštaji se ne šalju, jer je korisnik blokiran ili adresa ne može da se koristi");
            var runs = store.Runs(row.Id);
            foreach (var run in runs.Where(r => r.Skipped && r.Body == Standstill))
                Add(run.Day, $"nije poslato, {Standstill}");
            if (runs.Where(r => r.Skipped && r.Body == NoAddress).Select(r => r.Day).ToList() is { Count: > 0 } missed)
                problems.Add($"{row.Name}: nije poslato jer {NoAddress}, broj dana: {missed.Count} (prvi {Written.Date(missed.Min())}, poslednji {Written.Date(missed.Max())})");
            var deliveries = runs.SelectMany(r => store.Deliveries(r.Id).Select(d => (Run: r, Delivery: d))).ToList();
            foreach (var (run, failed) in deliveries.Where(d => d.Delivery.State is DeliveryState.Failed or DeliveryState.Cancelled))
            {
                if (deliveries.Any(d => d.Run.Day == run.Day && d.Run.Version > run.Version && d.Delivery.State == DeliveryState.Sent))
                    continue;
                // One attempt with an unknown end is enough: the message may have arrived then.
                var maybe = store.Attempts(failed.Id).Any(a => a.Result == "unknown") ? "možda " : "";
                Add(run.Day, failed.State == DeliveryState.Cancelled
                    ? $"{maybe}nije isporučeno za {failed.Recipient}: podešavanja su promenjena dok je poruka čekala, pa se više ne šalje"
                    : $"{maybe}nije isporučeno za {failed.Recipient}: {failed.Error}");
            }
            foreach (var run in runs.GroupBy(r => r.Day).Select(g => g.MaxBy(r => r.Version)!).Where(r => r.Provisional && now - r.Due > TimeSpan.FromDays(1)))
                Add(run.Day, address is null ? "poslat je samo privremeni izveštaj; konačni čeka da primalac dobije adresu i da dan bude zaključen" : "dan ni posle 24 sata nije zaključen, poslat je samo privremeni izveštaj");
            for (var day = FirstDay(list, row); day <= today; day = day.AddDays(1))
                if (address is not null && runs.All(r => r.Day != day) && list.Owed(row.Id, day, mail.Zone) is { } due && due.AddMinutes(mail.WaitMinutes) < now)
                    Add(day, "izveštaj nije napravljen");
        }
        return problems;
    }
}
