using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;

namespace NexORIS.Desktop.Daily;

public partial class TravelFormView : UserControl
{
    public TravelFormView()
    {
        InitializeComponent();
        Loaded += (_, _) => Model.PropertyChanged += (_, _) => Opened();
    }

    private TravelModel Model => ((Shell)DataContext).Daily.Travel;
    private TravelForm? _shown;
    internal event EventHandler? Closed;

    /// <summary>A form that opens takes the cursor into its first field.</summary>
    private void Opened()
    {
        if (Model.Form == _shown)
            return;
        _shown = Model.Form;
        TextBox? first = Model.Form switch { TripForm => Place, VehicleForm => Route, SettleForm => RealLeaveTime, _ => null };
        if (first is not null)
            Dispatcher.BeginInvoke(first.Focus);
        else
            Dispatcher.BeginInvoke(() => Closed?.Invoke(this, EventArgs.Empty));
    }

    internal bool Handle(Key key)
    {
        if (key != Key.F9)
            return false;
        Save(this, new());
        return true;
    }

    /// <summary>A refused form puts the cursor where the mistake is.</summary>
    private void Save(object sender, RoutedEventArgs e)
    {
        if (Model.Form is not { } form)
            return;
        form.Save();
        var settling = form is SettleForm;
        if (form.ProblemCode == "trv.busy")
            Vehicles.Focus();
        TextBox? wrong = form.ProblemCode switch
        {
            "trv.place" => Place,
            "trv.purpose" => Purpose,
            "trv.leave" or "trv.before" => settling ? RealLeaveDate : TripLeaveDate,
            "trv.return" or "trv.times" or "trv.future" or "trv.long" or "trv.overlap" => settling ? RealReturnDate : TripReturnDate,
            "trv.estimate" or "trv.large" when !settling => Estimate,
            "trv.amount" or "trv.advance" => Advance,
            "trv.route" => Route,
            "trv.report" => Report,
            "trv.cost" or "trv.free" or "trv.large" => Row(Model.Settlement!.Wrong(form.ProblemCode)),
            _ => null,
        };
        wrong?.Focus();
    }

    private void GiveUp(object sender, RoutedEventArgs e) => Model.GiveUp();
    private void AddCost(object sender, RoutedEventArgs e)
    {
        Model.Settlement!.Add();
        UpdateLayout();
        Row(Model.Settlement.Costs.Count - 1)?.Focus();
    }

    private TextBox? Row(int index) => Costs.ItemContainerGenerator.ContainerFromIndex(index)?.FindField();

    private void RemoveCost(object sender, RoutedEventArgs e) => Model.Settlement!.Remove((CostLine)((FrameworkElement)sender).DataContext);
}
