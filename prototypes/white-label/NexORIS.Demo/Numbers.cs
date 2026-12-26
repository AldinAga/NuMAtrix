using System.Globalization;
using System.Text.RegularExpressions;

namespace NexORIS.Demo;

/// <summary>Numbers as people in Serbia write them: 1.250,50.</summary>
public static partial class Numbers
{
    private static readonly CultureInfo Serbian = CultureInfo.GetCultureInfo("sr-Latn-RS");

    /// <summary>
    /// Null when the text is not a number. The framework reads "1.5" as 15 in this culture, so the form is checked first:
    /// a dot only before three digits, a comma only before decimals.
    /// </summary>
    public static decimal? Parse(string text, int decimals)
    {
        text = text.Trim();
        return Form().Match(text) is { Success: true } match && match.Groups["d"].Length <= decimals
            && decimal.TryParse(text, NumberStyles.Number, Serbian, out var value) ? value : null;
    }

    public static string Money(decimal value) => value.ToString("N2", Serbian);
    public static string Quantity(decimal value) => value.ToString("#,0.###", Serbian);
    public static string Date(DateOnly value) => value.ToString("dd.MM.yyyy.", CultureInfo.InvariantCulture);

    [GeneratedRegex(@"^([0-9]+|[0-9]{1,3}(\.[0-9]{3})+)(,(?<d>[0-9]+))?$")]
    private static partial Regex Form();
}
