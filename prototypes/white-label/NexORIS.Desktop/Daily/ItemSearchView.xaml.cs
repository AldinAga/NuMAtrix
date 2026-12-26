using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;

namespace NexORIS.Desktop.Daily;

/// <summary>The cursor never leaves the field: arrows move the mark, Enter takes the item, Esc closes the list.</summary>
public partial class ItemSearchView : UserControl
{
    public ItemSearchView() => InitializeComponent();

    private ItemSearch Model => (ItemSearch)DataContext;

    public void Start()
    {
        Field.Focus();
        Field.SelectAll();
    }

    internal void Steer(object sender, KeyEventArgs e)
    {
        if (Model.Query.Length == 0 || e.Key is not (Key.Down or Key.Up or Key.Enter or Key.Escape))
            return;
        e.Handled = true;
        if (e.Key == Key.Enter)
            Model.Pick();
        else if (e.Key == Key.Escape)
            Model.Query = "";
        else
            Model.Mark(e.Key == Key.Down ? 1 : -1);
    }

    private void Choose(object sender, MouseButtonEventArgs e)
    {
        Model.Pick(((FoundItem)((FrameworkElement)sender).DataContext).Item);
        Start();
    }
}
