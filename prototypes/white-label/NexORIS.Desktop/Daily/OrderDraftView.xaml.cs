using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;

namespace NexORIS.Desktop.Daily;

public partial class OrderDraftView : UserControl
{
    public OrderDraftView()
    {
        InitializeComponent();
        IsVisibleChanged += (_, e) =>
        {
            if ((bool)e.NewValue)
                Dispatcher.BeginInvoke(Customer.Focus);
        };
    }

    private OrdersModel Orders => ((Shell)DataContext).Daily.Orders;

    internal bool Handle(Key key)
    {
        switch (key)
        {
            case Key.F2: Search.Start(); return true;
            case Key.F9: Save(this, new()); return true;
            default: return false;
        }
    }

    /// <summary>A refused order puts the cursor where the mistake is.</summary>
    private void Save(object sender, RoutedEventArgs e)
    {
        if (Orders.Draft is not { } draft)
            return;
        draft.Save();
        _ = draft.ProblemCode switch
        {
            "customer" => Customer.Focus(),
            "days" => Days.Focus(),
            "payment" => Advance.Focus(),
            "agreement" => Agreement.Focus(),
            _ => false,
        };
    }

    private void GiveUp(object sender, RoutedEventArgs e) => Orders.GiveUp();
    private void Remove(object sender, RoutedEventArgs e) => Orders.Draft!.Remove((DraftLine)((FrameworkElement)sender).DataContext);
}
