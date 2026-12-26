using System.Windows;
using NexORIS.Demo;

namespace NexORIS.Desktop.Daily;

public enum StockFigure { Available, OnHand, Reserved }

/// <param name="Cells">One quantity per location, in the order of the locations.</param>
public sealed record StockRow(Item Item, IReadOnlyList<string> Cells, string Sum, string Kind, string Status)
{
    public string Code => Item.Code;
    public string Name => Item.Name;
    public Visibility StatusVisibility => Status.Length > 0 ? Visibility.Visible : Visibility.Collapsed;
    public bool Equals(StockRow? other) => other?.Item == Item;
    public override int GetHashCode() => Item.GetHashCode();
    public override string ToString() => $"{Code} {Name}, {Sum} {Status}";
}

/// <summary>Every item in every location.</summary>
public sealed class StockModel(DailyWork daily) : Model
{
    private Item? _selected;

    public IReadOnlyList<Location> Locations => daily.Store.Locations;
    public string LocationNames => string.Join(" · ", Locations.Select(l => $"{l.Code} {l.Name}"));
    public string Query { get; set { field = value; Changed(); } } = "";
    public bool OnlyLow { get; set { field = value; Changed(); } }
    public IReadOnlyList<Choice<StockFigure>> Figures { get; } = [.. Enum.GetValues<StockFigure>().Select(f => new Choice<StockFigure>(f, daily["sf." + f]))];
    public Choice<StockFigure>? Figure
    {
        get => field ?? Figures[0];
        set
        {
            field = value ?? field;
            Changed();
        }
    }

    public IReadOnlyList<StockRow> Rows => [.. (Query.Trim().Length == 0 ? daily.Store.Items : daily.Store.Find(Query)).Where(i => !i.Service).Select(Row).Where(r => !OnlyLow || r.Status.Length > 0)];
    public Visibility NothingVisibility => ShowWhen(Rows.Count == 0);
    public StockRow? SelectedRow
    {
        get => _selected is null ? null : Rows.FirstOrDefault(r => r.Item == _selected);
        set
        {
            if (value is null || value.Item == _selected)
                return;
            _selected = value.Item;
            Changed();
        }
    }
    public bool HasSelection => SelectedRow is not null;

    public void OpenCard()
    {
        if (SelectedRow is { } row)
            daily.OpenCard(row.Item);
    }

    public Visibility SellVisibility => ShowWhen(daily.Store.May("sale.create"));

    public void Sell()
    {
        if (SelectedRow is not { } row)
            return;
        daily.Sale.Add(row.Item);
        daily.Open("sale");
    }

    private StockRow Row(Item item)
    {
        var free = daily.Store.Stock(item).Available;
        var (kind, status) = free <= 0 ? ("Danger", daily["ss.none"]) : free < item.Minimum ? ("Warning", daily["ss.low"]) : ("Success", "");
        return new(item, [.. Locations.Select(l => Show(daily.Store.Stock(item, l)))], Show(daily.Store.Stock(item)), kind, status);
    }

    private string Show(Stock stock) => Numbers.Quantity(Figure!.Value switch { StockFigure.OnHand => stock.OnHand, StockFigure.Reserved => stock.Reserved, _ => stock.Available });
}

public sealed record PlaceRow(string Name, string OnHand, string Reserved, string Available)
{
    public override string ToString() => $"{Name}, {Available}";
}

public sealed record MovementRow(string Date, string Kind, string Document, string Place, string In, string Out, string Balance)
{
    /// <summary>Under the kind of change when the window is too narrow for columns of their own.</summary>
    public string Details => $"{Date} · {Document} · {Place}";
    public override string ToString() => $"{Date} {Kind} {Document}, {In}{Out}";
}

public sealed record ReservationRow(Order Order, string Text)
{
    public override string ToString() => Text;
}

/// <summary>One item: where it is, for whom it is kept and how the quantity came to be.</summary>
public sealed class CardModel : Model
{
    private readonly DailyWork _daily;
    private Item _item;

    public CardModel(DailyWork daily)
    {
        _daily = daily;
        _item = daily.Store.Items.MaxBy(i => daily.Store.Ledger(i, null).Count)!; // The most to see.
        Search = new(daily, Show);
        Places = [new(null, daily["card.all"]), .. daily.Store.Locations.Select(l => new Choice<Location?>(l, l.Code))];
        Place = Places[0];
    }

    public ItemSearch Search { get; }
    public string Name => _item.Name;
    public string Facts => $"{_item.Code} · {_item.Group} · {_daily[_item.Service ? "find.service" : _item.Produced ? "card.made" : "card.bought"]}";
    public string Price => Numbers.Money(_item.Price);
    public string Cost => Numbers.Money(_item.Cost);
    public Visibility CostVisibility => ShowWhen(!_item.Service && _daily.Store.May("price.purchase.read"));
    public Visibility SellVisibility => ShowWhen(_daily.Store.May("sale.create"));
    public Visibility GoodsVisibility => ShowWhen(!_item.Service);
    public Visibility ServiceVisibility => ShowWhen(_item.Service);
    public string OnHand => Numbers.Quantity(_daily.Store.Stock(_item).OnHand);
    public string Reserved => Numbers.Quantity(_daily.Store.Stock(_item).Reserved);
    public string Available => Numbers.Quantity(_daily.Store.Stock(_item).Available);
    public string Minimum => _daily.Format("card.minimum", _item.Minimum);

    public IReadOnlyList<PlaceRow> PlaceRows => [.. from place in _daily.Store.Locations let stock = _daily.Store.Stock(_item, place)
        select new PlaceRow(place.Name, Numbers.Quantity(stock.OnHand), Numbers.Quantity(stock.Reserved), Numbers.Quantity(stock.Available))];
    public IReadOnlyList<ReservationRow> Reservations => [.. _daily.Store.Reservations(_item).Select(r =>
        new ReservationRow(r.Order, $"{r.Order.Number} · {r.Order.Customer} · {Numbers.Quantity(r.Line.Line.Quantity)} · {r.Line.Source!.Code}"))];
    public Visibility NoReservationsVisibility => ShowWhen(Reservations.Count == 0);

    public IReadOnlyList<Choice<Location?>> Places { get; }
    public Choice<Location?>? Place
    {
        get;
        set
        {
            field = value ?? field;
            Changed();
        }
    }
    /// <summary>Newest first; the balance is still counted from the oldest.</summary>
    public IReadOnlyList<MovementRow> Movements => [.. _daily.Store.Ledger(_item, Place?.Value).Reverse().Select(r => new MovementRow(Numbers.Date(r.Movement.Date), _daily["mv." + r.Movement.Kind],
        r.Movement.Document, r.Movement.Location.Code, r.Movement.Quantity > 0 ? Numbers.Quantity(r.Movement.Quantity) : "", r.Movement.Quantity < 0 ? Numbers.Quantity(-r.Movement.Quantity) : "", Numbers.Quantity(r.Balance)))];
    public Visibility NoMovementsVisibility => ShowWhen(Movements.Count == 0);

    public void Show(Item item)
    {
        (_item, Place) = (item, Places[0]);
        Changed();
    }

    public void Sell()
    {
        _daily.Sale.Add(_item);
        _daily.Open("sale");
    }

    public void Open(ReservationRow row) => _daily.Orders.Open(row.Order);
}
