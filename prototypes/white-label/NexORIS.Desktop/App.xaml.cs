using System.IO;
using System.Windows;
using System.Windows.Media;
using System.Windows.Media.Imaging;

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

        var shell = new Shell(Option("lang", "sr-Latn-RS"), Option("profile", "numanovic"), Option("theme", "light") == "dark", Option("page", "executive"));
        var window = new MainWindow(shell);
        if (Option("shot", "") is { Length: > 0 } file)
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
        var picture = new RenderTargetBitmap((int)content.ActualWidth * 2, (int)content.ActualHeight * 2, 192, 192, PixelFormats.Pbgra32);
        picture.Render(content);
        var encoder = new PngBitmapEncoder { Frames = { BitmapFrame.Create(picture) } };
        using var stream = File.Create(file);
        encoder.Save(stream);
    }
}
