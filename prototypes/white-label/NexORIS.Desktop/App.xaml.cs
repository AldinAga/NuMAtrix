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
        var shell = new Shell(Option("lang", "sr-Latn-RS"), Option("profile", ""), Option("theme", "light") == "dark", page is "splash" or "dialog" ? "executive" : page);
        if (Option("shot", "") is not { Length: > 0 } file)
        {
            var splash = new SplashWindow(shell);
            splash.ShowBriefly(() => (MainWindow = new MainWindow(shell)).Show());
            return;
        }

        // One picture, then exit. "splash" and "dialog" are windows, everything else is a page.
        Motion.Off = true;
        Window window = page switch
        {
            "splash" => new SplashWindow(shell),
            "dialog" => new MessageDialog(shell.RestoreQuestion) { WindowStartupLocation = WindowStartupLocation.CenterScreen },
            _ => new MainWindow(shell),
        };
        MainWindow = window;
        if (window is SplashWindow picture)
            picture.Report(60);
        window.ContentRendered += (_, _) =>
        {
            Save(window, file);
            Shutdown();
        };
        window.Show();
    }

    private static void Save(Window window, string file)
    {
        var content = (FrameworkElement)window.Content;
        var picture = new RenderTargetBitmap((int)window.ActualWidth * 2, (int)window.ActualHeight * 2, 192, 192, PixelFormats.Pbgra32);
        picture.Render(content);
        var encoder = new PngBitmapEncoder { Frames = { BitmapFrame.Create(picture) } };
        using var stream = File.Create(file);
        encoder.Save(stream);
    }
}
