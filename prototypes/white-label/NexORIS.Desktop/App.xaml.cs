using System.IO;
using System.Windows;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using NexORIS.Desktop.Daily;
using NexORIS.Desktop.Theme;

namespace NexORIS.Desktop;

public partial class App : Application
{
    protected override void OnStartup(StartupEventArgs e)
    {
        base.OnStartup(e);
        string Option(string name, string fallback)
        {
            var i = Array.IndexOf(e.Args, "--" + name);
            return i >= 0 && i + 1 < e.Args.Length ? e.Args[i + 1] : fallback;
        }

        var page = Option("page", "executive");
        var shell = new Shell(Option("lang", "sr-Latn-RS"), Option("profile", ""), Option("theme", "light") == "dark", page switch { "splash" or "dialog" => "executive", "basket" or "sold" or "asked" => "sale", "request" => "requests", "draft" => "orders", "notification" or "menu" => "components", "executive" or "sale" or "orders" or "stock" or "card" or "requests" or "users" or "recipients" or "branding" or "modules" or "login" or "components" or "document" => page, _ => "document" })
        {
            CanSwitchBrand = e.Args.Contains("--brands"),
        };
        // The name of a kind of document opens the documents page on it.
        var document = shell.Documents.FirstOrDefault(d => d.Id == page);
        if (document is not null)
        {
            shell.SignIn("direktor"); // Some documents are not for everybody.
            shell.Document = document;
        }
        else if (shell.Page != page && shell.Page == "document")
            throw new ArgumentException($"Unknown page: {page}");
        if (Option("shot", "") is not { Length: > 0 } file)
        {
            var splash = new SplashWindow(shell);
            splash.ShowBriefly(() => (MainWindow = new MainWindow(shell)).Show());
            return;
        }

        // One picture, then exit. "splash", "dialog" and "menu" are windows of their own, the name of a document is the paper alone, "notification", "basket", "sold", "draft", "asked" and "request" are states, everything else is a page.
        Motion.Off = true;
        Window window = page switch
        {
            "splash" => new SplashWindow(shell),
            "dialog" => new MessageDialog(shell.RestoreQuestion) { WindowStartupLocation = WindowStartupLocation.CenterScreen },
            _ => new MainWindow(shell),
        };
        MainWindow = window;
        if (Option("size", "") is { Length: > 0 } size)
            (window.Width, window.Height) = (int.Parse(size.Split('x')[0]), int.Parse(size.Split('x')[1]));
        if (page is "basket" or "sold" or "draft" or "asked" or "request")
            Fill(shell, page);
        if (window is SplashWindow splashWindow)
            splashWindow.Report(60);
        if (page == "notification")
            shell.Notify("Success", shell["cmp.saved"]);
        window.ContentRendered += (_, _) =>
        {
            FrameworkElement picture = window;
            if (page == "menu")
            {
                ((MainWindow)window).OpenMenu(window, new());
                Dispatcher.Invoke(() => { }, System.Windows.Threading.DispatcherPriority.ApplicationIdle);
                picture = ((MainWindow)window).MenuButton.ContextMenu!;
            }
            if (document is not null)
                picture = ((MainWindow)window).Paper;
            Save(picture, file);
            Shutdown();
        };
        window.Show();
    }

    /// <summary>A basket as the seller would fill it, taken as far as the picture needs.</summary>
    private static void Fill(Shell shell, string page)
    {
        var daily = shell.Daily;
        if (page == "request")
            shell.SignIn("prodavac-1");
        foreach (var code in page == "draft" ? ["100102", "300303", "900001"] : new[] { "300303", "400401", "500501", "900001" })
            daily.Sale.Add(daily.Store.Items.Single(i => i.Code == code));
        if (page == "draft")
        {
            daily.Sale.Order();
            var draft = daily.Orders.Draft!;
            (draft.Customer, draft.Contact, draft.Address, draft.Advance) = ("Kupac K (demo)", "[Telefon]", "[Ulica i broj, mesto]", "30.000");
            draft.Lines[0].Note = "Sivi štof 05, noge bukva, dva mala jastuka";
            return;
        }
        (daily.Sale.Lines[1].Quantity, daily.Sale.Lines[2].Quantity, daily.Sale.Lines[2].Discount) = ("2", "4", "10");
        daily.Sale.Payments[0].Text = "80.000";
        if (page is "asked" or "request")
        {
            daily.Sale.Gate.Ask();
            shell.OpenAs(page == "asked" ? "sale" : "requests");
            shell.CloseNotice();
        }
        if (page == "sold")
        {
            daily.Sale.Lines[2].Discount = "";
            daily.Ask = _ => true;
            daily.Sale.Pay();
        }
    }

    private static void Save(FrameworkElement source, string file)
    {
        var content = source is Window window ? (FrameworkElement)window.Content : source;
        var picture = new RenderTargetBitmap((int)(content.ActualWidth + content.Margin.Left + content.Margin.Right) * 2, (int)(content.ActualHeight + content.Margin.Top + content.Margin.Bottom) * 2, 192, 192, PixelFormats.Pbgra32);
        picture.Render(content);
        var encoder = new PngBitmapEncoder { Frames = { BitmapFrame.Create(picture) } };
        using var stream = File.Create(file);
        encoder.Save(stream);
    }
}
