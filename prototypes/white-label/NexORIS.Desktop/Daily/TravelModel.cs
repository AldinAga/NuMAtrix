using System.Collections.ObjectModel;
using System.Windows;
using NexORIS.Demo;

namespace NexORIS.Desktop.Daily;

public enum TravelFilter { Open, Decide, Late, Done, All }

public sealed record TravelRow(TravelPaper Paper, string Number, string Person, string Where, string When, string Kind, string Status)
{
    public override string ToString() => $"{Number}, {Person}, {Where}, {When}, {Status}";
}

public sealed record AmountRow(string Name, string Detail, string Amount)
{
    public Visibility DetailVisibility => Detail.Length > 0 ? Visibility.Visible : Visibility.Collapsed;
    public override string ToString() => $"{Name}, {Detail}, {Amount}";
}

/// <summary>A form that takes the place of the list until it is saved or left.</summary>
public abstract class TravelForm(DailyWork daily, TravelModel owner) : Model
{
    protected DailyWork Daily => daily;
    protected TravelDesk Desk => daily.Store.Travel;
    public abstract string Title { get; }
    public Notice? Problem { get; private set; }
    /// <summary>The code of the last refusal, so that the view can put the cursor into the field.</summary>
    public string ProblemCode { get; private set; } = "";
    public Visibility ProblemVisibility => ShowWhen(Problem is not null);
    /// <summary>Something was typed that closing would lose.</summary>
    public bool Touched { get; protected set; }

    /// <returns>The paper and the text of the notification.</returns>
    protected abstract (TravelPaper Paper, string Done) Write();

    public void Save()
    {
        try
        {
            var (paper, done) = Write();
            owner.Close(paper);
            daily.Notify("Success", done);
        }
        catch (RefusedException e)
        {
            (Problem, ProblemCode) = (daily.Refusal(e), e.Code);
            Changed();
        }
    }

    protected void Set<T>(ref T field, T value)
    {
        field = value;
        Edited();
    }

    /// <summary>The list reports null whenever it is filled again; that is not a choice of the person.</summary>
    protected void Pick<T>(ref T? field, T? value) where T : class
    {
        if (value is null || value == field)
            return;
        Set(ref field, value);
    }

    internal virtual void Edited()
    {
        (Problem, ProblemCode, Touched) = (null, "", true);
        Changed();
    }

    protected static DateTime Moment(string date, string time, string refusal) => Numbers.Moment(date, time) ?? throw new RefusedException(refusal);
    protected static decimal Amount(string text, string refusal) => text.Trim().Length == 0 ? 0 : Numbers.Parse(text, 2) ?? throw new RefusedException(refusal);
    protected IReadOnlyList<Choice<T>> Choices<T>() where T : struct, Enum => [.. Enum.GetValues<T>().Select(v => new Choice<T>(v, daily[$"trv.{typeof(T).Name}.{v}"]))];
}

/// <summary>A new order for a business trip.</summary>
public sealed class TripForm : TravelForm
{
    public TripForm(DailyWork daily, TravelModel owner) : base(daily, owner)
    {
        People = [.. Desk.Employees.Select(e => new Choice<Employee>(e, e.Name))];
        (Transports, Lodgings) = (Choices<Transport>(), Choices<Lodging>());
        (Person, Transport, Lodging) = (People[0], Transports[0], Lodgings[0]);
        Touched = false;
    }

    public override string Title => Daily["trv.new"];
    public IReadOnlyList<Choice<Employee>> People { get; }
    public Choice<Employee>? Person { get; set => Pick(ref field, value); }
    public string Place { get; set => Set(ref field, value); } = "";
    public string Purpose { get; set => Set(ref field, value); } = "";
    public string LeaveDate { get; set => Set(ref field, value); } = "";
    public string LeaveTime { get; set => Set(ref field, value); } = "07:00";
    public string ReturnDate { get; set => Set(ref field, value); } = "";
    public string ReturnTime { get; set => Set(ref field, value); } = "18:00";
    public IReadOnlyList<Choice<Transport>> Transports { get; }
    public Choice<Transport>? Transport { get; set => Pick(ref field, value); }
    public Visibility OwnCarVisibility => ShowWhen(Transport?.Value == NexORIS.Demo.Transport.OwnCar);
    public IReadOnlyList<Choice<Lodging>> Lodgings { get; }
    public Choice<Lodging>? Lodging { get; set => Pick(ref field, value); }
    public bool FreeMeals { get; set => Set(ref field, value); }
    public Visibility FreeMealsVisibility => ShowWhen(FreeMeals);
    public string Estimate { get; set => Set(ref field, value); } = "";
    public string Advance { get; set => Set(ref field, value); } = "";

    private TimeSpan? Time => Numbers.Moment(LeaveDate, LeaveTime) is { } leaves && Numbers.Moment(ReturnDate, ReturnTime) is { } returns && returns > leaves ? returns - leaves : null;
    public string PerDiems => Time is { } time ? Daily.Format("trv.count", Desk.PerDiems(time).ToString("0.#", System.Globalization.CultureInfo.GetCultureInfo("sr-Latn-RS")), Numbers.Money(Desk.Rules.PerDiem)) : Daily["trv.count.none"];
    public string PerDiemAmount => Numbers.Money(Time is { } time ? Desk.PerDiemAmount(time) : 0);
    public string Total => Numbers.Money((Time is { } time ? Desk.PerDiemAmount(time) : 0) + (Numbers.Parse(Estimate, 2) is { } estimate && estimate <= Desk.Rules.LargestAmount ? estimate : 0));

    protected override (TravelPaper, string) Write()
    {
        // From top to bottom, so that an empty form does not start with the date.
        foreach (var (text, refusal) in new[] { (Place, "trv.place"), (Purpose, "trv.purpose") })
            if (string.IsNullOrWhiteSpace(text))
                throw new RefusedException(refusal);
        var trip = Desk.Request(new(Person!.Value, Place, Purpose, Moment(LeaveDate, LeaveTime, "trv.leave"), Moment(ReturnDate, ReturnTime, "trv.return"),
            Transport!.Value, Lodging!.Value, FreeMeals, Amount(Estimate, "trv.estimate"), Amount(Advance, "trv.amount")));
        return (trip, Daily.Format("trv.saved", trip.Number));
    }
}

/// <summary>A new order for a vehicle.</summary>
public sealed class VehicleForm : TravelForm
{
    public VehicleForm(DailyWork daily, TravelModel owner) : base(daily, owner)
    {
        People = [.. Desk.Employees.Select(e => new Choice<Employee>(e, e.Name))];
        Vehicles = [.. Desk.Vehicles.Select(v => new Choice<Vehicle>(v, $"{v.Name}, {v.Plate}"))];
        (Person, Vehicle) = (People[^1], Vehicles[0]);
        Touched = false;
    }

    public override string Title => Daily["trv.newvehicle"];
    public IReadOnlyList<Choice<Employee>> People { get; }
    public Choice<Employee>? Person { get; set => Pick(ref field, value); }
    public IReadOnlyList<Choice<Vehicle>> Vehicles { get; }
    public Choice<Vehicle>? Vehicle { get; set => Pick(ref field, value); }
    public string Kilometres => Daily.Format("trv.meter", Numbers.Quantity(Vehicle!.Value.Kilometres));
    public string Route { get; set => Set(ref field, value); } = "";
    public string Basis { get; set => Set(ref field, value); } = "";
    public string ValidTo => Daily.Format("trv.valid", Numbers.Date(Daily.Store.Today.AddDays(Desk.Rules.VehicleOrderDays)));

    protected override (TravelPaper, string) Write()
    {
        var order = Desk.Issue(Person!.Value, Vehicle!.Value, Route, Basis);
        return (order, Daily.Format("trv.issued", order.Number));
    }
}

public sealed class CostLine(SettleForm form, DailyWork daily, IReadOnlyList<Choice<CostKind>> kinds) : Model
{
    public IReadOnlyList<Choice<CostKind>> Kinds => kinds;
    public Choice<CostKind>? Kind
    {
        get;
        set
        {
            if (value is null || value == field)
                return;
            field = value;
            form.Edited();
        }
    } = kinds[0];
    public string Document
    {
        get;
        set
        {
            field = value;
            form.Edited();
        }
    } = "";
    public string Amount
    {
        get;
        set
        {
            field = value;
            form.Edited();
        }
    } = "";
    private string Number => $", {form.Costs.IndexOf(this) + 1}";
    public string KindName => daily["trv.costkind"] + Number;
    public string DocumentText => daily["trv.receipt"];
    public string DocumentName => DocumentText + Number;
    public string AmountText => daily["trv.costamount"];
    public string AmountName => AmountText + Number;
    public string RemoveName => daily["trv.removecost"] + Number;
    internal bool Wrong => Document.Trim().Length == 0 || Numbers.Parse(Amount, 2) is not > 0;
}

/// <summary>The settlement after the trip: real times, receipts and the report.</summary>
public sealed class SettleForm : TravelForm
{
    private readonly BusinessTrip _trip;
    private readonly IReadOnlyList<Choice<CostKind>> _kinds;

    public SettleForm(DailyWork daily, TravelModel owner, BusinessTrip trip) : base(daily, owner)
    {
        (_trip, _kinds) = (trip, Choices<CostKind>());
        var (left, came) = trip.Settlement is { } old ? (old.Left, old.Came) : (trip.Plan.Leaves, trip.Plan.Returns);
        (LeaveDate, LeaveTime, ReturnDate, ReturnTime, Report) = (Numbers.Date(DateOnly.FromDateTime(left)), Numbers.Time(left), Numbers.Date(DateOnly.FromDateTime(came)), Numbers.Time(came), trip.Settlement?.Report ?? "");
        foreach (var cost in trip.Settlement?.Costs ?? [])
            Costs.Add(new(this, daily, _kinds) { Kind = _kinds.Single(k => k.Value == cost.Kind), Document = cost.Document, Amount = Numbers.Money(cost.Amount) });
        Touched = false;
    }

    public override string Title => Daily.Format("trv.settle.title", _trip.Number);
    public string Who => $"{_trip.Person.Name}, {_trip.Where}";
    public string LeaveDate { get; set => Set(ref field, value); } = "";
    public string LeaveTime { get; set => Set(ref field, value); } = "";
    public string ReturnDate { get; set => Set(ref field, value); } = "";
    public string ReturnTime { get; set => Set(ref field, value); } = "";
    public string Report { get; set => Set(ref field, value); } = "";
    public ObservableCollection<CostLine> Costs { get; } = [];
    public Visibility NoCostsVisibility => ShowWhen(Costs.Count == 0);
    public Visibility FreeMealsVisibility => ShowWhen(_trip.Plan.FreeMeals);

    internal override void Edited()
    {
        base.Edited();
        foreach (var line in Costs)
            line.Changed();
    }

    /// <summary>A number that is too large to be paid is refused when saved, and may not break the sum before that.</summary>
    private decimal Known(string text) => Numbers.Parse(text, 2) is { } amount && amount <= Desk.Rules.LargestAmount ? amount : 0;
    private TimeSpan? Time => Numbers.Moment(LeaveDate, LeaveTime) is { } left && Numbers.Moment(ReturnDate, ReturnTime) is { } came && came > left ? came - left : null;
    private decimal Sum => (Time is { } time ? Desk.PerDiemAmount(time) : 0) + Costs.Sum(c => Known(c.Amount));
    public string PerDiems => Time is { } time ? Daily.Format("trv.count", Desk.PerDiems(time).ToString("0.#", System.Globalization.CultureInfo.GetCultureInfo("sr-Latn-RS")), Numbers.Money(Desk.Rules.PerDiem)) : Daily["trv.count.none"];
    public string PerDiemAmount => Numbers.Money(Time is { } time ? Desk.PerDiemAmount(time) : 0);
    public string Total => Numbers.Money(Sum);
    public string Advance => Numbers.Money(_trip.Plan.Advance);
    public string DueText => Daily[Sum < _trip.Plan.Advance ? "trv.giveback" : "d.topay"];
    public string Due => Numbers.Money(Math.Abs(Sum - _trip.Plan.Advance));

    public void Add()
    {
        Costs.Add(new(this, Daily, _kinds));
        Edited();
    }

    public void Remove(CostLine line)
    {
        Costs.Remove(line);
        Edited();
    }

    /// <summary>The first cost that the refusal is about.</summary>
    internal int Wrong(string code) => Costs.IndexOf(Costs.FirstOrDefault(c => code switch
    {
        "trv.free" => c.Kind!.Value == CostKind.Lodging,
        "trv.large" => Numbers.Parse(c.Amount, 2) > Desk.Rules.LargestAmount,
        _ => c.Wrong,
    }) ?? Costs[0]);

    protected override (TravelPaper, string) Write()
    {
        Desk.Settle(_trip, Moment(LeaveDate, LeaveTime, "trv.leave"), Moment(ReturnDate, ReturnTime, "trv.return"),
            [.. Costs.Select(c => new TravelCost(c.Kind!.Value, c.Document.Trim(), Numbers.Parse(c.Amount, 2) ?? throw new RefusedException("trv.cost")))], Report);
        return (_trip, Daily.Format("trv.settled", _trip.Number));
    }
}

public sealed class TravelModel(DailyWork daily) : Model
{
    private TravelDesk Desk => daily.Store.Travel;
    private TravelPaper? _selected = daily.Store.Travel.Papers.FirstOrDefault(p => p.Open);
    private TravelFilter _filter = TravelFilter.Open;

    /// <summary>The form that is being filled in; null while the list is shown.</summary>
    public TravelForm? Form { get; private set; }
    public Visibility ListVisibility => ShowWhen(Form is null);
    public TripForm? Trip => Form as TripForm;
    public VehicleForm? Vehicle => Form as VehicleForm;
    public SettleForm? Settlement => Form as SettleForm;
    public Visibility TripVisibility => ShowWhen(Trip is not null);
    public Visibility VehicleVisibility => ShowWhen(Vehicle is not null);
    public Visibility SettlementVisibility => ShowWhen(Settlement is not null);

    public IReadOnlyList<Choice<TravelFilter>> Filters { get; } = [.. Enum.GetValues<TravelFilter>().Select(f => new Choice<TravelFilter>(f, daily["trv.filter." + f]))];
    public Choice<TravelFilter>? Filter
    {
        get => Filters.Single(f => f.Value == _filter);
        set
        {
            if (value is null)
                return;
            _filter = value.Value;
            SelectFirst();
        }
    }
    public string Query
    {
        get;
        set
        {
            field = value;
            SelectFirst();
        }
    } = "";
    public IReadOnlyList<TravelRow> Rows => [.. Found.Select(Row)];
    public TravelRow? SelectedRow
    {
        get => _selected is not null && Found.Contains(_selected) ? Row(_selected) : null;
        set
        {
            // The list reports null whenever it is filled again; that is not a choice of the person.
            if (value is null || value.Paper == _selected)
                return;
            if (LeaveDrive())
                Select(value.Paper);
            else
                Changed();
        }
    }
    public Visibility NothingVisibility => ShowWhen(Rows.Count == 0);
    public string Summary => daily.Format("trv.sum", Rows.Count);

    // The chosen order
    private BusinessTrip? ChosenTrip => _selected as BusinessTrip;
    private VehicleOrder? ChosenVehicle => _selected as VehicleOrder;
    public Visibility DetailVisibility => ShowWhen(_selected is not null);
    public TravelRow? Detail => _selected is null ? null : Row(_selected);
    public string Heading => _selected is null ? "" : daily[_selected is BusinessTrip ? "d.travel" : "d.vehicleorder"] + " " + _selected.Number;
    public string Purpose => ChosenTrip?.Plan.Purpose ?? ChosenVehicle?.Basis ?? "";
    public IReadOnlyList<Fact> Facts => _selected switch
    {
        BusinessTrip { Plan: var p } trip =>
        [
            new(daily["d.departure"], Numbers.Moment(trip.Settlement?.Left ?? p.Leaves)), new(daily[trip.Settlement is null ? "d.returnplan" : "d.arrival"], Numbers.Moment(trip.Settlement?.Came ?? p.Returns)),
            new(daily["d.transport"], daily["trv.Transport." + p.Transport]), new(daily["trv.lodging"], daily["trv.Lodging." + p.Lodging]),
            .. trip.DecidedBy.Length == 0 ? [] : new Fact[] { new(daily["trv.decided"], trip.DecidedBy) },
            .. trip.State == TravelState.Approved ? [new(daily["trv.settleby"], Numbers.Date(Desk.SettleBy(trip)))] : Array.Empty<Fact>(),
        ],
        VehicleOrder order =>
        [
            new(daily["trv.vehicle"], order.Vehicle.Name), new(daily["d.registration"], order.Vehicle.Plate), new(daily["trv.issuedon"], Numbers.Date(order.Date)), new(daily["trv.validto"], Numbers.Date(order.ValidTo)),
            new(daily["d.orderissued"], order.DecidedBy), .. order.Fuel.Length == 0 ? [] : new Fact[] { new(daily["d.fuel"], order.Fuel) },
        ],
        _ => [],
    };
    public string RowsTitle => daily[_selected is VehicleOrder ? "d.drives" : ChosenTrip?.Settlement is null ? "trv.planned" : "trv.costs"];
    public IReadOnlyList<AmountRow> Amounts => _selected switch
    {
        BusinessTrip { Settlement: { } s } trip => [PerDiems(s.Came - s.Left), .. s.Costs.Select(c => new AmountRow(daily["trv.CostKind." + c.Kind], c.Document, Numbers.Money(c.Amount))),
            new(daily["d.costtotal"], "", Numbers.Money(Desk.Total(s))), new(daily["trv.advanceapproved"], "", Numbers.Money(trip.Plan.Advance))],
        BusinessTrip trip => [PerDiems(trip.Plan.Returns - trip.Plan.Leaves), new(daily["trv.othercosts"], daily["trv.estimated"], Numbers.Money(trip.Plan.Estimate))],
        VehicleOrder order => [.. order.Drives.Select(d => new AmountRow(d.Route, $"{Numbers.Moment(d.Left)} – {(d.Left.Date == d.Came.Date ? Numbers.Time(d.Came) : Numbers.Moment(d.Came))} · {Numbers.Quantity(d.Start)} – {Numbers.Quantity(d.End)}{(d.Stops.Length > 0 ? " · " + d.Stops : "")}", $"{Numbers.Quantity(d.Length)} km"))],
        _ => [],
    };
    public Visibility NoAmountsVisibility => ShowWhen(Amounts.Count == 0);
    public string MainText => daily[_selected is VehicleOrder ? "trv.kilometres" : ChosenTrip?.Settlement is null ? "d.advancetopay" : Desk.ToPay(ChosenTrip) < 0 ? "trv.giveback" : "d.topay"];
    public string Main => _selected switch
    {
        VehicleOrder order => $"{Numbers.Quantity(order.Kilometres)} km",
        BusinessTrip { Settlement: not null } trip => Numbers.Money(Math.Abs(Desk.ToPay(trip))),
        BusinessTrip trip => Numbers.Money(trip.Plan.Advance),
        _ => "",
    };
    public string Report => ChosenTrip?.Settlement?.Report ?? "";
    public Visibility ReportVisibility => ShowWhen(Report.Length > 0);
    public Visibility FreeMealsVisibility => ShowWhen(ChosenTrip is { Plan.FreeMeals: true, State: not (TravelState.Refused or TravelState.Cancelled) });

    public Visibility DecideVisibility => ShowWhen(ChosenTrip?.State == TravelState.Waiting);
    public Visibility ApprovedVisibility => ShowWhen(ChosenTrip?.State == TravelState.Approved);
    public Visibility CheckVisibility => ShowWhen(ChosenTrip?.State == TravelState.Settled);
    public Visibility OfficeVisibility => ShowWhen(ChosenTrip?.State is TravelState.Waiting or TravelState.Settled);
    public Visibility DriveVisibility => ShowWhen(ChosenVehicle is { Open: true });
    public Visibility CancelVisibility => ShowWhen(ChosenTrip is { State: TravelState.Approved, Settlement: null });
    public Notice? Problem { get; private set; }
    /// <summary>The code of the last refusal, so that the view can put the cursor into the field.</summary>
    public string ProblemCode { get; private set; } = "";
    public Visibility ProblemVisibility => ShowWhen(Problem is not null);

    // The next drive of an open order for a vehicle
    public string DriveRoute { get; set; } = "";
    public string DriveDate
    {
        get;
        set
        {
            // The arrival follows until the person writes another day for it.
            if (DriveCameDate == field)
                DriveCameDate = value;
            field = value;
            Changed();
        }
    } = "";
    public string DriveLeft { get; set; } = "";
    public string DriveCameDate { get; set; } = "";
    public string DriveCame { get; set; } = "";
    public string DriveEnd { get; set; } = "";
    public string DriveStops { get; set; } = "";
    public string Fuel { get; set; } = "";
    /// <summary>An order that was opened again already has a note about fuel.</summary>
    private string SavedFuel => ChosenVehicle is { Open: true } order ? order.Fuel : "";
    private bool Typed => DriveTyped || Fuel.Trim() != SavedFuel;
    private bool DriveTyped => (DriveRoute + DriveLeft + DriveCame + DriveEnd + DriveStops).Trim().Length > 0;
    public Visibility RemoveDriveVisibility => ShowWhen(ChosenVehicle is { Open: true, Drives.Count: > 0 });
    public Visibility WithdrawVisibility => ShowWhen(ChosenVehicle is { Open: true, Drives.Count: 0 });
    public string Meter => ChosenVehicle is { } order ? daily.Format("trv.meter", Numbers.Quantity(order.Vehicle.Kilometres)) : "";

    public void Select(TravelPaper paper)
    {
        (_selected, Problem, ProblemCode) = (paper, null, "");
        EmptyDrive();
        Changed();
    }

    public void StartTrip() => Start(new TripForm(daily, this));
    public void StartVehicle() => Start(new VehicleForm(daily, this));
    public void StartSettlement() => Start(new SettleForm(daily, this, ChosenTrip!));

    /// <summary>After saving: the list must show the paper, whatever was filtered before.</summary>
    internal void Close(TravelPaper paper)
    {
        (Form, _filter, Query) = (null, TravelFilter.Open, "");
        Select(paper);
    }

    public void GiveUp()
    {
        if (Form is null || Form.Touched && !daily.Ask(new(daily["trv.leaveform"], daily["trv.leaveform.t"], daily["draft.leave.go"], daily["draft.stay"])))
            return;
        Form = null;
        Changed();
    }

    public void Approve() => Do(() => Desk.Decide(ChosenTrip!, true), "trv.approved");
    public void Refuse() => Do(() => Desk.Decide(ChosenTrip!, false), "trv.refused", "trv.refuse.t", "trv.refuse");
    public void Cancel() => Do(() => Desk.Cancel(ChosenTrip!), "trv.cancelled", ChosenTrip!.Plan.Advance > 0 ? "trv.cancel.money" : "trv.cancel.t", "trv.cancel");
    public void Accept() => Do(() => Desk.Check(ChosenTrip!, true), "trv.closed", "trv.accept.t", "trv.accept");
    public void SendBack() => Do(() => Desk.Check(ChosenTrip!, false), "trv.sentback");
    public void Withdraw() => Do(() =>
    {
        Desk.Cancel(ChosenVehicle!);
        EmptyDrive();
    }, "trv.cancelled", "trv.cancel.t", "trv.withdraw");
    public void RemoveLast() => Do(() => Desk.RemoveLast(ChosenVehicle!), "trv.removed", "trv.remove.t", "trv.remove");
    public Visibility ReopenVisibility => ShowWhen(ChosenVehicle is { } order && Desk.CanReopen(order));
    public void Reopen() => Do(() =>
    {
        Desk.Reopen(ChosenVehicle!);
        EmptyDrive();
    }, "trv.reopened");

    // The question shows the reading, because that is where a mistake is made.
    public void Return() => Do(() =>
    {
        if (DriveTyped)
            throw new RefusedException("trv.unsaved");
        Desk.Return(ChosenVehicle!, Fuel);
        EmptyDrive();
    }, "trv.returned", DriveTyped || ChosenVehicle is not { Drives.Count: > 0 } ? "" : "trv.return.t", "trv.return.go");

    public void AddDrive() => Do(() =>
    {
        Desk.Add(ChosenVehicle!, DriveRoute, Numbers.Moment(DriveDate, DriveLeft) ?? throw new RefusedException("trv.moment"), Numbers.Moment(DriveCameDate, DriveCame) ?? throw new RefusedException("trv.moment"),
            (int)(Numbers.Parse(DriveEnd, 0) is { } end and < int.MaxValue ? end : throw new RefusedException("trv.km", Numbers.Quantity(ChosenVehicle!.Vehicle.Kilometres))), DriveStops);
        var (fuel, day) = (Fuel, DriveCameDate);
        EmptyDrive();
        (Fuel, DriveCameDate, DriveDate) = (fuel, day, day);
    }, "trv.driven");

    public void Print() => daily.Print(_selected!);

    private bool LeaveDrive() => !Typed || daily.Ask(new(daily["trv.leaveform"], daily["trv.leavedrive.t"], daily["draft.leave.go"], daily["draft.stay"]));

    private void Start(TravelForm form)
    {
        if (!LeaveDrive())
            return;
        EmptyDrive();
        Form = form;
        Changed();
    }

    private void EmptyDrive()
    {
        (DriveRoute, DriveLeft, DriveCame, DriveEnd, DriveStops, Fuel) = ("", "", "", "", "", SavedFuel);
        DriveCameDate = DriveDate = Numbers.Date(daily.Store.Today);
    }

    /// <param name="question">A step that cannot be taken back is asked about first.</param>
    private void Do(Action action, string done, string question = "", string yes = "")
    {
        (Problem, ProblemCode) = (null, "");
        if (question.Length > 0 && !daily.Ask(new(daily[yes], daily.Format(question, _selected!.Number, Numbers.Money(ChosenTrip?.Plan.Advance ?? 0), Numbers.Quantity(ChosenVehicle?.Vehicle.Kilometres ?? 0), Numbers.Quantity(ChosenVehicle?.Kilometres ?? 0)), daily[yes], daily["cancel"])))
            return;
        try
        {
            action();
            daily.Notify("Success", daily.Format(done, _selected!.Number));
        }
        catch (RefusedException e)
        {
            (Problem, ProblemCode) = (daily.Refusal(e), e.Code);
        }
        Changed();
    }

    private IEnumerable<TravelPaper> Found => Desk.Papers.Where(p => _filter switch
    {
        TravelFilter.Open => p.Open,
        TravelFilter.Decide => p is BusinessTrip { State: TravelState.Waiting or TravelState.Settled },
        TravelFilter.Late => Desk.Late(p),
        TravelFilter.Done => !p.Open,
        _ => true,
    } && $"{p.Number} {p.Person.Name} {p.Where}".Contains(Query.Trim(), StringComparison.CurrentCultureIgnoreCase));

    private void SelectFirst()
    {
        // With nothing found, no order may stay open on the right: its buttons would act on it.
        // A drive that is being typed keeps its order open; the heading on the right says which one it is.
        if (_selected is null || !Found.Contains(_selected) && !Typed)
        {
            (_selected, Problem, ProblemCode) = (Found.FirstOrDefault(), null, "");
            EmptyDrive();
        }
        Changed();
    }

    private AmountRow PerDiems(TimeSpan time) => new(daily["d.perdiem"], daily.Format("trv.count", Desk.PerDiems(time).ToString("0.#", System.Globalization.CultureInfo.GetCultureInfo("sr-Latn-RS")), Numbers.Money(Desk.Rules.PerDiem)), Numbers.Money(Desk.PerDiemAmount(time)));

    private TravelRow Row(TravelPaper paper)
    {
        var late = Desk.Late(paper);
        var (kind, status) = paper switch
        {
            VehicleOrder { Cancelled: true } => ("Neutral", "trv.TravelState.Cancelled"),
            VehicleOrder { Returned: true } => ("Success", "trv.vehicle.Returned"),
            VehicleOrder => late ? ("Warning", "trv.vehicle.Expired") : ("Neutral", "trv.vehicle.Open"),
            BusinessTrip { State: TravelState.Approved, Settlement: not null } when !late => ("Warning", "trv.correcting"),
            BusinessTrip { State: var state } => late ? ("Warning", "trv.late")
                : (state switch { TravelState.Waiting or TravelState.Settled => "Warning", TravelState.Closed => "Success", TravelState.Refused => "Danger", _ => "Neutral" }, "trv.TravelState." + state),
            _ => throw new InvalidOperationException(),
        };
        return new(paper, paper.Number, paper.Person.Name, paper.Where, daily.Format(paper is VehicleOrder ? "trv.when.issued" : "trv.when.leaves", Numbers.Date(paper is VehicleOrder ? paper.Date : DateOnly.FromDateTime(paper.Leaves))), kind, daily[status]);
    }
}
