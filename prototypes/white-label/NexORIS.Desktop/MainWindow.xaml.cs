using System.ComponentModel;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Controls.Primitives;
using System.Windows.Input;
using System.Windows.Media;
using System.Windows.Threading;
using NexORIS.Desktop.Theme;

namespace NexORIS.Desktop;

public partial class MainWindow : Window
{
    private readonly Shell _shell;
    private readonly DispatcherTimer _noticeTimer = new() { Interval = TimeSpan.FromSeconds(6) };

    public MainWindow(Shell shell)
    {
        DataContext = _shell = shell;
        InitializeComponent();
        shell.Daily.Ask = question => new MessageDialog(question) { Owner = this }.ShowDialog() == true;
        Pages.SizeChanged += (_, e) => Arrange(narrow: e.NewSize.Width < 880);
        _noticeTimer.Tick += (_, _) => shell.CloseNotice();
        shell.PropertyChanged += ShellChanged;
        SystemParameters.StaticPropertyChanged += SystemChanged;
        Closed += (_, _) =>
        {
            _noticeTimer.Stop();
            shell.PropertyChanged -= ShellChanged;
            SystemParameters.StaticPropertyChanged -= SystemChanged;
        };
        Update();
    }

    /// <summary>The payment plan stands beside the chart, or below it when the window is too narrow for both.</summary>
    private void Arrange(bool narrow)
    {
        Grid.SetColumnSpan(FlowCard, narrow ? 2 : 1);
        Grid.SetRowSpan(FlowCard, narrow ? 1 : 2);
        Grid.SetRow(PlanCard, narrow ? 1 : 0);
        Grid.SetRowSpan(PlanCard, narrow ? 1 : 2);
        Grid.SetColumn(PlanCard, narrow ? 0 : 1);
        Grid.SetColumnSpan(PlanCard, narrow ? 2 : 1);
    }

    private void ShellChanged(object? sender, PropertyChangedEventArgs e) => Update();

    private void SystemChanged(object? sender, PropertyChangedEventArgs e)
    {
        if (e.PropertyName == nameof(SystemParameters.HighContrast))
            _shell.Reload();
    }

    private void Update()
    {
        foreach (var item in Navigation.Children.OfType<RadioButton>())
            (item.IsChecked, item.Visibility) = ((string)item.Tag == _shell.Page, _shell.Allows((string)item.Tag) ? Visibility.Visible : Visibility.Collapsed);
        Administration.Visibility = _shell.Allows("users") || _shell.Allows("recipients") ? Visibility.Visible : Visibility.Collapsed;
        foreach (FrameworkElement page in Pages.Children)
            page.Visibility = (string)page.Tag == _shell.Page ? Visibility.Visible : Visibility.Collapsed;

        // An error stays until the person closes it.
        _noticeTimer.IsEnabled = _shell.Notice is { Kind: not "Danger" };
        WindowFrame.Apply(this, _shell.Dark, _shell.Brand.Corners.Window > 0, !SystemParameters.HighContrast, Token("Navigation"), Token("OnNavigation"));
    }

    /// <summary>The function keys of the visible page work wherever the cursor is.</summary>
    protected override void OnPreviewKeyDown(KeyEventArgs e)
    {
        base.OnPreviewKeyDown(e);
        e.Handled = e.Handled || Keyboard.Modifiers == ModifierKeys.None && _shell.Page switch
        {
            "sale" => Sale.Handle(e.Key),
            "orders" => Orders.Handle(e.Key),
            "stock" => Stock.Handle(e.Key),
            "card" => Card.Handle(e.Key),
            "travels" => Travel.Handle(e.Key),
            _ => false,
        };
    }

    private Color Token(string name) => ((SolidColorBrush)FindResource(name + "Brush")).Color;

    private void Navigate(object sender, RoutedEventArgs e) => _shell.Page = (string)((RadioButton)sender).Tag;
    private void SignIn(object sender, RoutedEventArgs e) => _shell.Notify("Neutral", _shell["login.note"]);
    private void Preview(object sender, RoutedEventArgs e) => _shell.Preview();
    private void Publish(object sender, RoutedEventArgs e) => _shell.Publish();
    private void Advance(object sender, RoutedEventArgs e) => _shell.Advance();
    private void CloseNotice(object sender, RoutedEventArgs e) => _shell.CloseNotice();
    private void OpenNotice(object sender, RoutedEventArgs e) => _shell.Notify("Success", _shell["cmp.saved"]);
    private void OpenDialog(object sender, RoutedEventArgs e) => Confirmed();
    private void OpenSplash(object sender, RoutedEventArgs e) => new SplashWindow(_shell) { Owner = this }.ShowBriefly(() => { });

    private void Restore(object sender, RoutedEventArgs e)
    {
        if (_shell.SelectedVersion is null)
            _shell.Notify("Warning", _shell["br.choose"]);
        else if (Confirmed())
            _shell.Restore();
    }

    private bool Confirmed() => new MessageDialog(_shell.RestoreQuestion) { Owner = this }.ShowDialog() == true;

    private void CopyReason(object sender, RoutedEventArgs e)
    {
        if (_shell.SelectedRow is { } row)
            Clipboard.SetText(row.Reason);
    }

    internal void ChooseUser(object sender, RoutedEventArgs e)
    {
        var menu = UserButton.ContextMenu!;
        menu.Items.Clear();
        foreach (var user in _shell.Daily.Store.Access.Users)
        {
            var item = new MenuItem { Header = _shell.DeskOf(user), IsEnabled = user.Active };
            item.Click += (_, _) => _shell.SignIn(user.Id);
            menu.Items.Add(item);
        }
        (menu.PlacementTarget, menu.Placement, menu.IsOpen) = (UserButton, PlacementMode.Bottom, true);
    }

    internal void OpenMenu(object sender, RoutedEventArgs e)
    {
        var menu = MenuButton.ContextMenu!;
        (menu.PlacementTarget, menu.Placement, menu.IsOpen) = (MenuButton, PlacementMode.Bottom, true);
    }
}
