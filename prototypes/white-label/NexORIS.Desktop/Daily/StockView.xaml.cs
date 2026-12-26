using System.Windows;
using System.Windows.Controls;
using System.Windows.Data;
using System.Windows.Input;

namespace NexORIS.Desktop.Daily;

public partial class StockView : UserControl
{
    private const int FirstPlace = 2;
    private const double NarrowBelow = 860;

    public StockView()
    {
        InitializeComponent();
        Loaded += AddPlaces;
    }

    private StockModel Model => ((Shell)DataContext).Daily.Stock;

    /// <summary>The locations are data, so their columns cannot stand in the layout.</summary>
    private void AddPlaces(object sender, RoutedEventArgs e)
    {
        Loaded -= AddPlaces;
        foreach (var (index, place) in Model.Locations.Index())
            Table.Columns.Insert(FirstPlace + index, new DataGridTextColumn
            {
                Header = place.Code,
                Binding = new Binding($"Cells[{index}]"),
                Width = 60,
                HeaderStyle = (Style)FindResource("NumberHeader"),
                ElementStyle = (Style)FindResource("NumberCell"),
            });
    }

    /// <summary>In a small window some columns move into the text of another one. This happens before the table is measured, so that it shares out the right width.</summary>
    protected override Size MeasureOverride(Size constraint)
    {
        var narrow = constraint.Width < NarrowBelow;
        if (narrow != (Heading.Tag is not null))
        {
            Heading.Tag = narrow ? "Narrow" : null;
            StatusColumn.Visibility = narrow ? Visibility.Collapsed : Visibility.Visible;
            // A table keeps the width that a hidden column leaves behind until the column that fills the rest is set again.
            ItemColumn.Width = 0;
            ItemColumn.Width = new(1, DataGridLengthUnitType.Star);
        }
        return base.MeasureOverride(constraint);
    }

    internal bool Handle(Key key)
    {
        if (key == Key.F2)
            Query.Focus();
        return key == Key.F2;
    }

    private void OpenCard(object sender, RoutedEventArgs e) => Model.OpenCard();
    private void Sell(object sender, RoutedEventArgs e) => Model.Sell();

    private void OpenRow(object sender, MouseButtonEventArgs e)
    {
        if (e.OriginalSource is DependencyObject source && ItemsControl.ContainerFromElement(Table, source) is DataGridRow)
            Model.OpenCard();
    }

    private void TableKey(object sender, KeyEventArgs e)
    {
        if (e.Key != Key.Enter)
            return;
        e.Handled = true;
        Model.OpenCard();
    }
}
