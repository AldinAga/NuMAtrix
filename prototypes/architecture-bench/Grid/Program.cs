using System.ComponentModel;
using System.Diagnostics;
using System.Globalization;
using System.Runtime.InteropServices;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Data;
using System.Windows.Media;
using System.Windows.Threading;

namespace Grid;

/// <summary>
/// ADR-0004: can the standard WPF DataGrid carry document lines of 128 columns and 5,000 rows?
/// Times cover the work of the user-interface thread (data, layout, drawing instructions) up to the moment it is idle
/// again. What the graphics card does afterwards is not included.
/// </summary>
static class Program
{
    const int ColumnCount = 128, RowCount = 5_000;

    [STAThread]
    static void Main()
    {
        Thread.CurrentThread.CurrentCulture = CultureInfo.InvariantCulture;
        Console.WriteLine($"environment: {RuntimeInformation.OSDescription}; .NET {Environment.Version}; {Environment.ProcessorCount} processors; render tier {RenderCapability.Tier >> 16}");
        Console.WriteLine("operation,n,p50_ms,p95_ms,max_ms");
        var app = new Application { ShutdownMode = ShutdownMode.OnExplicitShutdown };

        // The first window also pays for loading WPF itself, as it does for a user in the morning.
        for (int i = 0; i < 6; i++)
        {
            double open = Time(() => Show(out _).Close());
            if (i == 0) Report("open-first-time", [open]); else opens.Add(open);
        }
        Report("open-again", opens);

        var window = Show(out var grid);
        var rows = (List<Line>)grid.ItemsSource;
        Report("page-down", Repeat(100, i => { grid.ScrollIntoView(rows[(i + 1) * 40]); }));
        Report("jump-to-any-row", Repeat(50, i => { grid.ScrollIntoView(rows[i * 7919 % RowCount]); }));
        Report("scroll-across-columns", Repeat(100, i => { grid.ScrollIntoView(rows[0], grid.Columns[i * 37 % ColumnCount]); }));
        Report("enter-a-quantity", Repeat(100, i =>
        {
            grid.CurrentCell = new DataGridCellInfo(rows[i], grid.Columns[2]);
            grid.ScrollIntoView(rows[i], grid.Columns[2]);
            Idle();
            if (!grid.BeginEdit()) throw new InvalidOperationException("the cell did not open for editing");
            Idle();
            var box = (TextBox)grid.Columns[2].GetCellContent(rows[i]);
            box.Text = (i + 3).ToString(CultureInfo.InvariantCulture);
            if (!grid.CommitEdit(DataGridEditingUnit.Row, true)) throw new InvalidOperationException("the value was not accepted");
            if (rows[i][5] != (i + 3) * rows[i][3]) throw new InvalidOperationException("the line was not recalculated");
        }));
        Report("sort-5000-rows", Repeat(20, i =>
        {
            var view = CollectionViewSource.GetDefaultView(rows);
            view.SortDescriptions.Clear();
            view.SortDescriptions.Add(new SortDescription("[3]", i % 2 == 0 ? ListSortDirection.Ascending : ListSortDirection.Descending));
        }));
        Console.WriteLine($"working set: {Process.GetCurrentProcess().WorkingSet64 / 1048576} MB; rows in memory as visuals: {CountRows(grid)} of {RowCount}");
        window.Close();
        app.Shutdown();
    }

    static readonly List<double> opens = [];

    static Window Show(out DataGrid grid)
    {
        var random = new Random(1);
        grid = new DataGrid
        {
            AutoGenerateColumns = false, CanUserAddRows = false, EnableRowVirtualization = true, EnableColumnVirtualization = true, FrozenColumnCount = 2,
            ItemsSource = Enumerable.Range(0, RowCount).Select(i => new Line(i, random)).ToList(),
        };
        VirtualizingPanel.SetVirtualizationMode(grid, VirtualizationMode.Recycling);
        for (int c = 0; c < ColumnCount; c++)
            grid.Columns.Add(new DataGridTextColumn { Header = $"Column {c}", Width = 90, Binding = new Binding($"[{c}]") { StringFormat = c < 2 ? "0" : "N2" } });
        var window = new Window { Width = 1600, Height = 900, Content = grid, Title = "Grid benchmark" };
        window.Show();
        Idle();
        return window;
    }

    static void Idle() => Dispatcher.CurrentDispatcher.Invoke(() => { }, DispatcherPriority.ContextIdle);

    static double Time(Action action)
    {
        long start = Stopwatch.GetTimestamp();
        action();
        Idle();
        return Stopwatch.GetElapsedTime(start).TotalMilliseconds;
    }

    static List<double> Repeat(int count, Action<int> action) => [.. Enumerable.Range(0, count).Select(i => Time(() => action(i)))];

    static void Report(string name, List<double> ms)
    {
        var s = ms.Order().ToArray();
        double P(double p) => s[Math.Clamp((int)Math.Ceiling(p * s.Length) - 1, 0, s.Length - 1)];
        Console.WriteLine(string.Create(CultureInfo.InvariantCulture, $"{name},{s.Length},{P(0.5):0.0},{P(0.95):0.0},{s[^1]:0.0}"));
    }

    static int CountRows(DependencyObject root) => Enumerable.Range(0, VisualTreeHelper.GetChildrenCount(root))
        .Select(i => VisualTreeHelper.GetChild(root, i)).Sum(c => (c is DataGridRow ? 1 : 0) + CountRows(c));
}

/// <summary>A line whose value follows its quantity and price: column 5 = column 2 × column 3.</summary>
sealed class Line : INotifyPropertyChanged
{
    readonly decimal[] values = new decimal[128];
    public event PropertyChangedEventHandler? PropertyChanged;

    public Line(int number, Random random)
    {
        for (int i = 1; i < values.Length; i++) values[i] = random.Next(100, 1_000_000) / 100m;
        values[0] = number;
        values[5] = values[2] * values[3];
    }

    public decimal this[int column]
    {
        get => values[column];
        set
        {
            values[column] = value;
            values[5] = values[2] * values[3];
            PropertyChanged?.Invoke(this, new PropertyChangedEventArgs(Binding.IndexerName));
        }
    }
}
