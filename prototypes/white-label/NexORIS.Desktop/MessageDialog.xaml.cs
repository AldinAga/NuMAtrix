using System.Windows;

namespace NexORIS.Desktop;

public sealed record DialogText(string Heading, string Message, string Accept, string Cancel);

public partial class MessageDialog : Window
{
    public MessageDialog(DialogText text)
    {
        DataContext = text;
        InitializeComponent();
        Loaded += (_, _) => Confirm.Focus();
    }

    private void Accepted(object sender, RoutedEventArgs e) => DialogResult = true;
}
