using System.Windows;
using System.Windows.Controls;

namespace NexORIS.Desktop.Daily;

public partial class RequestsView : UserControl
{
    public RequestsView() => InitializeComponent();

    private void Approve(object sender, RoutedEventArgs e) => Answer(sender, true);
    private void Refuse(object sender, RoutedEventArgs e) => Answer(sender, false);
    private void Answer(object sender, bool approve) => ((Shell)DataContext).Daily.Requests.Answer((RequestRow)((FrameworkElement)sender).DataContext, approve);
}
