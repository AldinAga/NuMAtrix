using System.Globalization;

namespace NexORIS.Reports;

/// <summary>Numbers and dates as they are written in Serbia. The rules are fixed here, because the culture data of Windows and Linux differ.</summary>
public static class Written
{
    private static readonly NumberFormatInfo Numbers = new() { NumberDecimalSeparator = ",", NumberGroupSeparator = ".", NumberGroupSizes = [3], NegativeSign = "-" };

    public static string Money(decimal value) => decimal.Round(value, 2, MidpointRounding.AwayFromZero).ToString("#,##0.00", Numbers);
    public static string Whole(decimal value) => decimal.Round(value, 0, MidpointRounding.AwayFromZero).ToString("#,##0", Numbers);
    /// <summary>At least two decimals, and the third and fourth when they are not zero.</summary>
    public static string Price(decimal value) => value.ToString("#,##0.00##", Numbers);
    /// <summary>Up to four decimals, as many as ACIS keeps, and none when they are zero.</summary>
    public static string Quantity(decimal value) => value.ToString("#,##0.####", Numbers);
    public static string Date(DateOnly value) => value.ToString("dd.MM.yyyy.", CultureInfo.InvariantCulture);
    public static string Moment(DateTimeOffset value, TimeZoneInfo zone) => TimeZoneInfo.ConvertTime(value, zone).ToString("dd.MM.yyyy. HH:mm", CultureInfo.InvariantCulture);
    public static string Share(decimal part, decimal whole) => whole > 0 ? Whole(part / whole * 100) + "%" : "–";
}
