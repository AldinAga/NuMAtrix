using System.Windows;
using System.Windows.Controls;

namespace NexORIS.Desktop.Daily;

public partial class RecipientsView : UserControl
{
    public RecipientsView() => InitializeComponent();

    private RecipientsModel Model => ((Shell)DataContext).Daily.Recipients;

    private void Add(object sender, RoutedEventArgs e)
    {
        Model.Add();
        Dispatcher.BeginInvoke(NameField.Focus);
    }

    private void Remove(object sender, RoutedEventArgs e) => Model.Remove();
    private void Save(object sender, RoutedEventArgs e) => Model.Save();
    private void Undo(object sender, RoutedEventArgs e) => Model.Undo();
}
