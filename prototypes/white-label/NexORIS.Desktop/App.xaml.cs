using System.IO;
using System.Windows;
using System.Windows.Media;
using System.Windows.Media.Imaging;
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
        var shell = new Shell(Option("lang", "sr-Latn-RS"), Option("profile", ""), Option("theme", "light") == "dark", page switch { "splash" or "dialog" => "executive", "notification" or "menu" => "components", "executive" or "branding" or "modules" or "login" or "components" or "document" => page, _ => "document" })
        {
            CanSwitchBrand = e.Args.Contains("--brands"),
        };
        // The name of a kind of document opens the documents page on it.
        var document = shell.Documents.FirstOrDefault(d => d.Id == page);
        if (document is not null)
            shell.Document = document;
        else if (shell.Page != page && shell.Page == "document")
            throw new ArgumentException($"Unknown page: {page}");
        if (Option("shot", "") is not { Length: > 0 } file)
        {
            var splash = new SplashWindow(shell);
            splash.ShowBriefly(() => (MainWindow = new MainWindow(shell)).Show());
            return;
        }

        // One picture, then exit. "splash", "dialog" and "menu" are windows of their own, the name of a document is the paper alone, "notification" is a state, everything else is a page.
        Motion.Off = true;
        Window window = page switch
        {
            "splash" => new SplashWindow(shell),
            "dialog" => new MessageDialog(shell.RestoreQuestion) { WindowStartupLocation = WindowStartupLocation.CenterScreen },
            _ => new MainWindow(shell),
        };
        MainWindow = window;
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
