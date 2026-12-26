using System.Text.Json;
using System.Text.Json.Serialization;

namespace NexORIS.Reports;

/// <summary>What the person who runs the server sets. Who gets which report and when is in <see cref="NexORIS.Core.ReportRecipients"/>.</summary>
/// <param name="CatchUpDays">After a standstill, reports of this many days back are still sent. Older ones are recorded as skipped.</param>
/// <param name="WaitMinutes">How long to wait for a shop that has not closed its day. After that the report goes out marked as provisional.</param>
public sealed record MailSettings(string TimeZone, string Sender, string SmtpHost, int SmtpPort, int CatchUpDays, int WaitMinutes)
{
    private static readonly JsonSerializerOptions Options = new(JsonSerializerDefaults.Web)
    {
        UnmappedMemberHandling = JsonUnmappedMemberHandling.Disallow,
        RespectNullableAnnotations = true,
        RespectRequiredConstructorParameters = true,
    };

    public TimeZoneInfo Zone => TimeZoneInfo.FindSystemTimeZoneById(TimeZone);

    public static MailSettings Parse(string json)
    {
        var settings = JsonSerializer.Deserialize<MailSettings>(json, Options) ?? throw new InvalidDataException("Empty mail settings");
        var problems = settings.Problems().ToList();
        return problems.Count == 0 ? settings : throw new InvalidDataException(string.Join("; ", problems));
    }

    private IEnumerable<string> Problems()
    {
        if (!TimeZoneInfo.TryFindSystemTimeZoneById(TimeZone, out _))
            yield return $"unknown time zone {TimeZone}";
        if (CatchUpDays < 1)
            yield return "catchUpDays must be at least 1, because waiting for a shop may last past midnight";
        if (WaitMinutes < 0)
            yield return "waitMinutes cannot be negative";
        if (TestOnly.Refuse(Sender) is { } sender)
            yield return sender;
        if (TestOnly.RefuseHost(SmtpHost) is { } host)
            yield return host;
    }
}
