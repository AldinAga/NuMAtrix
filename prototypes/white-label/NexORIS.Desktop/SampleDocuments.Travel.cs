using NexORIS.Demo;

namespace NexORIS.Desktop;

/// <summary>Travel orders filled in from the orders of the demo company. The samples are two orders that are already closed.</summary>
internal sealed partial class SampleDocuments
{
    private TPaper Sample<TPaper>() where TPaper : TravelPaper => travel.Papers.OfType<TPaper>().First(p => p is VehicleOrder { Returned: true } or BusinessTrip { State: TravelState.Closed, Plan.Advance: > 0 });

    /// <summary>The order itself, or the settlement once the costs are written.</summary>
    public SampleDocument Of(TravelPaper paper) => paper switch
    {
        VehicleOrder order => VehiclePaper(order),
        BusinessTrip { Settlement: not null } trip => TripCosts(trip),
        _ => TripOrder((BusinessTrip)paper),
    };

    private string Choice(Enum value) => t($"trv.{value.GetType().Name}.{value}");

    private SampleDocument TripOrder(BusinessTrip trip)
    {
        var plan = trip.Plan;
        return new("travel", t("grp.travel"), t("d.travel"), Internal: true)
        {
            Subtitle = $"{trip.Number}, {Written.Date(trip.Date)}",
            Mark = trip.State is TravelState.Approved or TravelState.Closed ? "" : t("trv.TravelState." + trip.State),
            Facts =
            [
                new(t("d.traveller"), plan.Person.Name), new(t("d.jobtitle"), plan.Person.Job), new(t("d.unit"), plan.Person.Unit), new(t("d.destination"), plan.Place),
                new(t("d.departure"), Numbers.Moment(plan.Leaves)), new(t("d.returnplan"), Numbers.Moment(plan.Returns)), new(t("d.transport"), Choice(plan.Transport)), new(t("trv.lodging"), Choice(plan.Lodging)),
                new(t("trv.meals"), t(plan.FreeMeals ? "trv.meals.yes" : "trv.meals.no")), new(t("trv.bearer"), t("trv.bearer.text")),
            ],
            Sections =
            [
                new TextSection(t("d.task"), plan.Purpose),
                TableSection.Of(t("d.approvedcosts"), [new(t("d.description")), new(t("d.condition"), 300)],
                    [[t("d.perdiem"), string.Format(t("trv.perday"), Written.Money(travel.Rules.PerDiem))], [t("trv.othercosts"), string.Format(t("trv.byreceipt"), Written.Money(plan.Estimate))], [t("trv.reduction"), t(plan.FreeMeals ? "trv.reduction.yes" : "trv.reduction.no")]]),
            ],
            Main = new(t("d.advancetopay"), Written.Money(plan.Advance)),
            Remark = t("d.travel.note"),
            Signatures = [t("d.proposed"), t("d.approved"), t("d.traveller")],
        };
    }

    private SampleDocument TripCosts(BusinessTrip trip)
    {
        var done = trip.Settlement!;
        var time = done.Came - done.Left;
        var hours = Numbers.Quantity(Math.Round((decimal)time.TotalHours, 2));
        var due = travel.ToPay(trip);
        return new("travelcosts", t("grp.travel"), t("d.travelcosts"), Internal: true)
        {
            Subtitle = $"{trip.Number}, {Written.Date(done.Date)}",
            Mark = trip.State switch { TravelState.Closed => "", TravelState.Approved => t("trv.correcting"), _ => t("trv.TravelState." + trip.State) },
            Facts = [new(t("d.traveller"), trip.Person.Name), new(t("d.departure"), Numbers.Moment(done.Left)), new(t("d.arrival"), Numbers.Moment(done.Came)), new(t("d.hours"), hours)],
            Sections =
            [
                TableSection.Of(t("d.perdiem"), [new(t("d.description")), new(t("d.hours"), 80, true), new(t("d.perdiemcount"), 100, true), new(t("d.perdiemrate"), 110, true), Value],
                    [[t("trv.home"), hours, travel.PerDiems(time).ToString("0.0", System.Globalization.CultureInfo.GetCultureInfo("sr-Latn-RS")), Written.Money(travel.Rules.PerDiem), Written.Money(travel.PerDiemAmount(done))]]),
                .. done.Costs.Count == 0 ? [] : new Section[] { TableSection.Of(t("d.costs"), [No, new(t("d.description")), new(t("d.document"), 180), Value], done.Costs.Select((c, i) => new[] { $"{i + 1}", Choice(c.Kind), c.Document, Written.Money(c.Amount) })) },
                new TextSection(t("d.tripreport"), done.Report),
            ],
            Sums = [new(t("d.costtotal"), Written.Money(travel.Total(done))), new(t("d.advancepaid"), Written.Money(trip.Plan.Advance))],
            Main = new(t(due < 0 ? "trv.giveback" : "d.topay"), Written.Money(Math.Abs(due))),
            Remark = string.Format(t("d.travelcosts.note"), travel.Rules.HalfFrom, travel.Rules.FullAfter),
            Signatures = [t("d.traveller"), t("d.calculated"), t("d.approved")],
        };
    }

    private SampleDocument VehiclePaper(VehicleOrder order) => new("vehicle", t("grp.travel"), t("d.vehicleorder"), Internal: true)
    {
        Subtitle = $"{order.Number}, {Written.Date(order.Date)}",
        Mark = order.Cancelled ? t("trv.TravelState.Cancelled") : "",
        Facts =
        [
            new(t("d.registration"), order.Vehicle.Plate), new(t("d.makemodel"), order.Vehicle.Name), new(t("d.driver"), order.Person.Name), new(t("d.basis"), order.Basis.Length > 0 ? order.Basis : "–"),
            new(t("d.kmstart"), Written.Whole(order.Drives.Count > 0 ? order.Drives[0].Start : order.Vehicle.Kilometres)), new(t("d.kmend"), order.Returned ? Written.Whole(order.Drives[^1].End) : "–"),
            new(t("d.fuel"), order.Fuel.Length > 0 ? order.Fuel : "–"), new(t("d.issueplace"), "[Mesto]"), new(t("trv.validto"), Written.Date(order.ValidTo)), new(t("d.orderissued"), order.DecidedBy),
        ],
        Sections =
        [
            new TextSection(t("d.route"), order.Where),
            .. order.Drives.Count == 0 ? [] : new Section[] { TableSection.Of(t("d.drives"), [new(t("d.date"), 60), new(t("d.route")), new(t("d.departure"), 70), new(t("d.arrived"), 70), new(t("d.kmstart"), 80, true), new(t("d.kmend"), 80, true), new("km", 60, true)],
                order.Drives.Select(d => new[] { d.Left.ToString("dd.MM.", System.Globalization.CultureInfo.InvariantCulture), d.Route, Numbers.Time(d.Left), Numbers.Time(d.Came) + (d.Came.Date == d.Left.Date ? "" : "\n" + d.Came.ToString("dd.MM.", System.Globalization.CultureInfo.InvariantCulture)), Written.Whole(d.Start), Written.Whole(d.End), Written.Whole(d.Length) }),
                ["", t("rep.total"), "", "", "", "", Written.Whole(order.Kilometres)]) },
            new TextSection(t("d.stops"), order.Drives.Any(d => d.Stops.Length > 0) ? string.Join("\n", order.Drives.Where(d => d.Stops.Length > 0).Select(d => $"{d.Route}: {d.Stops}")) : t("trv.nostops")),
            new TextSection(t("d.checkbefore"), t("d.checkbefore.text")),
        ],
        Signatures = [t("d.orderissued"), t("d.vehicletaken")],
    };
}
