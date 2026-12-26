using System.Windows;
using System.Windows.Threading;
using NexORIS.Desktop.Theme;

namespace NexORIS.Desktop;

public partial class SplashWindow : Window
{
    public SplashWindow(Shell shell)
    {
        DataContext = shell;
        InitializeComponent();
    }

    public void Report(double percent) => Motion.SetProgress(Bar, percent);

    /// <summary>The prototype loads at once, so the screen stays only long enough to be seen. A real client must not wait like this.</summary>
    public void ShowBriefly(Action finished)
    {
        Show();
        Report(100);
        var timer = new DispatcherTimer { Interval = TimeSpan.FromMilliseconds(1200) };
        timer.Tick += (_, _) =>
        {
            timer.Stop();
            finished();
            Close();
        };
        timer.Start();
    }
}
