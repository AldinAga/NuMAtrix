namespace NexORIS.Demo;

/// <summary>Amounts and periods that a country or a company sets. They are data of the company and not of this code.</summary>
/// <param name="PerDiem">For a full day in the country.</param>
/// <param name="SettleDays">Days after the return in which the traveller hands in the costs.</param>
/// <param name="VehicleOrderDays">Days for which an order for a vehicle may be used, counted from its issue.</param>
/// <param name="HalfFrom">Hours from which the traveller gets a half.</param>
/// <param name="FullAfter">Hours after which the traveller gets a full one.</param>
/// <param name="LongestDays">A longer trip is taken for a mistake in the date.</param>
/// <param name="LargestAmount">A larger amount is taken for a mistake in the number.</param>
public sealed record TravelRules(decimal PerDiem, int SettleDays, int VehicleOrderDays, int HalfFrom, int FullAfter, int LongestDays, decimal LargestAmount);

public sealed record Employee(string Name, string Job, string Unit);
public sealed class Vehicle(string name, string plate, int kilometres)
{
    public string Name => name;
    public string Plate => plate;
    /// <summary>What the meter showed after the last drive.</summary>
    public int Kilometres { get; internal set; } = kilometres;
}

public enum TravelState { Waiting, Approved, Refused, Cancelled, Settled, Closed }
public enum Transport { CompanyCar, Public, OwnCar }
public enum Lodging { None, Invoice, Free }
public enum CostKind { Lodging, Ticket, Toll, Fuel, Other }

/// <param name="Document">The receipt that proves the cost.</param>
public sealed record TravelCost(CostKind Kind, string Document, decimal Amount);
public sealed record TripSettlement(DateOnly Date, DateTime Left, DateTime Came, IReadOnlyList<TravelCost> Costs, string Report);
/// <param name="Start">Kilometres on the meter.</param>
public sealed record Drive(string Route, DateTime Left, DateTime Came, int Start, int End, string Stops)
{
    public int Length => End - Start;
}

/// <summary>What the list of travel orders shows of both kinds.</summary>
public abstract class TravelPaper(string number, DateOnly date, Employee person, string where)
{
    public string Number => number;
    public DateOnly Date => date;
    public Employee Person => person;
    public string Where => where;
    public string DecidedBy { get; internal set; } = "";
    public abstract DateTime Leaves { get; }
    public abstract bool Open { get; }
}

/// <summary>What the applicant asks for.</summary>
public sealed record TripPlan(Employee Person, string Place, string Purpose, DateTime Leaves, DateTime Returns, Transport Transport, Lodging Lodging, bool FreeMeals, decimal Estimate, decimal Advance);

public sealed class BusinessTrip(string number, DateOnly date, TripPlan plan) : TravelPaper(number, date, plan.Person, plan.Place)
{
    public TripPlan Plan => plan;
    public override DateTime Leaves => plan.Leaves;
    public TravelState State { get; internal set; }
    public TripSettlement? Settlement { get; internal set; }
    public override bool Open => State is TravelState.Waiting or TravelState.Approved or TravelState.Settled;
}

public sealed class VehicleOrder(string number, DateOnly date, Employee driver, Vehicle vehicle, string route, string basis, DateOnly validTo) : TravelPaper(number, date, driver, route)
{
    public Vehicle Vehicle => vehicle;
    public string Basis => basis;
    public DateOnly ValidTo => validTo;
    public IReadOnlyList<Drive> Drives { get; internal set; } = [];
    public string Fuel { get; internal set; } = "";
    public bool Returned { get; internal set; }
    /// <summary>Withdrawn before the first drive.</summary>
    public bool Cancelled { get; internal set; }
    public int Kilometres => Drives.Sum(d => d.Length);
    public override DateTime Leaves => Drives.Count > 0 ? Drives[0].Left : Date.ToDateTime(default);
    public override bool Open => !Returned && !Cancelled;
}

/// <summary>Travel orders of the demo company, for people and for vehicles. In memory only; nothing is paid or posted.</summary>
public sealed class TravelDesk(Func<DateOnly> today)
{
    private readonly List<TravelPaper> _papers = [];
    private int _trip = 15, _vehicle = 42;

    public required TravelRules Rules { get; init; }
    public required string Approver { get; init; }
    public IReadOnlyList<Employee> Employees { get; init; } = [];
    public IReadOnlyList<Vehicle> Vehicles { get; init; } = [];
    /// <summary>Newest first.</summary>
    public IReadOnlyList<TravelPaper> Papers => [.. _papers.AsEnumerable().Reverse()];

    /// <summary>
    /// A full one for each 24 hours, and a full one or a half for the rest.
    /// The source names the brackets 8 to 12 and 12 to 24 hours; the exact limits and trips over 24 hours are assumptions.
    /// </summary>
    public decimal PerDiems(TimeSpan trip)
    {
        var rest = trip - TimeSpan.FromDays(trip.Days);
        return trip.Days + (rest.TotalHours > Rules.FullAfter ? 1 : rest.TotalHours >= Rules.HalfFrom ? 0.5m : 0);
    }

    public decimal PerDiemAmount(TimeSpan trip) => Math.Round(PerDiems(trip) * Rules.PerDiem, 2, MidpointRounding.AwayFromZero);
    public decimal PerDiemAmount(TripSettlement s) => PerDiemAmount(s.Came - s.Left);
    public decimal Total(TripSettlement s) => PerDiemAmount(s) + s.Costs.Sum(c => c.Amount);
    /// <summary>Negative when the traveller gives money back.</summary>
    public decimal ToPay(BusinessTrip trip) => trip.Settlement is { } s ? Total(s) - trip.Plan.Advance : 0;
    public DateOnly SettleBy(BusinessTrip trip) => DateOnly.FromDateTime(trip.Settlement?.Came ?? trip.Plan.Returns).AddDays(Rules.SettleDays);
    public bool Late(TravelPaper paper) => paper switch
    {
        BusinessTrip { State: TravelState.Approved } trip => SettleBy(trip) < today(),
        VehicleOrder { Open: true } order => order.ValidTo < today(),
        _ => false,
    };

    // People

    public BusinessTrip Request(TripPlan plan)
    {
        if (string.IsNullOrWhiteSpace(plan.Place))
            throw new RefusedException("trv.place");
        if (string.IsNullOrWhiteSpace(plan.Purpose))
            throw new RefusedException("trv.purpose");
        if (DateOnly.FromDateTime(plan.Leaves) < today())
            throw new RefusedException("trv.before");
        if (plan.Returns <= plan.Leaves)
            throw new RefusedException("trv.times");
        Reasonable(plan.Leaves, plan.Returns);
        if (plan.Estimate < 0)
            throw new RefusedException("trv.estimate");
        if (plan.Estimate > Rules.LargestAmount)
            throw new RefusedException("trv.large", Numbers.Money(Rules.LargestAmount));
        Free(plan.Person, plan.Leaves, plan.Returns, null);
        var most = PerDiemAmount(plan.Returns - plan.Leaves) + plan.Estimate;
        if (plan.Advance < 0 || plan.Advance > most)
            throw new RefusedException("trv.advance", Numbers.Money(most));
        var trip = new BusinessTrip($"PN-{++_trip:0000}/{today():yy}", today(), plan with { Place = plan.Place.Trim(), Purpose = plan.Purpose.Trim() });
        _papers.Add(trip);
        return trip;
    }

    public void Decide(BusinessTrip trip, bool approve)
    {
        Need(trip, TravelState.Waiting);
        // An order is given before the departure; a late one can only be refused and written again.
        if (approve && DateOnly.FromDateTime(trip.Leaves) < today())
            throw new RefusedException("trv.before");
        (trip.State, trip.DecidedBy) = (approve ? TravelState.Approved : TravelState.Refused, Approver);
    }

    /// <summary>The trip did not take place.</summary>
    public void Cancel(BusinessTrip trip)
    {
        Need(trip, TravelState.Approved);
        // With a settlement, the trip did take place.
        if (trip.Settlement is not null)
            throw new RefusedException("trv.state");
        trip.State = TravelState.Cancelled;
    }

    public void Settle(BusinessTrip trip, DateTime left, DateTime came, IReadOnlyList<TravelCost> costs, string report)
    {
        Need(trip, TravelState.Approved);
        if (came <= left || DateOnly.FromDateTime(left) < trip.Date)
            throw new RefusedException("trv.times");
        if (DateOnly.FromDateTime(came) > today())
            throw new RefusedException("trv.future");
        if (costs.Any(c => c.Amount <= 0 || string.IsNullOrWhiteSpace(c.Document)))
            throw new RefusedException("trv.cost");
        if (costs.Any(c => c.Amount > Rules.LargestAmount))
            throw new RefusedException("trv.large", Numbers.Money(Rules.LargestAmount));
        Reasonable(left, came);
        Free(trip.Person, left, came, trip);
        if (trip.Plan.Lodging == Lodging.Free && costs.Any(c => c.Kind == CostKind.Lodging))
            throw new RefusedException("trv.free");
        if (string.IsNullOrWhiteSpace(report))
            throw new RefusedException("trv.report");
        (trip.Settlement, trip.State) = (new(today(), left, came, [.. costs], report.Trim()), TravelState.Settled);
    }

    /// <param name="accept">False sends it back; the traveller corrects what is already written.</param>
    public void Check(BusinessTrip trip, bool accept)
    {
        Need(trip, TravelState.Settled);
        trip.State = accept ? TravelState.Closed : TravelState.Approved;
    }

    // Vehicles

    public VehicleOrder Issue(Employee driver, Vehicle vehicle, string route, string basis)
    {
        if (string.IsNullOrWhiteSpace(route))
            throw new RefusedException("trv.route");
        // Two open orders for one vehicle could not both continue from its meter.
        if (_papers.OfType<VehicleOrder>().FirstOrDefault(o => o.Open && o.Vehicle == vehicle) is { } open)
            throw new RefusedException("trv.busy", open.Number);
        var order = new VehicleOrder($"PNV-{++_vehicle:0000}/{today():yy}", today(), driver, vehicle, route.Trim(), basis.Trim(), today().AddDays(Rules.VehicleOrderDays)) { DecidedBy = Approver };
        _papers.Add(order);
        return order;
    }

    public void Add(VehicleOrder order, string route, DateTime left, DateTime came, int end, string stops = "")
    {
        if (!order.Open)
            throw new RefusedException("trv.state");
        if (string.IsNullOrWhiteSpace(route))
            throw new RefusedException("trv.route");
        if (came <= left || DateOnly.FromDateTime(left) < order.Date || Of(order.Vehicle).SelectMany(o => o.Drives).Any(d => left < d.Came))
            throw new RefusedException("trv.drive");
        if (DateOnly.FromDateTime(came) > today())
            throw new RefusedException("trv.future");
        // A drive that starts on the last day may end after midnight.
        if (DateOnly.FromDateTime(left) > order.ValidTo)
            throw new RefusedException("trv.expired", Numbers.Date(order.ValidTo));
        if (end <= order.Vehicle.Kilometres)
            throw new RefusedException("trv.km", Numbers.Quantity(order.Vehicle.Kilometres));
        order.Drives = [.. order.Drives, new(route.Trim(), left, came, order.Vehicle.Kilometres, end, stops.Trim())];
        order.Vehicle.Kilometres = end;
    }

    public void Return(VehicleOrder order, string fuel)
    {
        if (!order.Open)
            throw new RefusedException("trv.state");
        if (order.Drives.Count == 0)
            throw new RefusedException("trv.nodrive");
        (order.Fuel, order.Returned) = (fuel.Trim(), true);
    }

    private IEnumerable<VehicleOrder> Of(Vehicle vehicle) => _papers.OfType<VehicleOrder>().Where(o => o.Vehicle == vehicle && !o.Cancelled);

    public bool CanReopen(VehicleOrder order) => order.Returned && Of(order.Vehicle).OrderBy(o => o.Number, StringComparer.Ordinal).Last() == order;

    /// <summary>A mistake seen after closing can be corrected until the vehicle gets its next order.</summary>
    public void Reopen(VehicleOrder order)
    {
        if (!CanReopen(order))
            throw new RefusedException("trv.state");
        order.Returned = false;
    }

    /// <summary>Takes back the last drive, so that a wrong reading does not stay on the meter.</summary>
    public void RemoveLast(VehicleOrder order)
    {
        if (!order.Open || order.Drives.Count == 0)
            throw new RefusedException("trv.state");
        order.Vehicle.Kilometres = order.Drives[^1].Start;
        order.Drives = [.. order.Drives.SkipLast(1)];
    }

    public void Cancel(VehicleOrder order)
    {
        if (!order.Open || order.Drives.Count > 0)
            throw new RefusedException("trv.state");
        order.Cancelled = true;
    }

    private void Reasonable(DateTime left, DateTime came)
    {
        if (came - left > TimeSpan.FromDays(Rules.LongestDays) || DateOnly.FromDateTime(left).DayNumber - today().DayNumber > 366)
            throw new RefusedException("trv.long", $"{Rules.LongestDays}");
    }

    /// <summary>Two trips of one person at the same time would pay the same hours twice.</summary>
    private void Free(Employee person, DateTime left, DateTime came, BusinessTrip? except)
    {
        foreach (var other in _papers.OfType<BusinessTrip>().Where(t => t != except && t.Person == person && t.State is not (TravelState.Refused or TravelState.Cancelled)))
            if (left < (other.Settlement?.Came ?? other.Plan.Returns) && came > (other.Settlement?.Left ?? other.Plan.Leaves))
                throw new RefusedException("trv.overlap", other.Number);
    }

    private static void Need(BusinessTrip trip, TravelState state)
    {
        if (trip.State != state)
            throw new RefusedException("trv.state");
    }
}
