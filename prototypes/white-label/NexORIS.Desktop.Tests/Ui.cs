using System.Diagnostics;
using System.IO;
using System.Runtime.ExceptionServices;
using System.Windows;
using System.Windows.Media;
using System.Windows.Threading;
using NexORIS.Desktop.Theme;

[assembly: CollectionBehavior(DisableTestParallelization = true)]
[assembly: AssemblyFixture(typeof(NexORIS.Desktop.Tests.Ui))]

namespace NexORIS.Desktop.Tests;

/// <summary>One WPF application on one STA thread for all tests.</summary>
public sealed class Ui : IDisposable
{
    private readonly Dispatcher _dispatcher;
    private readonly BindingErrors _errors = new();
    private readonly string _data = Directory.CreateTempSubdirectory("nexoris-ui-").FullName;

    public Ui()
    {
        var ready = new TaskCompletionSource<Dispatcher>();
        var thread = new Thread(() =>
        {
            Motion.Off = true;
            new App { ShutdownMode = ShutdownMode.OnExplicitShutdown }.InitializeComponent();
            PresentationTraceSources.Refresh();
            PresentationTraceSources.DataBindingSource.Switch.Level = SourceLevels.Error;
            PresentationTraceSources.DataBindingSource.Listeners.Add(_errors);
            ready.SetResult(Dispatcher.CurrentDispatcher);
            Dispatcher.Run();
        });
        thread.SetApartmentState(ApartmentState.STA);
        thread.IsBackground = true;
        thread.Start();
        _dispatcher = ready.Task.GetAwaiter().GetResult();
    }

    public void Run(Action action)
    {
        ExceptionDispatchInfo? failure = null;
        _dispatcher.Invoke(() =>
        {
            _errors.Lines.Clear();
            try
            {
                action();
                Settle();
                Assert.True(_errors.Lines.Count == 0, string.Join("\n", _errors.Lines.Distinct()));
            }
            catch (Exception e)
            {
                failure = ExceptionDispatchInfo.Capture(e);
            }
        });
        failure?.Throw();
    }

    public Shell Shell(string profile, bool dark = false, string page = "executive", string language = "sr-Latn-RS", bool brands = false) =>
        new(language, profile, dark, page, Path.Combine(_data, Guid.NewGuid().ToString("N"))) { CanSwitchBrand = brands };

    public (Shell Shell, string File) ShellWithHistory(string profile, string page)
    {
        var data = Path.Combine(_data, Guid.NewGuid().ToString("N"));
        return (new("sr-Latn-RS", profile, false, page, data), Path.Combine(data, profile + ".jsonl"));
    }

    /// <summary>Two administrators who opened the same company at the same time.</summary>
    public (Shell First, Shell Second) TwoShells(string profile, string page)
    {
        var data = Path.Combine(_data, Guid.NewGuid().ToString("N"));
        return (new("sr-Latn-RS", profile, false, page, data), new("sr-Latn-RS", profile, false, page, data));
    }

    /// <summary>Shows the window, lets layout and bindings finish, checks it and closes it.</summary>
    public static void With(Window window, Action check)
    {
        window.Show();
        Settle();
        try
        {
            check();
        }
        finally
        {
            window.Close();
        }
    }

    public static void Settle() => Dispatcher.CurrentDispatcher.Invoke(() => { }, DispatcherPriority.ApplicationIdle);

    public static IEnumerable<T> Visible<T>(DependencyObject root) where T : FrameworkElement
    {
        for (var i = 0; i < VisualTreeHelper.GetChildrenCount(root); i++)
        {
            var child = VisualTreeHelper.GetChild(root, i);
            if (child is UIElement { IsVisible: false })
                continue;
            if (child is T match)
                yield return match;
            foreach (var inner in Visible<T>(child))
                yield return inner;
        }
    }

    public void Dispose()
    {
        _dispatcher.InvokeShutdown();
        Directory.Delete(_data, recursive: true);
    }

    private sealed class BindingErrors : TraceListener
    {
        public List<string> Lines { get; } = [];
        public override void Write(string? message) { }
        public override void WriteLine(string? message) => Lines.Add(message ?? "");
    }
}
