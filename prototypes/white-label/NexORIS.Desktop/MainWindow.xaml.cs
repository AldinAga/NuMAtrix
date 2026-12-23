using System.Windows;
using System.Windows.Controls;

namespace NexORIS.Desktop;

public partial class MainWindow : Window
{
    private readonly Shell _shell;

    public MainWindow(Shell shell)
    {
        DataContext = _shell = shell;
        InitializeComponent();
        shell.PropertyChanged += (_, _) => ShowPage();
        ShowPage();
    }

    private void ShowPage()
    {
        foreach (RadioButton item in Navigation.Children)
            item.IsChecked = (string)item.Tag == _shell.Page;
        foreach (FrameworkElement page in Pages.Children)
            page.Visibility = (string)page.Tag == _shell.Page ? Visibility.Visible : Visibility.Collapsed;
    }

    private void Navigate(object sender, RoutedEventArgs e) => _shell.Page = (string)((RadioButton)sender).Tag;
    private void Preview(object sender, RoutedEventArgs e) => _shell.Preview();
    private void Publish(object sender, RoutedEventArgs e) => _shell.Publish();
    private void Restore(object sender, RoutedEventArgs e) => _shell.Restore();
}
