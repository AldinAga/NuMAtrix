using System.Windows;
using System.Windows.Automation.Peers;
using System.Windows.Controls;
using System.Windows.Controls.Primitives;
using System.Windows.Media;
using NexORIS.Branding;
using NexORIS.Desktop.Theme;

namespace NexORIS.Desktop.Tests;

/// <summary>Rules that every screen must keep in every brand, theme and language.</summary>
public class ScreenTests(Ui ui)
{
    private static readonly string[] Pages = ["executive", "branding", "modules", "document", "login", "components"];

    public static TheoryData<string, bool, string> Looks()
    {
        var data = new TheoryData<string, bool, string>();
        foreach (var profile in new[] { "nexoris", "numanovic" })
            foreach (var dark in new[] { false, true })
                foreach (var language in new[] { "sr-Latn-RS", "en" })
                    data.Add(profile, dark, language);
        return data;
    }

    [Theory]
    [MemberData(nameof(Looks))]
    public void Every_page_is_complete_readable_and_named(string profile, bool dark, string language) => ui.Run(() =>
    {
        var shell = ui.Shell(profile, dark, language: language);
        var window = new MainWindow(shell);
        Ui.With(window, () =>
        {
            var problems = new List<string>();
            // The size it opens with, then the smallest that it allows.
            // The paper keeps its size in any window, so the other documents are looked at once.
            var opened = window.RenderSize;
            foreach (var (size, page, document) in new[] { opened, new Size(window.MinWidth, window.MinHeight) }.SelectMany(s => Pages.Select(p => (s, p, shell.Documents[0])))
                .Concat(shell.Documents.Skip(1).Select(d => (opened, "document", d))))
            {
                shell.Document = document;
                (window.Width, window.Height) = (size.Width, size.Height);
                shell.Page = page;
                Ui.Settle();
                var texts = Ui.Visible<TextBlock>(window).Where(t => t.Text.Length > 0).ToList();
                Assert.Contains(texts, t => t.Text == shell[page == "executive" ? "exec.sub" : "nav." + page]);
                problems.AddRange(texts.SelectMany(t => new[] { Clipped(t), CutOff(t, window), Unreadable(t) })
                    .Concat(Ui.Visible<Control>(window).Select(Unnamed)).Concat(Ui.Visible<Border>(window).Where(b => b.Style == window.FindResource("Card")).Select(CutEdge)).OfType<string>().Select(p => $"{page} ({document.Id}) at {size.Width:0}: {p}"));
            }
            Assert.True(problems.Count == 0, string.Join("\n", problems.Distinct()));
        });
    });

    /// <summary>A company edition shows its own names only; the platform stays in the technical documentation.</summary>
    [Theory]
    [InlineData("sr-Latn-RS")]
    [InlineData("en")]
    public void Company_edition_never_shows_the_name_of_the_platform(string language) => ui.Run(() =>
    {
        var shell = ui.Shell("numanovic", language: language);
        foreach (var window in new Window[] { new MainWindow(shell), new SplashWindow(shell), new MessageDialog(shell.RestoreQuestion) })
            Ui.With(window, () =>
            {
                foreach (var page in window is MainWindow ? Pages : ["executive"])
                    foreach (var document in page == "document" ? shell.Documents : [shell.Documents[0]])
                    {
                        (shell.Page, shell.Document) = (page, document);
                        Ui.Settle();
                        var shown = Ui.Visible<TextBlock>(window).Select(t => t.Text).Append(window.Title).Concat(Ui.Visible<TextBox>(window).Select(t => t.Text))
                            .Concat(Ui.Visible<FrameworkElement>(window).Select(e => UIElementAutomationPeer.CreatePeerForElement(e)?.GetName() ?? "")).ToList();
                        Assert.DoesNotContain(shown, t => t.Contains("nexoris", StringComparison.OrdinalIgnoreCase));
                    }
            });
    });

    [Theory]
    [InlineData("splash", false)]
    [InlineData("dialog", false)]
    [InlineData("dialog", true)]
    public void Small_windows_are_readable_and_rounded(string kind, bool dark) => ui.Run(() =>
    {
        foreach (var profile in new[] { "nexoris", "numanovic" })
        {
            var shell = ui.Shell(profile, dark);
            Window window = kind == "splash" ? new SplashWindow(shell) : new MessageDialog(shell.RestoreQuestion);
            Ui.With(window, () =>
            {
                Assert.Empty(Ui.Visible<TextBlock>(window).Where(t => t.Text.Length > 0).SelectMany(t => new[] { Clipped(t), CutOff(t, window), Unreadable(t) }).OfType<string>());
                Assert.Equal(shell.Brand.Corners.Window, ((Border)window.Content).CornerRadius.TopLeft);
            });
        }
    });

    [Fact]
    public void Controls_take_their_corners_from_the_profile() => ui.Run(() =>
    {
        foreach (var profile in new[] { "nexoris", "numanovic" })
        {
            var shell = ui.Shell(profile, page: "components");
            var corners = shell.Brand.Corners;
            var window = new MainWindow(shell);
            Ui.With(window, () =>
            {
                foreach (var button in Ui.Visible<Button>(window))
                    Assert.All(Ui.Visible<Border>(button), b => Assert.Equal(corners.Control, b.CornerRadius.TopLeft));
                foreach (var bar in Ui.Visible<ProgressBar>(window))
                    Assert.All(Ui.Visible<Border>(bar), b => Assert.Equal(Math.Min(corners.Indicator, bar.ActualHeight / 2), b.CornerRadius.TopLeft));
                foreach (var field in Ui.Visible<TextBox>(window))
                {
                    var token = field.Style == window.FindResource("Search") ? corners.Indicator : corners.Control;
                    Assert.Equal(Math.Min(token, field.ActualHeight / 2), Ui.Visible<Border>(field).First().CornerRadius.TopLeft);
                }
                foreach (var item in Ui.Visible<RadioButton>(window))
                    Assert.Equal(corners.Navigation, Ui.Visible<Border>(item).First().CornerRadius.TopLeft);
            });
        }
    });

    private static string? Clipped(TextBlock t)
    {
        if (t.TextWrapping != TextWrapping.NoWrap)
            return null;
        var full = new TextBlock { Text = t.Text, FontFamily = t.FontFamily, FontSize = t.FontSize, FontWeight = t.FontWeight };
        TextOptions.SetTextFormattingMode(full, TextOptions.GetTextFormattingMode(t));
        full.Measure(new Size(double.PositiveInfinity, double.PositiveInfinity));
        return full.DesiredSize.Width > t.ActualWidth + 1 ? $"Clipped: {t.Text} ({t.ActualWidth:0} of {full.DesiredSize.Width:0})" : null;
    }

    /// <summary>Text outside the window, or cut by a parent that is too small. Content of a scroll area can be reached, so it is fine.</summary>
    private static string? CutOff(TextBlock t, Window window)
    {
        for (DependencyObject p = t; p is FrameworkElement parent && p is not ScrollContentPresenter; p = VisualTreeHelper.GetParent(p))
        {
            var area = parent == window ? new Rect(parent.RenderSize) : LayoutInformation.GetLayoutClip(parent)?.Bounds;
            var text = t.TransformToVisual(parent).TransformBounds(new Rect(t.RenderSize));
            if (area is { } visible && !Rect.Inflate(visible, 1, 1).Contains(text))
                return $"Cut off: {t.Text}";
        }
        return null;
    }

    /// <summary>A card that is wider than the area around it loses its edge.</summary>
    private static string? CutEdge(Border card)
    {
        for (var p = VisualTreeHelper.GetParent(card); p is FrameworkElement parent; p = VisualTreeHelper.GetParent(p))
            if (p is ScrollContentPresenter)
            {
                var edges = card.TransformToVisual(parent).TransformBounds(new Rect(card.RenderSize));
                return edges.Left < -0.01 || edges.Right > parent.ActualWidth + 0.01 ? $"Card edge cut off: {edges.Left:0.00} to {edges.Right:0.00} of {parent.ActualWidth:0.00}" : null;
            }
        return null;
    }

    private static string? Unreadable(TextBlock t)
    {
        var background = Colors.White;
        for (DependencyObject? p = t; p is not null; p = VisualTreeHelper.GetParent(p))
        {
            if (p is UIElement { IsEnabled: false })
                return null; // WCAG excludes disabled controls.
            // A Control only passes its background to a Border in its template, so the property alone proves nothing.
            var brush = p switch { Border b => b.Background, Panel g => g.Background, _ => null } as SolidColorBrush;
            if (brush is { Color.A: 255, Opacity: 1 } && (p as UIElement)!.Opacity == 1)
            {
                background = brush.Color;
                break;
            }
            // A button paints its background on a sibling of the text.
            if (p is Grid { Name: "Face" } face && ((Border)face.Children[0]).Background is SolidColorBrush { Color.A: 255 } own)
            {
                background = own.Color;
                break;
            }
        }
        var ratio = BrandValidator.Contrast(Hex(((SolidColorBrush)t.Foreground).Color), Hex(background));
        return ratio < BrandValidator.TextContrast ? $"Contrast {ratio:0.0} of \"{t.Text}\"" : null;
    }

    private static string Hex(Color c) => $"#{c.R:X2}{c.G:X2}{c.B:X2}";

    private static string? Unnamed(Control c)
    {
        if (c is not (ButtonBase or TextBox or PasswordBox or ListBox or DataGrid or ProgressBar) || c is DataGridColumnHeader or RepeatButton || !c.IsEnabled)
            return null;
        if (c.TemplatedParent is not null && c.TemplatedParent is not ContentPresenter)
            return null; // Part of another control, which carries the name.
        return string.IsNullOrWhiteSpace(UIElementAutomationPeer.CreatePeerForElement(c)?.GetName()) ? $"No name for screen readers: {c.GetType().Name} {c.Name}" : null;
    }
}
