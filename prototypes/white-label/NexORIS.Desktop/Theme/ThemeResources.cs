using System.IO;
using System.Windows;
using System.Windows.Media;
using NexORIS.Branding;

namespace NexORIS.Desktop.Theme;

/// <summary>Turns the active brand profile into the resources that every style reads. Nothing else sets a token.</summary>
public static class ThemeResources
{
    public static void Apply(ResourceDictionary target, BrandProfile brand, bool dark, bool highContrast, string fonts)
    {
        var theme = dark ? brand.Themes.Dark : brand.Themes.Light;
        foreach (var token in typeof(BrandTheme).GetProperties().Where(p => p.PropertyType == typeof(string)))
            target[token.Name + "Brush"] = Brush(highContrast ? SystemColor(token.Name) : Parse((string)token.GetValue(theme)!));

        // High contrast has one background, so a selected row gets an edge instead of a tint.
        target["SelectionEdgeBrush"] = Brush(highContrast ? SystemColors.HighlightColor : Colors.Transparent);

        var c = brand.Corners;
        foreach (var (name, radius) in new[] { ("Window", c.Window), ("Card", c.Card), ("Control", c.Control), ("Small", c.Small), ("Navigation", c.Navigation), ("Indicator", c.Indicator) })
            target[name + "Corner"] = new CornerRadius(radius);
        target["BarCorner"] = new CornerRadius(Math.Min(c.Small, 4), Math.Min(c.Small, 4), 0, 0);

        var s = brand.Spacing;
        target["PagePadding"] = new Thickness(s.Page, s.Page * 0.8, s.Page, s.Page * 0.8);
        target["CardPadding"] = new Thickness(s.Card);
        target["GapLength"] = new GridLength(s.Gap);
        target["TileMargin"] = new Thickness(s.Gap / 2.0);
        target["TilesMargin"] = new Thickness(-s.Gap / 2.0, 0, -s.Gap / 2.0, s.Gap / 2.0);
        target["ControlPadding"] = new Thickness(s.ControlX, s.ControlY, s.ControlX, s.ControlY);

        var w = brand.Typography.Weights;
        foreach (var (name, weight) in new[] { ("Light", w.Light), ("Book", w.Book), ("Medium", w.Medium), ("Bold", w.Bold) })
            target[name + "Weight"] = FontWeight.FromOpenTypeWeight(weight);
        target["BrandFont"] = Font(brand.Typography.Usable(), fonts);

        Motion.Fast = brand.Motion.Enabled ? brand.Motion.Fast : 0;
        Motion.Normal = brand.Motion.Enabled ? brand.Motion.Normal : 0;
    }

    /// <summary>A family that ships with the program lives in assets/fonts/[name]; any other must be installed in Windows.</summary>
    private static FontFamily Font(IReadOnlyList<string> families, string fonts) =>
        new(new Uri(fonts + Path.DirectorySeparatorChar), string.Join(", ", families.Select(f =>
            f.ToLowerInvariant() is var folder && Directory.Exists(Path.Combine(fonts, folder)) ? $"./{folder}/#{f}" : f)));

    /// <summary>In Windows high contrast mode the user's own colors replace the brand.</summary>
    private static Color SystemColor(string token) => token switch
    {
        "Action" or "NavigationAccent" or "Focus" or "Series1" => SystemColors.HighlightColor,
        "OnAction" => SystemColors.HighlightTextColor,
        "Background" or "Surface" or "SurfaceAlt" or "Navigation" => SystemColors.WindowColor,
        _ => SystemColors.WindowTextColor,
    };

    public static Color Parse(string hex) => (Color)ColorConverter.ConvertFromString(hex);

    private static SolidColorBrush Brush(Color color)
    {
        var brush = new SolidColorBrush(color);
        brush.Freeze();
        return brush;
    }
}
