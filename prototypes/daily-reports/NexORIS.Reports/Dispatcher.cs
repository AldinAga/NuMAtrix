using NexORIS.Branding;

namespace NexORIS.Reports;

/// <summary>
/// The background work: writes the reports that are due and sends what waits in the outbox.
/// It keeps nothing in memory between two calls, so it may stop at any moment and run in two processes at once.
/// </summary>
public sealed class Dispatcher(ScheduleBook book, IDaySource source, Store store, Paper paper, BrandProfile brand, ITransport transport, string sample = "")
{
    private static readonly TimeSpan Lease = TimeSpan.FromMinutes(5), Late = TimeSpan.FromMinutes(30);

    /// <summary>Waiting time after each failed attempt. When the list ends, the delivery has failed and needs a person.</summary>
    public static readonly IReadOnlyList<TimeSpan> Pauses = [.. new[] { 1, 5, 15, 30, 60, 120, 240, 480 }.Select(m => TimeSpan.FromMinutes(m))];

    /// <param name="problem">Receives reports that could not be made. One broken report does not stop the others.</param>
    public void Tick(DateTimeOffset now, Action<string>? problem = null) => Tick(() => now, problem);

    /// <param name="clock">Read again for every delivery: sending may take long, and a lease counted from the start of the tick would already be over.</param>
    public void Tick(Func<DateTimeOffset> clock, Action<string>? problem = null)
    {
        CreateDue(clock(), problem);
        SendDue(clock);
    }

    public void CreateDue(DateTimeOffset now, Action<string>? problem = null)
    {
        var today = DateOnly.FromDateTime(TimeZoneInfo.ConvertTime(now, book.Zone).DateTime);
        foreach (var schedule in book.Schedules)
        {
            var known = store.Runs(schedule.Id).ToLookup(r => r.Day);
            for (var day = schedule.From; day <= today; day = day.AddDays(1))
            {
                if (!schedule.Covers(day) || schedule.Due(day, book.Zone) > now)
                    continue;
                var last = known[day].MaxBy(r => r.Version);
                if (last is { Provisional: false })
                    continue;
                try
                {
                    Create(schedule, day, last, now, tooOld: schedule.SendingDay(day) < today.AddDays(-book.CatchUpDays));
                }
                catch (Exception e) when (e is not OutOfMemoryException)
                {
                    problem?.Invoke($"{schedule.Id}, {day:yyyy-MM-dd}: {e.Message}");
                }
            }
        }
    }

    private void Create(Schedule schedule, DateOnly day, Run? provisional, DateTimeOffset now, bool tooOld)
    {
        var due = schedule.Due(day, book.Zone);
        // A provisional report has already gone out, so its final version is owed however late it comes.
        if (tooOld && provisional is null)
        {
            store.Add(new(0, schedule.Id, day, 1, due, now, false, true, schedule.Subject, ""), [], [], "");
            return;
        }
        var all = source.Read(day);
        var shops = schedule.Shops.Count == 0 ? all : [.. schedule.Shops.Select(id => all.SingleOrDefault(s => s.ShopId == id) ?? throw new InvalidDataException($"unknown shop {id}"))];
        if (shops.Count == 0)
            throw new InvalidDataException("the source has no shops for this day");
        var closed = shops.All(s => s.Closed);
        if (!closed && (provisional is not null || now < due.AddMinutes(schedule.WaitMinutes)))
            return;

        var notice = provisional is not null ? "KONAČNO: važi umesto ranijeg privremenog izveštaja."
            : now - due > (closed ? Late : Late + TimeSpan.FromMinutes(schedule.WaitMinutes)) ? $"Izveštaj kasni: trebalo je da bude poslat {Written.Moment(due, book.Zone)}." : "";
        if (!closed)
            notice = ("PRIVREMENO: poslato pre nego što su sve prodavnice zaključile dan. " + notice).Trim();
        var reports = schedule.Reports.SelectMany(kind => Reports.Create(kind, day, shops, notice)).ToList();
        var files = reports.Select(r => new ReportFile(r.FileName + (closed ? "" : "_privremeno") + ".pdf", paper.Pdf(r, now, sample))).ToList();
        var state = closed ? provisional is null ? "" : " (konačno)" : " (PRIVREMENO)";
        var subject = $"{schedule.Subject}, {Written.Date(day)}{state}";
        store.Add(new(0, schedule.Id, day, (provisional?.Version ?? 0) + 1, due, now, !closed, false, subject, Body(reports)), files, book.Addresses(schedule), book.Sender.Split('@')[1]);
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
                Outcome.Permanent => (DeliveryState.Failed, now),
                _ when delivery.Attempts > Pauses.Count => (DeliveryState.Failed, now),
                _ => (DeliveryState.Pending, now + Pauses[delivery.Attempts - 1]),
            };
            store.Finish(delivery, now, state, next, result.ToString().ToLowerInvariant(), detail);
        }
    }

    /// <summary>One delivery that cannot be sent must not stop the ones behind it, whatever the reason.</summary>
    private (Outcome Result, string Detail) Send(Delivery delivery)
    {
        var composed = false;
        try
        {
            var run = store.Run(delivery.RunId);
            var message = Mail.Compose(run, store.Files(run.Id), delivery, book.Sender, brand.Identity.CompanyName ?? brand.Identity.ProductName);
            composed = true;
            return transport.Send(message);
        }
        catch (Exception e) when (e is not OutOfMemoryException)
        {
            return (composed ? Outcome.Unknown : Outcome.Temporary, $"{e.GetType().Name}: {e.Message}");
        }
    }

    /// <summary>
    /// What a person must look at: failed deliveries, skipped days, days that stay provisional, and reports that are due but do not exist.
    /// The last one also finds a report that could never be made.
    /// </summary>
    public IReadOnlyList<string> Problems(DateTimeOffset now)
    {
        var problems = new List<string>();
        var runs = store.Runs();
        problems.AddRange(runs.Where(r => r.Skipped).Select(r => $"{r.Schedule}, {Written.Date(r.Day)}: nije poslato, preskočeno posle zastoja"));
        var deliveries = store.Deliveries();
        foreach (var failed in deliveries.Where(d => d.State == DeliveryState.Failed))
        {
            var run = runs.Single(r => r.Id == failed.RunId);
            var newer = runs.Where(r => r.Schedule == run.Schedule && r.Day == run.Day && r.Version > run.Version).Select(r => r.Id).ToList();
            if (deliveries.Any(d => newer.Contains(d.RunId) && d.State == DeliveryState.Sent && d.Recipient == failed.Recipient))
                continue;
            var unknown = store.Attempts(failed.Id)[^1].Result == "unknown";
            problems.Add($"{run.Schedule}, {Written.Date(run.Day)}: {(unknown ? "možda " : "")}nije isporučeno za {failed.Recipient}: {failed.Error}");
        }
        var today = DateOnly.FromDateTime(TimeZoneInfo.ConvertTime(now, book.Zone).DateTime);
        problems.AddRange(runs.GroupBy(r => (r.Schedule, r.Day)).Select(g => g.MaxBy(r => r.Version)!).Where(r => r.Provisional && now - r.Due > TimeSpan.FromDays(1))
            .Select(r => $"{r.Schedule}, {Written.Date(r.Day)}: dan ni posle 24 sata nije zaključen, poslat je samo privremeni izveštaj"));
        foreach (var schedule in book.Schedules)
            for (var day = schedule.From; day <= today; day = day.AddDays(1))
                if (schedule.Covers(day) && schedule.Due(day, book.Zone).AddMinutes(schedule.WaitMinutes) < now && !runs.Any(r => r.Schedule == schedule.Id && r.Day == day))
                    problems.Add($"{schedule.Id}, {Written.Date(day)}: izveštaj nije napravljen");
        return problems;
    }
}
