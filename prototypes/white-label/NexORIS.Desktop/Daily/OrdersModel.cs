using System.Collections.ObjectModel;
using System.Windows;
using NexORIS.Demo;

namespace NexORIS.Desktop.Daily;

public enum OrderFilter { Open, Late, Delivered, All }

public sealed record OrderRow(Order Order, string Number, string Customer, string Due, string Total, string Kind, string Status)
{
    public override string ToString() => $"{Number}, {Customer}, {Due}, {Status}";
}

public sealed record OrderedItem(string Name, string Detail, string Note, Visibility NoteVisibility, string Quantity, string Amount)
{
    public override string ToString() => $"{Name}, {Quantity}, {Amount}";
}

public sealed record PaidRow(string Date, string Method, string Amount);

public sealed class OrdersModel(DailyWork daily) : Model
{
    private Order? _selected = daily.Store.Orders.Where(o => o.State != OrderState.Delivered).MinBy(o => o.Due);
    private OrderFilter _filter = OrderFilter.Open;

    private Action? _giveBack;

    /// <summary>The order that is being written; null while the list is shown.</summary>
    public OrderDraft? Draft { get; private set; }
    public Visibility ListVisibility => ShowWhen(Draft is null);
    public Visibility NewVisibility => ShowWhen(May("order.manage"));
    public Visibility DraftVisibility => ShowWhen(Draft is not null);

    public IReadOnlyList<Choice<OrderFilter>> Filters { get; } = [.. Enum.GetValues<OrderFilter>().Select(f => new Choice<OrderFilter>(f, daily["of." + f]))];
    public Choice<OrderFilter>? Filter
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

    public IReadOnlyList<OrderRow> Rows => [.. Found.Select(Row)];
    public OrderRow? SelectedRow
    {
        get => _selected is not null && Found.Contains(_selected) ? Row(_selected) : null;
        set
        {
            // The list reports null whenever it is filled again; that is not a choice of the person.
            if (value is null || value.Order == _selected)
                return;
            Select(value.Order);
        }
    }
    public Visibility NothingVisibility => ShowWhen(Rows.Count == 0);
    public string Summary => daily.Format("ord.sum", Rows.Count, Numbers.Money(Found.Sum(o => o.Total)));

    // The chosen order
    public Visibility DetailVisibility => ShowWhen(_selected is not null);
    public OrderRow? Detail => _selected is null ? null : Row(_selected);
    public string Taken => _selected is null ? "" : Numbers.Date(_selected.Date);
    public string Seller => _selected?.Seller ?? "";
    public string Contact => _selected is null ? "" : string.Join(", ", new[] { _selected.Contact, _selected.Address }.Where(t => t.Length > 0));
    public IReadOnlyList<OrderedItem> Lines => _selected is null ? [] : [.. _selected.Lines.Select(l => new OrderedItem(l.Line.Item.Name, Where(l), l.Note, ShowWhen(l.Note.Length > 0), Numbers.Quantity(l.Line.Quantity), Numbers.Money(l.Line.Total)))];
    public IReadOnlyList<PaidRow> Payments => _selected is null ? [] : [.. _selected.Payments.Select(p => new PaidRow(Numbers.Date(p.Date), daily["pm." + p.Method], Numbers.Money(p.Amount)))];
    public Visibility NoPaymentsVisibility => ShowWhen(Payments.Count == 0);
    public string Remaining => Numbers.Money(_selected?.Remaining ?? 0);
    public Visibility PayVisibility => ShowWhen(_selected?.Remaining > 0);
    public Visibility CompleteVisibility => ShowWhen(_selected?.State == OrderState.InProgress && May("order.manage"));
    public Visibility DispatchVisibility => ShowWhen(_selected?.State == OrderState.Ready && May("order.deliver"));
    public Visibility DeliverVisibility => ShowWhen(_selected?.State == OrderState.OnTheWay && May("order.deliver"));
    /// <summary>Said before anybody presses the button, because the driver should not wait for it.</summary>
    public string Owed => _selected is { Kept: true } kept && daily.Store.MissingForDelivery(kept) is > 0 and var missing
            ? daily.Format("ord.advance", Numbers.Quantity(daily.Store.PaidBeforeDelivery), Numbers.Money(missing))
        : _selected is { State: OrderState.OnTheWay } sent && Store.DueAtDelivery(sent) is > 0 and var due ? daily.Format("ord.collect", Numbers.Money(due)) : "";
    public Visibility OwedVisibility => ShowWhen(Owed.Length > 0);
    public string RemainingName => _selected is null or { Settlement: Settlement.AtDelivery } ? daily["ord.remaining"] : $"{daily["ord.remaining"]} · {(_selected.Agreement.Length > 0 ? _selected.Agreement : daily["set." + _selected.Settlement])}";
    public Notice? Problem { get; private set; }
    public Visibility ProblemVisibility => ShowWhen(Problem is not null);

    public string PayText { get; set; } = "";
    public IReadOnlyList<Choice<PaymentMethod>> Methods { get; } = daily.PaymentMethods;
    public Choice<PaymentMethod>? Method { get; set => field = value ?? field; } = daily.PaymentMethods[0];

    public void Select(Order order)
    {
        (_selected, Problem, PayText) = (order, null, "");
        Changed();
    }

    /// <summary>From another screen: the list must show the order, whatever was filtered before.</summary>
    public void Open(Order order)
    {
        if (!GiveUp())
            return;
        (Draft, _filter, Query) = (null, order.State == OrderState.Delivered ? OrderFilter.All : OrderFilter.Open, "");
        Select(order);
        daily.Open("orders");
    }

    public void PayAll()
    {
        PayText = Remaining;
        Changed();
    }

    public void Pay() => Do(order =>
    {
        daily.Store.Pay(order, Method!.Value, Numbers.Parse(PayText, 2) ?? throw new RefusedException("payment"));
        PayText = "";
        daily.Notify("Success", daily.Format("ord.paid", order.Number));
    });

    public void Complete() => Do(order =>
    {
        daily.Store.Complete(order);
        daily.Notify("Success", daily.Format("ord.completed", order.Number, daily.Store.Warehouse.Name));
    });

    public void Dispatch() => Do(order =>
    {
        // Without the advance there is nothing to decide, so the store refuses before anybody is asked.
        var missing = daily.Store.MissingForDelivery(order) > 0 ? [] : daily.Store.Missing(order);
        if (missing.Count > 0 && !daily.Ask(new(daily["ord.missing"], daily.Format("ord.missing.t", string.Join(", ", missing.Select(i => i.Name))), daily["ord.dispatch"], daily["cancel"])))
            return;
        daily.Store.Dispatch(order);
        daily.Notify("Success", daily.Format("ord.dispatched", order.Number));
    });

    public void Deliver() => Do(order =>
    {
        daily.Store.Deliver(order);
        daily.Notify("Success", daily.Format("ord.delivered", order.Number));
    });

    /// <param name="giveBack">Returns the goods to the basket that they came from.</param>
    public void Start(IReadOnlyList<Line> lines, Action? giveBack = null)
    {
        _giveBack = giveBack;
        Draft = new(daily, lines, order =>
        {
            (Draft, _filter, Query) = (null, OrderFilter.Open, "");
            Select(order);
            daily.Refresh();
            daily.Notify("Success", daily.Format("ord.saved", order.Number));
        });
        Changed();
    }

    /// <returns>False when the person goes on writing the order.</returns>
    public bool GiveUp()
    {
        if (Draft is null)
            return true;
        // A basket that is in use for the next customer must not get the goods of this one.
        var giveBack = daily.Sale.HasLines ? null : _giveBack;
        var loses = Draft.Touched || _giveBack is not null && giveBack is null;
        if (loses && !daily.Ask(new(daily["draft.leave"], daily[giveBack is null ? "draft.leave.all" : "draft.leave.t"], daily["draft.leave.go"], daily["draft.stay"])))
            return false;
        Draft = null;
        giveBack?.Invoke();
        Changed();
        return true;
    }

    private bool May(string permission) => daily.Store.May(permission);

    private void Do(Action<Order> action)
    {
        Problem = null;
        try
        {
            action(_selected!);
        }
        catch (RefusedException e)
        {
            Problem = daily.Refusal(e);
        }
        daily.Refresh();
    }

    private IEnumerable<Order> Found => daily.Store.Orders.Where(o => _filter switch
    {
        OrderFilter.Open => o.State != OrderState.Delivered || o.Remaining > 0, // A debt keeps the order open.
        OrderFilter.Late => o.Late(daily.Store.Today),
        OrderFilter.Delivered => o.State == OrderState.Delivered,
        _ => true,
    } && (o.Number + " " + o.Customer).Contains(Query.Trim(), StringComparison.CurrentCultureIgnoreCase)).OrderBy(o => o.Due);

    private void SelectFirst()
    {
        // With nothing found, no order may stay open on the right: its buttons would act on it.
        if (_selected is null || !Found.Contains(_selected))
            (_selected, Problem, PayText) = (Found.FirstOrDefault(), null, "");
        Changed();
    }

    private OrderRow Row(Order o)
    {
        if (daily.Store.Endangered(o))
            return new(o, o.Number, o.Customer, Numbers.Date(o.Due), Numbers.Money(o.Total), "Danger", daily["os.Endangered"]);
        if (o is { State: OrderState.Delivered, Remaining: > 0 })
            return new(o, o.Number, o.Customer, Numbers.Date(o.Due), Numbers.Money(o.Total), "Warning", daily["os.DeliveredOwing"]);
        // A late order still says whether it can be delivered at once.
        var (kind, status) = o.Late(daily.Store.Today) ? ("Warning", "os.Late" + o.State) : (o.State is OrderState.InProgress or OrderState.OnTheWay ? "Neutral" : "Success", "os." + o.State);
        return new(o, o.Number, o.Customer, Numbers.Date(o.Due), Numbers.Money(o.Total), kind, daily[status]);
    }

    private string Where(OrderLine line)
    {
        var place = line.Line.Item.Service ? daily["src.service"]
            : !_selected!.Kept ? daily.Format("src.taken", line.Source!.Name)
            : line.Source is { } source ? daily.Format(daily.Store.Stock(line.Line.Item, source).Available < 0 ? "src.endangered" : "src.reserved", source.Name)
            : daily[line.Line.Item.Produced ? "src.made" : "src.bought"];
        return line.Line.Discount > 0 ? $"{place} · {daily["line.discount"]} {Numbers.Quantity(line.Line.Discount)}%" : place;
    }
}

public sealed class DraftLine : Model
{
    private readonly DailyWork _daily;
    private readonly Action _changed;
    private readonly decimal _discount;

    public DraftLine(DailyWork daily, Line line, Action changed)
    {
        (_daily, _changed, _discount, Item) = (daily, changed, line.Discount, line.Item);
        Quantity = Numbers.Quantity(line.Quantity);
    }

    public Item Item { get; }
    public string Name => Item.Name;
    public string Detail => _discount > 0 ? $"{Item.Code} · {Numbers.Money(Item.Price)} · {_daily["line.discount"]} {Numbers.Quantity(_discount)}%" : $"{Item.Code} · {Numbers.Money(Item.Price)}";
    public string QuantityName => $"{_daily["line.quantity"]}, {Name}";
    public string NoteName => $"{_daily["draft.note"]}, {Name}";
    public string SourceName => $"{_daily["draft.source"]}, {Name}";
    public string RemoveName => $"{_daily["line.remove"]}, {Name}";
    public Visibility GoodsVisibility => ShowWhen(!Item.Service);
    public string Note { get; set; } = "";
    public Line? Line => Numbers.Parse(Quantity, 0) is { } quantity and > 0 ? new(Item, quantity, _discount) : null;
    public string Amount => Line is { } line ? Numbers.Money((line with { Discount = Math.Max(line.Discount, Quantitative) }).Total) : "";
    /// <summary>Percent for the quantity of the whole order.</summary>
    internal decimal Quantitative { get; set; }
    public Visibility WrongVisibility => ShowWhen(Line is null);

    public string Quantity
    {
        get;
        set
        {
            field = value;
            Offer();
            _changed();
        }
    } = "";

    /// <summary>Places with enough free goods, and always the choice to make or buy them for this order.</summary>
    public IReadOnlyList<Choice<Location?>> Sources { get; private set; } = [];
    public Choice<Location?>? Source
    {
        get;
        set
        {
            // The list reports null whenever it is filled again; that is not a choice of the person.
            if (value is null || value == field)
                return;
            (field, _wanted, Chosen) = (value, value.Value, true);
            Changed();
        }
    }
    private Location? _wanted;
    /// <summary>The person chose the place; it comes back when a corrected quantity allows it again.</summary>
    public bool Chosen { get; private set; }
    public Visibility MovedVisibility => ShowWhen(Chosen && Source?.Value != _wanted);

    /// <summary>Also after a sale, which can take goods that were free a moment ago.</summary>
    internal void Offer()
    {
        var store = _daily.Store;
        Choice<Location?> toOrder = new(null, _daily[Item.Produced ? "src.make" : "src.buy"]);
        IReadOnlyList<Choice<Location?>> offer = Item.Service ? [] : [.. from place in store.Locations let free = store.Stock(Item, place).Available
            where free >= (Line?.Quantity ?? 1) select new Choice<Location?>(place, $"{place.Code}: {Numbers.Quantity(free)}"), toOrder];
        if (!offer.SequenceEqual(Sources))
            Sources = offer;
        if (Item.Service)
            return;
        var (wanted, chosen) = (_wanted, Chosen);
        Source = (chosen ? offer.FirstOrDefault(s => s.Value == wanted) : null)
            ?? (Item.ToOrder ? toOrder : offer.FirstOrDefault(s => s.Value == store.Shop) ?? offer.FirstOrDefault(s => s.Value == store.Warehouse) ?? offer[0]);
        (_wanted, Chosen) = (wanted, chosen); // This was the program and not the person.
    }
}

/// <summary>A new order.</summary>
public sealed class OrderDraft : Model
{
    private readonly DailyWork _daily;
    private readonly Action<Order> _saved;
    private readonly string _start;

    public OrderDraft(DailyWork daily, IReadOnlyList<Line> lines, Action<Order> saved)
    {
        (_daily, _saved, Methods) = (daily, saved, daily.PaymentMethods);
        Method = Methods[0];
        Settlements = [.. Enum.GetValues<Settlement>().Select(v => new Choice<Settlement>(v, daily["set." + v]))];
        Settlement = Settlements[0];
        Search = new(daily, Add);
        Gate = new(daily, () => Readable);
        foreach (var line in lines)
            Lines.Add(new(daily, line, Edited));
        Edited();
        _start = Content;
    }

    public ItemSearch Search { get; }
    public DiscountGate Gate { get; }
    public ObservableCollection<DraftLine> Lines { get; } = [];
    public string Customer { get; set => Set(ref field, value); } = "";
    public string Contact { get; set => Set(ref field, value); } = "";
    public string Address { get; set => Set(ref field, value); } = "";
    public string Days { get; set => Set(ref field, value); } = "21";
    public string Advance { get; set => Set(ref field, value); } = "";
    public IReadOnlyList<Choice<PaymentMethod>> Methods { get; }
    public Choice<PaymentMethod>? Method { get; set => field = value ?? field; }
    public Notice? Problem { get; private set; }
    /// <summary>The code of the last refusal, so that the view can put the cursor into the field.</summary>
    public string ProblemCode { get; private set; } = "";
    public Visibility ProblemVisibility => ShowWhen(Problem is not null);
    public Visibility EmptyVisibility => ShowWhen(Lines.Count == 0);
    /// <summary>Something was typed that closing would lose.</summary>
    public bool Touched => Content != _start || Settlement != Settlements[0] || Lines.Any(l => l.Chosen);
    private string Content => string.Join('\n', new[] { Customer, Contact, Address, Days, Advance, Agreement }.Concat(Lines.SelectMany(l => new[] { l.Item.Code, l.Quantity, l.Note })).Select(t => t.Trim()));

    private IReadOnlyList<Line> Readable => [.. Lines.Select(l => l.Line).OfType<Line>()];
    private decimal Sum => _daily.Store.Priced(Readable).Sum(l => l.Total);
    public string Quantitative => _daily.Quantitative(Readable);
    public Visibility QuantitativeVisibility => ShowWhen(Quantitative.Length > 0);
    public IReadOnlyList<Choice<Settlement>> Settlements { get; }
    public Choice<Settlement>? Settlement
    {
        get;
        set
        {
            field = value ?? field;
            Changed();
        }
    }
    /// <summary>What was agreed, when it is none of the usual ways.</summary>
    public string Agreement { get; set => Set(ref field, value); } = "";
    public Visibility AgreementVisibility => ShowWhen(Settlement?.Value == Demo.Settlement.Other);
    private decimal? Paid => Advance.Trim().Length == 0 ? 0 : Numbers.Parse(Advance, 2);
    private int? Time => Numbers.Parse(Days, 0) is { } days and <= 365 ? (int)days : null;
    public string Due => Time is { } days ? _daily.Format("draft.due", Numbers.Date(_daily.Store.Today.AddDays(days))) : _daily["draft.nodue"];
    public string Total => Numbers.Money(Sum);
    public string Remaining => Numbers.Money(Math.Max(0, Sum - (Paid ?? 0)));

    public string Least => _daily.Format("draft.least", Numbers.Quantity(_daily.Store.PaidBeforeDelivery), Numbers.Money(Math.Round(Sum * _daily.Store.PaidBeforeDelivery / 100, 2, MidpointRounding.ToPositiveInfinity)));

    public void Remove(DraftLine line)
    {
        Lines.Remove(line);
        Edited();
    }

    public void Save()
    {
        try
        {
            if (Lines.Any(l => l.Line is null))
                throw new RefusedException("line");
            var store = _daily.Store;
            var advance = Paid ?? throw new RefusedException("payment");
            _saved(store.PlaceOrder(Customer, Contact, Address, Time ?? throw new RefusedException("days"), [.. Lines.Select(l => new OrderLine(l.Line!, l.Note.Trim(), l.Source?.Value))],
                advance == 0 ? null : new(store.Today, Method!.Value, advance), settlement: Settlement!.Value, agreement: Agreement));
        }
        catch (RefusedException e)
        {
            (Problem, ProblemCode) = (_daily.Refusal(e), e.Code);
            Changed();
        }
    }

    internal void Refresh()
    {
        foreach (var line in Lines)
            line.Offer();
        Edited();
    }

    private void Add(Item item)
    {
        Lines.Add(new(_daily, new(item, 1), Edited));
        Edited();
    }

    private void Set(ref string field, string value)
    {
        field = value;
        Edited();
    }

    private void Edited()
    {
        (Problem, ProblemCode) = (null, "");
        var percent = _daily.Store.QuantityPercent(Readable);
        foreach (var line in Lines)
        {
            line.Quantitative = line.Item.Service ? 0 : percent;
            line.Changed();
        }
        Gate.Changed();
        Changed();
    }
}
