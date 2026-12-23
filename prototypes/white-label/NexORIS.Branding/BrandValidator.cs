using System.Globalization;
using System.Text.Json.Nodes;
using System.Text.RegularExpressions;
using System.Xml;
using System.Xml.Linq;
using NexORIS.Core;

namespace NexORIS.Branding;

public enum Severity { Error, Warning }

public sealed record BrandFinding(Severity Severity, string Path, string Message);

/// <summary>
/// Rules that JSON Schema cannot express. Errors block publication; warnings need a person to look.
/// </summary>
public static partial class BrandValidator
{
    public const double TextContrast = 4.5;    // WCAG 2.x AA, normal text
    public const double ControlContrast = 3.0; // WCAG 2.x AA, parts of controls

    private static readonly string[] Placeholders =
        ["{product}", "{edition}", "{company}", "{attribution}", "{tagline}", "{module}", "{page}", "{pages}"];
    private static readonly string[] ExactNames = ["NexORIS", "Numatrix", "NUMANOVIĆ"];

    /// <summary>Returns the composed profile when it can be read, and every finding.</summary>
    public static (BrandProfile? Profile, IReadOnlyList<BrandFinding> Findings) Check(JsonObject defaults, JsonObject? changes, string assetRoot)
    {
        BrandProfile profile;
        try
        {
            profile = BrandProfile.Compose(defaults, changes);
        }
        catch (System.Text.Json.JsonException e)
        {
            return (null, [new(Severity.Error, e.Path ?? "$", "Missing, unknown or wrong value: " + e.Message.Split(" Path:")[0])]);
        }
        return (profile, [.. CheckTheme("themes.light", profile.Themes.Light), .. CheckTheme("themes.dark", profile.Themes.Dark),
            .. CheckPalette(profile.Palette), .. CheckTexts(JsonMergePatch.Apply(defaults, changes), "$"), .. CheckAssets(profile, assetRoot), .. CheckFont(profile.Typography), .. CheckSizes(profile)]);
    }

    private static IEnumerable<BrandFinding> CheckPalette(BrandPalette p) =>
        new[] { ("primary", p.Primary), ("secondary", p.Secondary), ("accent", p.Accent) }
            .Where(c => !Color().IsMatch(c.Item2)).Select(c => new BrandFinding(Severity.Error, "palette." + c.Item1, "Color must be #RRGGBB"));

    private static IEnumerable<BrandFinding> CheckTheme(string path, BrandTheme t)
    {
        (string Name, string Value)[] colors =
        [
            ("background", t.Background), ("surface", t.Surface), ("surfaceAlt", t.SurfaceAlt), ("text", t.Text), ("textMuted", t.TextMuted),
            ("border", t.Border), ("action", t.Action), ("onAction", t.OnAction), ("navigation", t.Navigation),
            ("onNavigation", t.OnNavigation), ("navigationAccent", t.NavigationAccent), ("focus", t.Focus), ("success", t.Success), ("warning", t.Warning),
            ("danger", t.Danger), ("series1", t.Series1), ("series2", t.Series2),
        ];
        var invalid = colors.Where(c => !Color().IsMatch(c.Value)).ToList();
        foreach (var c in invalid)
            yield return new(Severity.Error, $"{path}.{c.Name}", "Color must be #RRGGBB");
        if (invalid.Count > 0)
            yield break;

        (string Name, string Front, string Back, double Minimum)[] pairs =
        [
            ("text on background", t.Text, t.Background, TextContrast), ("text on surface", t.Text, t.Surface, TextContrast),
            ("text on surfaceAlt", t.Text, t.SurfaceAlt, TextContrast), ("textMuted on background", t.TextMuted, t.Background, TextContrast),
            ("textMuted on surface", t.TextMuted, t.Surface, TextContrast), ("onAction on action", t.OnAction, t.Action, TextContrast),
            ("onNavigation on navigation", t.OnNavigation, t.Navigation, TextContrast),
            ("navigationAccent on navigation", t.NavigationAccent, t.Navigation, ControlContrast),
            ("action on surface", t.Action, t.Surface, ControlContrast), ("focus on surface", t.Focus, t.Surface, ControlContrast),
            ("success on surface", t.Success, t.Surface, ControlContrast), ("success on surfaceAlt", t.Success, t.SurfaceAlt, ControlContrast),
            ("warning on surface", t.Warning, t.Surface, ControlContrast), ("warning on surfaceAlt", t.Warning, t.SurfaceAlt, ControlContrast),
            ("danger on surface", t.Danger, t.Surface, ControlContrast), ("danger on surfaceAlt", t.Danger, t.SurfaceAlt, ControlContrast),
            ("series1 on surface", t.Series1, t.Surface, ControlContrast), ("series2 on surface", t.Series2, t.Surface, ControlContrast),
        ];
        foreach (var p in pairs)
        {
            var ratio = Contrast(p.Front, p.Back);
            if (ratio < p.Minimum)
                yield return new(Severity.Error, path, string.Create(CultureInfo.InvariantCulture, $"Contrast of {p.Name} is {ratio:0.00}, minimum {p.Minimum:0.0}"));
        }
    }

    private static IEnumerable<BrandFinding> CheckTexts(JsonNode? node, string path)
    {
        switch (node)
        {
            case JsonObject o:
                foreach (var (name, value) in o)
                    if (path != "$" || name is not ("assets" or "profileId" or "website"))
                        foreach (var f in CheckTexts(value, $"{path}.{name}"))
                            yield return f;
                break;
            case JsonArray a:
                for (var i = 0; i < a.Count; i++)
                    foreach (var f in CheckTexts(a[i], $"{path}[{i}]"))
                        yield return f;
                break;
            case JsonValue v when v.TryGetValue<string>(out var text) && !text.Contains('@'):
                foreach (Match m in Placeholder().Matches(text))
                    if (!Placeholders.Contains(m.Value))
                        yield return new(Severity.Error, path, $"Unknown placeholder {m.Value}");
                foreach (var name in ExactNames)
                    if (Regex.Matches(text, Regex.Escape(name), RegexOptions.IgnoreCase | RegexOptions.CultureInvariant).Any(m => m.Value != name))
                        yield return new(Severity.Error, path, $"Write the name exactly as {name}");
                break;
        }
    }

    /// <summary>The same limits as in the JSON Schema: a value outside them breaks the layout.</summary>
    private static IEnumerable<BrandFinding> CheckSizes(BrandProfile p)
    {
        (string Path, int Value, int Minimum, int Maximum)[] sizes =
        [
            ("corners.window", p.Corners.Window, 0, 32), ("corners.card", p.Corners.Card, 0, 32), ("corners.control", p.Corners.Control, 0, 24),
            ("corners.small", p.Corners.Small, 0, 9), ("corners.navigation", p.Corners.Navigation, 0, 24), ("corners.indicator", p.Corners.Indicator, 0, 100),
            ("spacing.page", p.Spacing.Page, 12, 48), ("spacing.card", p.Spacing.Card, 8, 40), ("spacing.gap", p.Spacing.Gap, 4, 32),
            ("spacing.controlX", p.Spacing.ControlX, 8, 32), ("spacing.controlY", p.Spacing.ControlY, 4, 20),
            ("motion.fast", p.Motion.Fast, 0, 300), ("motion.normal", p.Motion.Normal, 0, 600),
        ];
        foreach (var s in sizes.Where(s => s.Value < s.Minimum || s.Value > s.Maximum))
            yield return new(Severity.Error, s.Path, $"Must be between {s.Minimum} and {s.Maximum}");
        var w = p.Typography.Weights;
        foreach (var weight in new[] { w.Light, w.Book, w.Medium, w.Bold }.Where(v => v is < 100 or > 900 || v % 100 != 0))
            yield return new(Severity.Error, "typography.weights", $"{weight} is not a font weight from 100 to 900");
    }

    private static IEnumerable<BrandFinding> CheckFont(BrandTypography t)
    {
        if (t.Fallbacks.Count == 0)
            yield return new(Severity.Error, "typography.fallbacks", "At least one fallback font is required");
        if (!t.LicenseConfirmed)
            yield return new(Severity.Warning, "typography.family", $"The licence for {t.Family} is not confirmed; {t.Fallbacks.FirstOrDefault()} is used");
    }

    private static IEnumerable<BrandFinding> CheckAssets(BrandProfile profile, string assetRoot)
    {
        var root = Path.GetFullPath(assetRoot) + Path.DirectorySeparatorChar;
        foreach (var asset in profile.Assets.All())
        {
            var file = Path.GetFullPath(Path.Combine(root, asset));
            if (!AssetName().IsMatch(asset) || !file.StartsWith(root, StringComparison.Ordinal))
                yield return new(Severity.Error, "assets", $"Not allowed as an asset name: {asset}");
            else if (!File.Exists(file))
                yield return new(Severity.Error, "assets", $"File not found: {asset}");
            else if (asset.EndsWith(".svg", StringComparison.Ordinal) && UnsafeSvg(file) is { } reason)
                yield return new(Severity.Error, "assets", $"{asset}: {reason}");
        }
    }

    /// <summary>Only plain vector shapes: no scripts, no embedded or linked content, no entity expansion.</summary>
    private static string? UnsafeSvg(string file)
    {
        try
        {
            using var reader = XmlReader.Create(file, new XmlReaderSettings { DtdProcessing = DtdProcessing.Prohibit, XmlResolver = null, MaxCharactersInDocument = 1_000_000 });
            var root = XDocument.Load(reader).Root!;
            var element = root.DescendantsAndSelf().FirstOrDefault(e => e.Name.LocalName is not ("svg" or "g" or "path" or "rect" or "title" or "desc"));
            if (element is not null)
                return $"element <{element.Name.LocalName}> is not allowed";
            var attribute = root.DescendantsAndSelf().Attributes().FirstOrDefault(a =>
                a.Name.LocalName is "href" or "style" || a.Name.LocalName.StartsWith("on", StringComparison.OrdinalIgnoreCase) || a.Value.Contains("url(", StringComparison.OrdinalIgnoreCase));
            return attribute is null ? null : $"attribute {attribute.Name.LocalName} is not allowed";
        }
        catch (XmlException e)
        {
            return "not a valid SVG: " + e.Message;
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

    [GeneratedRegex(@"\A#[0-9A-Fa-f]{6}\z")]
    private static partial Regex Color();

    [GeneratedRegex(@"\{[^}]*\}")]
    private static partial Regex Placeholder();

    [GeneratedRegex(@"\A[A-Za-z0-9][A-Za-z0-9_-]*(/[A-Za-z0-9][A-Za-z0-9_.-]*)+\.(svg|png|ico)\z")]
    private static partial Regex AssetName();
}
