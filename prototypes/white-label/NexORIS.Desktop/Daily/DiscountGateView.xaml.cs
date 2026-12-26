using System.Windows;
using System.Windows.Controls;

namespace NexORIS.Desktop.Daily;

public partial class DiscountGateView : UserControl
{
    public DiscountGateView() => InitializeComponent();

    private void Ask(object sender, RoutedEventArgs e) => ((DiscountGate)DataContext).Ask();
}
