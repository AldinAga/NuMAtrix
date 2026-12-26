using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;

namespace NexORIS.Desktop.Daily;

public partial class OrdersView : UserControl
{
    public OrdersView() => InitializeComponent();

    private OrdersModel Model => ((Shell)DataContext).Daily.Orders;

    internal bool Handle(Key key)
    {
        if (Model.Draft is not null)
            return DraftView.Handle(key);
        if (key == Key.F2)
            Query.Focus();
        return key == Key.F2;
    }

    private void New(object sender, RoutedEventArgs e) => Model.Start([]);
    private void Pay(object sender, RoutedEventArgs e) => Model.Pay();
    private void PayAll(object sender, RoutedEventArgs e) => Model.PayAll();
    private void Complete(object sender, RoutedEventArgs e) => Model.Complete();
    private void Dispatch(object sender, RoutedEventArgs e) => Model.Dispatch();
    private void Deliver(object sender, RoutedEventArgs e) => Model.Deliver();
}
