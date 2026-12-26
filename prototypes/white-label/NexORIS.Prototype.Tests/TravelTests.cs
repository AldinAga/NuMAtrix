using NexORIS.Demo;

namespace NexORIS.Prototype.Tests;

public class TravelTests
{
    private readonly TravelDesk _desk = DemoCompany.Create(Repo.Permissions).Travel;
    private static readonly DateTime Now = new(2026, 12, 26, 7, 0, 0);

    private TripPlan Plan(double hours = 13, decimal estimate = 0, decimal advance = 0, Lodging lodging = Lodging.None) =>
        new(_desk.Employees[0], "Mesto", "Zadatak", Now, Now.AddHours(hours), Transport.Public, lodging, false, estimate, advance);
    private BusinessTrip Approved(TripPlan plan)
    {
        var trip = _desk.Request(plan);
        _desk.Decide(trip, true);
        return trip;
    }
    private static (string, string) Refusal(Action action)
    {
        var e = Assert.Throws<RefusedException>(action);
        return (e.Code, e.About);
    }

    [Theory]
    [InlineData(7.99, 0)]
    [InlineData(8, 0.5)]
    [InlineData(12, 0.5)]
    [InlineData(12.01, 1)]
    [InlineData(24, 1)]
    [InlineData(31.9, 1)]
    [InlineData(35, 1.5)]
    [InlineData(37, 2)]
    [InlineData(72, 3)]
    public void Per_diems_follow_the_hours(double hours, double expected) => Assert.Equal((decimal)expected, _desk.PerDiems(TimeSpan.FromHours(hours)));

    [Fact]
    public void Demo_company_has_an_order_in_every_state()
    {
        Assert.Equal(new[] { TravelState.Waiting, TravelState.Approved, TravelState.Refused, TravelState.Cancelled, TravelState.Settled, TravelState.Closed }, _desk.Papers.OfType<BusinessTrip>().Select(t => t.State).Distinct().Order());
        Assert.Contains(_desk.Papers, _desk.Late);
        Assert.Contains(_desk.Papers, p => p is VehicleOrder { Open: true });
        Assert.Equal(_desk.Papers.Count, _desk.Papers.Select(p => p.Number).Distinct().Count());
        foreach (var vehicle in _desk.Vehicles)
            foreach (var (a, b) in _desk.Papers.OfType<VehicleOrder>().Where(o => o.Vehicle == vehicle).Reverse().SelectMany(o => o.Drives).Pairs())
                Assert.Equal(a.End, b.Start);
    }

    [Fact]
    public void Request_is_refused_for_the_right_reason()
    {
        Assert.Equal("trv.place", Refusal(() => _desk.Request(Plan() with { Place = " " })).Item1);
        Assert.Equal("trv.purpose", Refusal(() => _desk.Request(Plan() with { Purpose = "" })).Item1);
        Assert.Equal("trv.before", Refusal(() => _desk.Request(Plan() with { Leaves = Now.AddDays(-1) })).Item1);
        Assert.Equal("trv.times", Refusal(() => _desk.Request(Plan(0))).Item1);
        Assert.Equal(("trv.advance", "4.471,00"), Refusal(() => _desk.Request(Plan(estimate: 1_000, advance: 4_471.01m))));
        Assert.Equal(4_471, _desk.Request(Plan(estimate: 1_000, advance: 4_471)).Plan.Advance);
    }

    [Fact]
    public void Settlement_counts_real_hours_and_gives_the_difference_to_the_advance()
    {
        var trip = Approved(Plan(advance: 3_000));
        var left = Now.AddDays(0).Date.AddHours(1);
        _desk.Settle(trip, left, left.AddHours(9), [new(CostKind.Ticket, "1", 200)], "Gotovo");
        Assert.Equal(1_935.50m, _desk.Total(trip.Settlement!));
        Assert.Equal(-1_064.50m, _desk.ToPay(trip));
        _desk.Check(trip, false);
        Assert.Equal(TravelState.Approved, trip.State);
        Assert.NotNull(trip.Settlement);
        _desk.Settle(trip, left, left.AddHours(13), [], "Gotovo");
        _desk.Check(trip, true);
        Assert.Equal(471, _desk.ToPay(trip));
        Assert.False(trip.Open);
    }

    [Fact]
    public void Settlement_is_refused_for_the_right_reason()
    {
        var trip = Approved(Plan(lodging: Lodging.Free));
        string Settle(DateTime left, DateTime came, string report, params TravelCost[] costs) => Refusal(() => _desk.Settle(trip, left, came, costs, report)).Item1;
        Assert.Equal("trv.times", Settle(Now, Now, "x"));
        Assert.Equal("trv.times", Settle(Now.AddDays(-1), Now, "x"));
        Assert.Equal("trv.future", Settle(Now, Now.AddDays(1), "x"));
        Assert.Equal("trv.cost", Settle(Now, Now.AddHours(9), "x", new TravelCost(CostKind.Toll, "", 5)));
        Assert.Equal("trv.cost", Settle(Now, Now.AddHours(9), "x", new TravelCost(CostKind.Toll, "1", 0)));
        Assert.Equal("trv.free", Settle(Now, Now.AddHours(9), "x", new TravelCost(CostKind.Lodging, "1", 5)));
        Assert.Equal("trv.report", Settle(Now, Now.AddHours(9), ""));
        Assert.Equal(TravelState.Approved, trip.State);
    }

    [Fact]
    public void Steps_are_possible_only_in_their_order()
    {
        var trip = _desk.Request(Plan());
        foreach (var step in new Action[] { () => _desk.Cancel(trip), () => _desk.Check(trip, true), () => _desk.Settle(trip, Now, Now.AddHours(1), [], "x") })
            Assert.Equal("trv.state", Refusal(step).Item1);
        _desk.Decide(trip, false);
        Assert.Equal("trv.state", Refusal(() => _desk.Decide(trip, true)).Item1);
        var other = Approved(Plan());
        _desk.Cancel(other);
        Assert.False(other.Open);
        var corrected = Approved(Plan());
        _desk.Settle(corrected, Now, Now.AddHours(1), [], "x");
        _desk.Check(corrected, false);
        Assert.Equal("trv.state", Refusal(() => _desk.Cancel(corrected)).Item1);
    }

    [Fact]
    public void Mistakes_in_large_numbers_and_dates_are_refused_and_do_not_break_the_list()
    {
        const decimal huge = 79228162514264337593543950335m;
        Assert.Equal("trv.large", Refusal(() => _desk.Request(Plan(estimate: huge))).Item1);
        Assert.Equal("trv.advance", Refusal(() => _desk.Request(Plan(advance: huge))).Item1);
        Assert.Equal("trv.long", Refusal(() => _desk.Request(Plan() with { Returns = DateTime.MaxValue })).Item1);
        Assert.Equal("trv.long", Refusal(() => _desk.Request(Plan() with { Leaves = DateTime.MaxValue.AddHours(-9), Returns = DateTime.MaxValue })).Item1);
        var trip = Approved(Plan());
        Assert.Equal("trv.large", Refusal(() => _desk.Settle(trip, Now, Now.AddHours(1), [new(CostKind.Toll, "1", 5e28m), new(CostKind.Toll, "2", 5e28m)], "x")).Item1);
        Assert.All(_desk.Papers, p => _desk.Late(p));
    }

    [Fact]
    public void One_person_has_one_trip_at_a_time()
    {
        var first = Approved(Plan());
        Assert.Equal(("trv.overlap", first.Number), Refusal(() => _desk.Request(Plan(2))));
        Assert.NotNull(_desk.Request(Plan(2) with { Person = _desk.Employees[2] }));
        Assert.NotNull(_desk.Request(Plan() with { Leaves = first.Plan.Returns, Returns = first.Plan.Returns.AddHours(1) }));
        _desk.Cancel(first);
        Assert.NotNull(_desk.Request(Plan(2)));
    }

    [Fact]
    public void Wrong_vehicle_order_and_wrong_reading_can_be_taken_back()
    {
        var (driver, van) = (_desk.Employees[3], _desk.Vehicles[0]);
        var before = van.Kilometres;
        var wrong = _desk.Issue(driver, van, "A – B", "");
        _desk.Cancel(wrong);
        Assert.False(wrong.Open);
        var order = _desk.Issue(driver, van, "A – B", "");
        _desk.Add(order, "A – B", Now, Now.AddHours(1), before + 40);
        Assert.Equal("trv.state", Refusal(() => _desk.Cancel(order)).Item1);
        _desk.Add(order, "B – A", Now.AddHours(1), Now.AddHours(2), 847_500);
        _desk.RemoveLast(order);
        _desk.Add(order, "B – A", Now.AddHours(1), Now.AddHours(2), before + 80);
        Assert.Equal((before + 80, 80), (van.Kilometres, order.Kilometres));
        _desk.Return(order, "");
        Assert.Equal("trv.state", Refusal(() => _desk.RemoveLast(order)).Item1);
        // Seen only after closing: possible until the vehicle has a newer order.
        _desk.Reopen(order);
        _desk.RemoveLast(order);
        Assert.Equal(before + 40, van.Kilometres);
        _desk.Return(order, "");
        var next = _desk.Issue(driver, van, "A – B", "");
        Assert.False(_desk.CanReopen(order));
        Assert.Equal("trv.state", Refusal(() => _desk.Reopen(order)).Item1);
        Assert.Equal("trv.drive", Refusal(() => _desk.Add(next, "A – B", Now.AddMinutes(30), Now.AddHours(3), before + 90)).Item1);
        _desk.Cancel(next);
        Assert.True(_desk.CanReopen(order));
    }

    [Fact]
    public void Drive_may_pass_midnight()
    {
        var order = _desk.Papers.OfType<VehicleOrder>().First(o => o.Open);
        _desk.Add(order, "A – B", new(2026, 12, 25, 22, 0, 0), new(2026, 12, 26, 2, 0, 0), order.Vehicle.Kilometres + 90);
        Assert.Equal(90, order.Drives[^1].Length);
    }

    [Fact]
    public void Drive_that_starts_on_the_last_day_belongs_to_the_order()
    {
        var day = new DateOnly(2026, 12, 20);
        var desk = new TravelDesk(() => day) { Rules = _desk.Rules, Approver = "A", Employees = _desk.Employees, Vehicles = _desk.Vehicles };
        var order = desk.Issue(_desk.Employees[3], _desk.Vehicles[2], "A – B", "");
        day = order.ValidTo.AddDays(1);
        var start = order.Vehicle.Kilometres;
        Assert.Equal("trv.expired", Refusal(() => desk.Add(order, "A – B", day.ToDateTime(new(0, 30)), day.ToDateTime(new(2, 0)), start + 9)).Item1);
        desk.Add(order, "A – B", order.ValidTo.ToDateTime(new(22, 0)), day.ToDateTime(new(2, 0)), start + 90);
        Assert.Equal(90, order.Kilometres);
    }

    [Fact]
    public void Vehicle_order_is_one_for_a_vehicle_and_follows_its_meter()
    {
        var (driver, van, truck) = (_desk.Employees[3], _desk.Vehicles[0], _desk.Vehicles[1]);
        Assert.Equal("trv.busy", Refusal(() => _desk.Issue(driver, truck, "A – B", "")).Item1);
        Assert.Equal("trv.route", Refusal(() => _desk.Issue(driver, van, " ", "")).Item1);
        var order = _desk.Issue(driver, van, "A – B", "");
        Assert.Equal(new(2027, 1, 25), order.ValidTo);
        Assert.Equal("trv.nodrive", Refusal(() => _desk.Return(order, "")).Item1);
        Assert.Equal("trv.km", Refusal(() => _desk.Add(order, "A – B", Now, Now.AddHours(1), van.Kilometres)).Item1);
        Assert.Equal("trv.drive", Refusal(() => _desk.Add(order, "A – B", Now, Now, van.Kilometres + 1)).Item1);
        Assert.Equal("trv.future", Refusal(() => _desk.Add(order, "A – B", Now, Now.AddDays(1), van.Kilometres + 1)).Item1);
        _desk.Add(order, "A – B", Now, Now.AddHours(1), van.Kilometres + 40);
        Assert.Equal("trv.drive", Refusal(() => _desk.Add(order, "B – A", Now, Now.AddHours(2), van.Kilometres + 40)).Item1);
        _desk.Return(order, "");
        Assert.Equal(40, order.Kilometres);
        Assert.Equal("trv.state", Refusal(() => _desk.Add(order, "B – A", Now.AddHours(2), Now.AddHours(3), van.Kilometres + 40)).Item1);
        Assert.Equal(van.Kilometres, _desk.Issue(driver, van, "A – B", "").Vehicle.Kilometres);
    }

    [Theory]
    [InlineData("21.12.2026.", "07:00", true)]
    [InlineData("1.2.2027", "7:05", true)]
    [InlineData("21.12.2026..", "7:00", true)]
    [InlineData("31.2.2027.", "7:00", false)]
    [InlineData("21.12.26.", "7:00", false)]
    [InlineData("21.12.2026.", "24:00", false)]
    [InlineData("", "", false)]
    public void Date_and_time_are_read_the_way_people_write_them(string date, string time, bool valid) => Assert.Equal(valid, Numbers.Moment(date, time) is not null);
}

internal static class Sequence
{
    public static IEnumerable<(T, T)> Pairs<T>(this IEnumerable<T> items)
    {
        var list = items.ToList();
        return list.Zip(list.Skip(1));
    }
}
