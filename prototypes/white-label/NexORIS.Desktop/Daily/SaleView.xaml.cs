using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;

namespace NexORIS.Desktop.Daily;

public partial class SaleView : UserControl
{
    public SaleView()
    {
        InitializeComponent();
        IsVisibleChanged += (_, e) =>
        {
            if ((bool)e.NewValue)
                Dispatcher.BeginInvoke(Search.Start);
        };
    }

    private SaleModel Model => ((Shell)DataContext).Daily.Sale;

    /// <summary>Keys that work anywhere on the page.</summary>
    internal bool Handle(Key key)
    {
        switch (key)
        {
            case Key.F2: Search.Start(); return true;
            case Key.F8: Model.Order(); return true;
            case Key.F9: Pay(this, new()); return true;
            default: return false;
        }
    }

    private void Pay(object sender, RoutedEventArgs e)
    {
        Model.Pay();
        if (!Model.HasLines)
            Search.Start();
        else if (Model.ProblemCode is "unpaid" or "amount" or "change")
            Payments.ItemContainerGenerator.ContainerFromIndex(0).FindField()?.Focus();
    }

    private void Order(object sender, RoutedEventArgs e) => Model.Order();
    private void Clear(object sender, RoutedEventArgs e) => Model.Clear();
    private void Fill(object sender, RoutedEventArgs e) => Model.Fill((PaymentRow)((FrameworkElement)sender).DataContext);

    private void Remove(object sender, RoutedEventArgs e)
    {
        Model.Remove((SaleLine)((FrameworkElement)sender).DataContext);
        Search.Start();
    }

    private void SelectText(object sender, KeyboardFocusChangedEventArgs e) => ((TextBox)sender).SelectAll();

    /// <summary>Enter goes back to the search, ready for the next item.</summary>
    private void LineKey(object sender, KeyEventArgs e)
    {
        if (e.Key != Key.Enter)
            return;
        e.Handled = true;
        Search.Start();
    }
}
