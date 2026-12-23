using System.Buffers.Binary;
using System.Globalization;
using System.Text.Json;
using System.Text.Json.Nodes;
using System.Text.RegularExpressions;
using NexORIS.Core;

namespace NexORIS.Branding;

public enum Severity { Error, Warning }

/// <param name="Code">Stable name of the rule; the client turns it into words in the user's language.</param>
/// <param name="Values">What the words need: measured value, limit, name.</param>
public sealed record BrandFinding(Severity Severity, string Code, string Path, params string[] Values)
{
    public override string ToString() => $"{Path}: {Code} {string.Join(", ", Values)}".TrimEnd();
}

/// <summary>
/// Checks a company's changes: first the schema, then what a schema cannot express. Errors block publication; warnings need a person to look.
/// </summary>
public sealed partial class BrandValidator(JsonObject defaults, JsonObject schema, string assetRoot)
{
    public const double TextContrast = 4.5;    // WCAG 2.x AA, normal text
    public const double ControlContrast = 3.0; // WCAG 2.x AA, parts of controls
    private const string PlatformName = "NexORIS";

    private static readonly string[] Placeholders =
        ["{product}", "{edition}", "{company}", "{attribution}", "{tagline}", "{module}", "{page}", "{pages}"];

    public BrandProfile Compose(JsonObject? changes) => BrandProfile.Compose(defaults, changes);

    /// <summary>Returns the composed profile when it can be read, and every finding.</summary>
    public (BrandProfile? Profile, IReadOnlyList<BrandFinding> Findings) Check(JsonObject? changes)
    {
        var document = JsonMergePatch.Apply(defaults, changes);
        var problems = SchemaCheck.Check(schema, document);
        if (problems.Count > 0)
            return (null, [.. problems.Select(p => new BrandFinding(Severity.Error, "schema", p.Path, p.Rule))]);
        BrandProfile profile;
        try
        {
            profile = Compose(changes);
        }
        catch (JsonException e)
        {
            return (null, [new(Severity.Error, "missing", e.Path ?? "$", e.Message.Split(" Path:")[0])]);
        }
        return (profile, [.. CheckTheme("themes.light", profile.Themes.Light), .. CheckTheme("themes.dark", profile.Themes.Dark), .. CheckPaper(profile.Palette),
            .. CheckTexts(document, "", [PlatformName, .. profile.Identity.ExactNames ?? []]), .. CheckAssets(profile), .. CheckFont(profile.Typography)]);
    }

    private static IEnumerable<BrandFinding> CheckTheme(string path, BrandTheme t)
    {
        (string Front, string Back, string FrontColor, string BackColor, double Minimum)[] pairs =
        [
            ("text", "background", t.Text, t.Background, TextContrast), ("text", "surface", t.Text, t.Surface, TextContrast),
            ("text", "surfaceAlt", t.Text, t.SurfaceAlt, TextContrast), ("textMuted", "background", t.TextMuted, t.Background, TextContrast),
            ("textMuted", "surface", t.TextMuted, t.Surface, TextContrast), ("onAction", "action", t.OnAction, t.Action, TextContrast),
            ("onNavigation", "navigation", t.OnNavigation, t.Navigation, TextContrast),
            ("navigationAccent", "navigation", t.NavigationAccent, t.Navigation, ControlContrast),
            ("action", "surface", t.Action, t.Surface, ControlContrast),
            ("focus", "surface", t.Focus, t.Surface, ControlContrast), ("focus", "background", t.Focus, t.Background, ControlContrast),
            ("success", "surface", t.Success, t.Surface, ControlContrast), ("success", "surfaceAlt", t.Success, t.SurfaceAlt, ControlContrast),
            ("warning", "surface", t.Warning, t.Surface, ControlContrast), ("warning", "surfaceAlt", t.Warning, t.SurfaceAlt, ControlContrast),
            ("danger", "surface", t.Danger, t.Surface, ControlContrast), ("danger", "surfaceAlt", t.Danger, t.SurfaceAlt, ControlContrast),
            ("series1", "surface", t.Series1, t.Surface, ControlContrast), ("series2", "surface", t.Series2, t.Surface, ControlContrast),
        ];
        return pairs.SelectMany(p => CheckContrast(path, p.Front, p.Back, p.FrontColor, p.BackColor, p.Minimum));
    }

    /// <summary>The company name on a document is printed in the primary color on white paper.</summary>
    private static IEnumerable<BrandFinding> CheckPaper(BrandPalette p) => CheckContrast("palette", "primary", "paper", p.Primary, "#FFFFFF", TextContrast);

    private static IEnumerable<BrandFinding> CheckContrast(string path, string front, string back, string frontColor, string backColor, double minimum)
    {
        var ratio = Contrast(frontColor, backColor);
        if (ratio < minimum)
            yield return new(Severity.Error, "contrast", path, front, back, ratio.ToString("0.00", CultureInfo.InvariantCulture), minimum.ToString("0.0", CultureInfo.InvariantCulture));
    }

    private static IEnumerable<BrandFinding> CheckTexts(JsonNode? node, string path, IReadOnlyList<string> names)
    {
        switch (node)
        {
            case JsonObject o:
                foreach (var (name, value) in o)
                    if (path != "" || name is not ("assets" or "profileId" or "website"))
                        foreach (var f in CheckTexts(value, $"{path}.{name}".TrimStart('.'), names))
                            yield return f;
                break;
            case JsonArray a:
                for (var i = 0; i < a.Count; i++)
                    foreach (var f in CheckTexts(a[i], $"{path}[{i}]", names))
                        yield return f;
                break;
            case JsonValue v when v.TryGetValue<string>(out var raw):
                var text = Address().Replace(raw, "");
                foreach (Match m in Placeholder().Matches(text))
                    if (!Placeholders.Contains(m.Value))
                        yield return new(Severity.Error, "placeholder", path, m.Value);
                foreach (var name in names)
                    if (Regex.Matches(text, Regex.Escape(name), RegexOptions.IgnoreCase | RegexOptions.CultureInvariant).Any(m => m.Value != name))
                        yield return new(Severity.Error, "name", path, name);
                break;
        }
    }

    private static IEnumerable<BrandFinding> CheckFont(BrandTypography t)
    {
        if (t.LicenseConfirmed)
            yield break;
        if (t.Fallbacks.Contains(t.Family, StringComparer.OrdinalIgnoreCase))
            yield return new(Severity.Error, "fontFallback", "typography.fallbacks", t.Family);
        else
            yield return new(Severity.Warning, "fontLicence", "typography.family", t.Family, t.Fallbacks[0]);
    }

    private IEnumerable<BrandFinding> CheckAssets(BrandProfile profile)
    {
        foreach (var asset in profile.Assets.All().Distinct())
        {
            if (SafePath.Inside(assetRoot, asset) is not { } file || !File.Exists(file))
                yield return new(Severity.Error, "assetMissing", "assets", asset);
            else if ((Path.GetExtension(asset) switch { ".svg" => SafeSvg.Problem(file), ".png" => PictureProblem(file), _ => IconProblem(file) }) is { } reason)
                yield return new(Severity.Error, "assetUnsafe", "assets", asset, reason);
        }
    }

    /// <summary>A small file can claim a huge picture, and every client would reserve memory for it.</summary>
    private static string? PictureProblem(string file)
    {
        try
        {
            if (new FileInfo(file).Length > 1_000_000)
                return "larger than 1 MB";
            var png = File.ReadAllBytes(file);
            if (png.Length < 33 || png[0] != 0x89 || !png.AsSpan(1).StartsWith("PNG\r\n\x1a\n\0\0\0\rIHDR"u8))
                return "not a PNG picture";
            var (width, height) = (BinaryPrimitives.ReadUInt32BigEndian(png.AsSpan(16)), BinaryPrimitives.ReadUInt32BigEndian(png.AsSpan(20)));
            if (width is 0 or > 4096 || height is 0 or > 4096)
                return "must be between 1 and 4096 pixels wide and high";
            // Chunk: length, type, data, checksum.
            for (long at = 8; at + 12 <= png.Length; at += 12L + BinaryPrimitives.ReadUInt32BigEndian(png.AsSpan((int)at)))
                if (png.AsSpan((int)at + 4, 4).SequenceEqual("IEND"u8))
                    return null;
            return "not a complete PNG picture";
        }
        catch (IOException)
        {
            return "cannot be read";
        }
    }

    private static string? IconProblem(string file)
    {
        try
        {
            if (new FileInfo(file).Length > 1_000_000)
                return "larger than 1 MB";
            // Header: reserved 0, type 1, count. Then 16 bytes per picture, the last 8 being its size and offset.
            var icon = File.ReadAllBytes(file);
            var count = icon is [0, 0, 1, 0, _, 0, ..] ? icon[4] : 0;
            if (count == 0 || icon.Length < 6 + 16 * count)
                return "not a Windows icon";
            for (var i = 0; i < count; i++)
                if (BitConverter.ToUInt32(icon, 14 + 16 * i) is var size && (size == 0 || BitConverter.ToUInt32(icon, 18 + 16 * i) + (long)size > icon.Length))
                    return "not a complete Windows icon";
            return null;
        }
        catch (IOException)
        {
            return "cannot be read";
        }
    }

    public static double Contrast(string a, string b)
    {
        var (x, y) = (Luminance(a), Luminance(b));
        return (Math.Max(x, y) + 0.05) / (Math.Min(x, y) + 0.05);
    }

    private static double Luminance(string hex)
    {
        double Channel(int start)
        {
            var c = int.Parse(hex.AsSpan(start, 2), NumberStyles.HexNumber, CultureInfo.InvariantCulture) / 255.0;
            return c <= 0.04045 ? c / 12.92 : Math.Pow((c + 0.055) / 1.055, 2.4);
        }
        return 0.2126 * Channel(1) + 0.7152 * Channel(3) + 0.0722 * Channel(5);
    }

    [GeneratedRegex(@"\{[^}]*\}")]
    private static partial Regex Placeholder();

    // E-mail and web addresses are written in lower case and are not names in a sentence.
    [GeneratedRegex(@"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+|https?://\S+")]
    private static partial Regex Address();
}
