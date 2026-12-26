using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;

namespace NexORIS.Desktop.Daily;

public partial class TravelView : UserControl
{
    public TravelView() => InitializeComponent();

    private TravelModel Model => ((Shell)DataContext).Daily.Travel;

    internal bool Handle(Key key)
    {
        if (Model.Form is not null)
            return FormView.Handle(key);
        if (key == Key.F2)
            Query.Focus();
        return key == Key.F2;
    }

    private void NewTrip(object sender, RoutedEventArgs e) => Model.StartTrip();
    private void NewVehicle(object sender, RoutedEventArgs e) => Model.StartVehicle();
    private void Settle(object sender, RoutedEventArgs e) => Model.StartSettlement();
    private void Print(object sender, RoutedEventArgs e) => Model.Print();

    private void Approve(object sender, RoutedEventArgs e) => Step(Model.Approve);
    private void Refuse(object sender, RoutedEventArgs e) => Step(Model.Refuse);
    private void Cancel(object sender, RoutedEventArgs e) => Step(Model.Cancel);
    private void Accept(object sender, RoutedEventArgs e) => Step(Model.Accept);
    private void SendBack(object sender, RoutedEventArgs e) => Step(Model.SendBack);
    private void Withdraw(object sender, RoutedEventArgs e) => Step(Model.Withdraw);
    private void RemoveLast(object sender, RoutedEventArgs e) => Step(Model.RemoveLast);
    private void Reopen(object sender, RoutedEventArgs e) => Step(Model.Reopen);
    private void ReturnVehicle(object sender, RoutedEventArgs e) => Step(Model.Return);

    private void BackToList(object? sender, EventArgs e) => List.Focus();

    /// <summary>The button of a finished step disappears, so the cursor goes back to the list.</summary>
    private void Step(Action step)
    {
        step();
        if (((UIElement)Keyboard.FocusedElement ?? this) is { IsVisible: false } or TravelView)
            List.Focus();
    }

    /// <summary>A refused drive puts the cursor where the mistake is; after a saved one the next can be typed.</summary>
    private void AddDrive(object sender, RoutedEventArgs e)
    {
        Model.AddDrive();
        (Model.ProblemCode switch
        {
            "trv.moment" or "trv.drive" => DriveLeft,
            "trv.expired" => DriveDate,
            "trv.future" => DriveCameDate,
            "trv.km" => DriveEnd,
            _ => DriveRoute,
        }).Focus();
    }
}
