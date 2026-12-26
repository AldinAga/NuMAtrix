using System.Windows;
using System.Windows.Automation.Peers;
using System.Windows.Controls;
using System.Windows.Controls.Primitives;
using System.Windows.Media;
using NexORIS.Branding;
using NexORIS.Demo;
using NexORIS.Desktop.Theme;

namespace NexORIS.Desktop.Tests;

/// <summary>Rules that every screen must keep in every brand, theme and language.</summary>
public class ScreenTests(Ui ui)
{
    private static readonly string[] Pages = ["executive", "sale", "orders", "stock", "card", "travels", "requests", "users", "recipients", "branding", "modules", "document", "login", "components"];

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
                if (page == "document")
                    shell.SignIn("direktor"); // May see every document.
                shell.Document = document;
                (window.Width, window.Height) = (size.Width, size.Height);
                shell.OpenAs(page);
                Ui.Settle();
                var texts = Ui.Visible<TextBlock>(window).Where(t => t.Text.Length > 0).ToList();
                Assert.Contains(texts, t => t.Text == shell[page == "executive" ? "exec.sub" : "nav." + page]);
                problems.AddRange(Problems(window).Select(p => $"{page} ({document.Id}) at {size.Width:0}: {p}"));
            }
            Assert.True(problems.Count == 0, string.Join("\n", problems.Distinct()));
        });
    });

    /// <summary>The daily pages in the middle of the work: full basket, open search list, warnings, new order, finished sale.</summary>
    [Theory]
    [MemberData(nameof(Looks))]
    public void Daily_work_stays_complete_and_readable_while_it_is_done(string profile, bool dark, string language) => ui.Run(() =>
    {
        var shell = ui.Shell(profile, dark, "sale", language);
        var daily = shell.Daily;
        var window = new MainWindow(shell);
        daily.Ask = _ => true;
        Ui.With(window, () =>
        {
            var problems = new List<string>();
            void Look(string state)
            {
                foreach (var width in new[] { 1280, window.MinWidth })
                {
                    (window.Width, window.Height) = (width, width == 1280 ? 820 : window.MinHeight);
                    Ui.Settle();
                    problems.AddRange(Problems(window).Select(p => $"{state} at {width:0}: {p}"));
                    Assert.DoesNotContain(Names(window), n => profile == "numanovic" && n.Contains("nexoris", StringComparison.OrdinalIgnoreCase));
                }
            }
            foreach (var code in new[] { "200201", "300301", "300302", "400401", "900001" })
                daily.Sale.Add(daily.Store.Items.Single(i => i.Code == code));
            (daily.Sale.Lines[0].Quantity, daily.Sale.Lines[1].Quantity, daily.Sale.Lines[2].Discount) = ("5", "x", "12,5");
            daily.Sale.Pay();
            Look("refused basket");
            daily.Sale.Search.Query = "a";
            Look("search");
            daily.Sale.Search.Query = "qqq";
            Look("search without result");
            (daily.Sale.Search.Query, daily.Sale.Lines[1].Quantity) = ("", "2");
            Look("discount without permission");
            daily.Sale.Gate.Ask();
            shell.CloseNotice();
            Look("discount asked for");
            daily.Store.Access.Switch("superadmin", "prodavac-1", "price.purchase.read", true);
            shell.SignIn("direktor");
            shell.Page = "requests";
            Look("request");
            daily.Requests.Answer(daily.Requests.Waiting[0], true);
            shell.CloseNotice();
            Look("answered request");
            shell.SignIn("prodavac-1");
            shell.Page = "sale";
            Look("approved discount");
            daily.Sale.Order();
            var draft = daily.Orders.Draft!;
            draft.Settlement = draft.Settlements[^1];
            draft.Lines[0].Quantity = "0";
            draft.Save();
            Look("refused order");
            (draft.Lines[0].Quantity, draft.Customer, draft.Lines[1].Note) = ("5", "Kupac", string.Join(' ', Enumerable.Repeat("Napomena", 30)));
            (draft.Agreement, draft.Advance) = ("Ostatak u tri dela, svakog prvog u mesecu", draft.Total);
            draft.Save();
            Assert.Null(daily.Orders.Draft);
            var owing = daily.Store.PlaceOrder("Kupac", "", "", 7, [new(new(daily.Store.Items[0], 1), "", null)], new(daily.Store.Today, PaymentMethod.Cash, daily.Store.Items[0].Price / 2), settlement: Settlement.Other, agreement: draft.Agreement);
            daily.Store.Complete(owing);
            daily.Store.Dispatch(owing);
            daily.Store.Deliver(owing);
            shell.CloseNotice();
            Look("saved order");
            daily.Orders.Filter = daily.Orders.Filters[^1];
            foreach (var row in daily.Orders.Rows)
            {
                daily.Orders.Select(row.Order);
                Look(row.ToString());
            }
            daily.Sale.Add(daily.Store.Items[0]);
            daily.Sale.Fill(daily.Sale.Payments[0]);
            daily.Sale.Pay();
            shell.Page = "sale";
            Look("sold");
            foreach (var item in daily.Store.Items)
            {
                daily.OpenCard(item);
                Look("card of " + item.Name);
            }
            shell.OpenAs("users");
            foreach (var user in daily.Users.Users)
            {
                daily.Users.SelectedUser = user;
                Look("permissions of " + user);
            }
            daily.Users.SelectedUser = daily.Users.Users[0];
            daily.Users.Active.On = false;
            Look("blocked user");
            shell.Page = "recipients";
            daily.Recipients.Add();
            Look("new recipient");
            daily.Recipients.Save();
            daily.Recipients.Selected!.EveryShop.On = false;
            shell.CloseNotice();
            Look("refused recipients");
            Assert.True(problems.Count == 0, string.Join("\n", problems.Distinct()));
        });
    });

    /// <summary>Travel orders in every state, the three forms filled in and refused, and the paper of each order.</summary>
    [Theory]
    [MemberData(nameof(Looks))]
    public void Travel_orders_stay_complete_and_readable_while_they_are_written(string profile, bool dark, string language) => ui.Run(() =>
    {
        var shell = ui.Shell(profile, dark, "travels", language);
        var travel = shell.Daily.Travel;
        var window = new MainWindow(shell);
        Ui.With(window, () =>
        {
            var problems = new List<string>();
            void Look(string state)
            {
                foreach (var width in new[] { 1280, window.MinWidth })
                {
                    (window.Width, window.Height) = (width, width == 1280 ? 820 : window.MinHeight);
                    Ui.Settle();
                    problems.AddRange(Problems(window).Select(p => $"{state} at {width:0}: {p}"));
                    Assert.DoesNotContain(Names(window), n => profile == "numanovic" && n.Contains("nexoris", StringComparison.OrdinalIgnoreCase));
                }
            }
            travel.Filter = travel.Filters[^1];
            foreach (var row in travel.Rows)
            {
                shell.Page = "travels";
                travel.Select(row.Paper);
                Look(row.ToString());
                travel.Print();
                Look("paper of " + row.Number);
            }
            shell.Page = "travels";
            travel.StartTrip();
            var trip = travel.Trip!;
            trip.Save();
            Look("refused trip");
            (trip.Place, trip.Purpose, trip.LeaveDate, trip.ReturnDate, trip.Estimate, trip.Advance) = ("Mesto", string.Join(' ', Enumerable.Repeat("Zadatak", 30)), "28.12.2026.", "30.12.2026.", "123.456,78", "999.999");
            (trip.Transport, trip.Lodging, trip.FreeMeals) = (trip.Transports[2], trip.Lodgings[2], true);
            trip.Save();
            Look("trip with too large an advance");
            travel.StartVehicle();
            travel.Vehicle!.Save();
            Look("refused vehicle");
            travel.Filter = travel.Filters.Single(f => f.Value == NexORIS.Desktop.Daily.TravelFilter.Late);
            travel.StartSettlement();
            var costs = travel.Settlement!;
            costs.Add();
            costs.Add();
            costs.Save();
            Look("refused settlement");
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
                        shell.OpenAs(page);
                        shell.Document = document;
                        Ui.Settle();
                        Assert.DoesNotContain(Names(window), t => t.Contains("nexoris", StringComparison.OrdinalIgnoreCase));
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

    private static IEnumerable<string> Problems(Window window) =>
        Ui.Visible<TextBlock>(window).Where(t => t.Text.Length > 0).SelectMany(t => new[] { Clipped(t), CutOff(t, window), Unreadable(t) })
            .Concat(Ui.Visible<Control>(window).Select(Unnamed)).Concat(Ui.Visible<TextBox>(window).SelectMany(f => new[] { Stretched(f), Narrow(f) })).Concat(Ui.Visible<Border>(window).Where(b => b.Style == window.FindResource("Card")).Select(CutEdge)).OfType<string>();

    /// <summary>Everything that a person or a screen reader gets to read.</summary>
    private static List<string> Names(Window window) => [.. Ui.Visible<TextBlock>(window).Select(t => t.Text).Append(window.Title).Concat(Ui.Visible<TextBox>(window).Select(t => t.Text))
        .Concat(Ui.Visible<FrameworkElement>(window).Select(e => UIElementAutomationPeer.CreatePeerForElement(e)?.GetName() ?? ""))];

    /// <summary>A field for one line that grew with the row around it.</summary>
    private static string? Stretched(TextBox field) =>
        field.TextWrapping == TextWrapping.NoWrap && field.ActualHeight > 48 ? $"Field is {field.ActualHeight:0} high: {field.Text}" : null;

    /// <summary>A date or an amount that does not fit into its field. Longer texts may be scrolled.</summary>
    private static string? Narrow(TextBox field) =>
        field.Text.Length is > 0 and <= 12 && field.TextWrapping == TextWrapping.NoWrap && field.ExtentWidth > field.ViewportWidth + 0.5 ? $"Field is too narrow: {field.Text} ({field.ViewportWidth:0} of {field.ExtentWidth:0})" : null;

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
