using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;

namespace NexORIS.Desktop.Daily;

public partial class CardView : UserControl
{
    private const double NarrowBelow = 860;

    public CardView() => InitializeComponent();

    private CardModel Model => ((Shell)DataContext).Daily.Card;

    internal bool Handle(Key key)
    {
        if (key == Key.F2)
            Search.Start();
        return key == Key.F2;
    }

    /// <summary>In a small window some columns move into the text of another one. This happens before the table is measured, so that it shares out the right width.</summary>
    protected override Size MeasureOverride(Size constraint)
    {
        var narrow = constraint.Width < NarrowBelow;
        if (narrow != (Heading.Tag is not null))
        {
            Heading.Tag = narrow ? "Narrow" : null;
            DateColumn.Visibility = PlaceColumn.Visibility = narrow ? Visibility.Collapsed : Visibility.Visible;
            // A table keeps the width that a hidden column leaves behind until the column that fills the rest is set again.
            ChangeColumn.Width = 0;
            ChangeColumn.Width = new(1, DataGridLengthUnitType.Star);
        }
        return base.MeasureOverride(constraint);
    }

    private void Sell(object sender, RoutedEventArgs e) => Model.Sell();
    private void OpenOrder(object sender, RoutedEventArgs e) => Model.Open((ReservationRow)((FrameworkElement)sender).DataContext);
}
