using System.Text.Json;
using System.Text.Json.Serialization;

namespace NexORIS.Reports;

/// <param name="Shops">Identifiers of shops; empty means every shop.</param>
/// <param name="Time">Local time of the company. Before noon it usually reports the previous day, see <see cref="PreviousDay"/>.</param>
/// <param name="From">First business day. A new schedule never sends the days before it.</param>
/// <param name="WaitMinutes">How long to wait for a shop that has not closed its day. After that the report goes out marked as provisional.</param>
/// <param name="Recipients">Names of recipient groups.</param>
public sealed record Schedule(string Id, string Subject, IReadOnlyList<ReportKind> Reports, IReadOnlyList<string> Shops, IReadOnlyList<DayOfWeek> Days, TimeOnly Time, DateOnly From, IReadOnlyList<string> Recipients,
    DateOnly? To = null, bool PreviousDay = false, int WaitMinutes = 60)
{
    public bool Covers(DateOnly day) => day >= From && (To is null || day <= To) && Days.Contains(day.DayOfWeek);

    public DateOnly SendingDay(DateOnly day) => PreviousDay ? day.AddDays(1) : day;

    /// <summary>The moment when the report on a business day is due.</summary>
    public DateTimeOffset Due(DateOnly day, TimeZoneInfo zone)
    {
        var local = SendingDay(day).ToDateTime(Time);
        // In spring one hour does not exist; the report is then due an hour later. In autumn one hour comes twice; the first one counts.
        if (zone.IsInvalidTime(local))
            local = local.AddHours(1);
        var offset = zone.IsAmbiguousTime(local) ? zone.GetAmbiguousTimeOffsets(local).Max() : zone.GetUtcOffset(local);
        return new DateTimeOffset(local, offset).ToUniversalTime();
    }
}

/// <param name="CatchUpDays">After a standstill, reports of this many days back are still sent. Older ones are recorded as skipped.</param>
public sealed record ScheduleBook(string TimeZone, string Sender, string SmtpHost, int SmtpPort, int CatchUpDays, IReadOnlyDictionary<string, IReadOnlyList<string>> Groups, IReadOnlyList<Schedule> Schedules)
{
    private static readonly JsonSerializerOptions Options = new(JsonSerializerDefaults.Web)
    {
        UnmappedMemberHandling = JsonUnmappedMemberHandling.Disallow,
        RespectNullableAnnotations = true,
        RespectRequiredConstructorParameters = true,
        Converters = { new JsonStringEnumConverter(JsonNamingPolicy.CamelCase) },
    };

    public TimeZoneInfo Zone => TimeZoneInfo.FindSystemTimeZoneById(TimeZone);

    public static ScheduleBook Parse(string json)
    {
        var book = JsonSerializer.Deserialize<ScheduleBook>(json, Options) ?? throw new InvalidDataException("Empty schedule book");
        var problems = book.Problems().ToList();
        return problems.Count == 0 ? book : throw new InvalidDataException(string.Join("; ", problems));
    }

    public IReadOnlyList<string> Addresses(Schedule schedule) => [.. schedule.Recipients.SelectMany(g => Groups[g]).Distinct(StringComparer.OrdinalIgnoreCase)];

    private IEnumerable<string> Problems()
    {
        if (!TimeZoneInfo.TryFindSystemTimeZoneById(TimeZone, out _))
            yield return $"unknown time zone {TimeZone}";
        if (CatchUpDays < 1)
            yield return "catchUpDays must be at least 1, because waiting for a shop may last past midnight";
        foreach (var address in Groups.Values.SelectMany(g => g).Append(Sender))
            if (TestOnly.Refuse(address) is { } reason)
                yield return reason;
        if (TestOnly.RefuseHost(SmtpHost) is { } host)
            yield return host;
        foreach (var id in Schedules.GroupBy(s => s.Id).Where(g => g.Count() > 1).Select(g => g.Key))
            yield return $"schedule {id} appears twice";
        foreach (var s in Schedules)
        {
            if (s.Reports.Count == 0 || s.Days.Count == 0 || s.Recipients.Count == 0)
                yield return $"schedule {s.Id} needs reports, days and recipients";
            if (s.WaitMinutes < 0)
                yield return $"schedule {s.Id} has a negative waiting time";
            foreach (var group in s.Recipients)
                if (!Groups.TryGetValue(group, out var members))
                    yield return $"schedule {s.Id} names the unknown group {group}";
                else if (members.Count == 0)
                    yield return $"group {group} of schedule {s.Id} is empty";
        }
    }
}
