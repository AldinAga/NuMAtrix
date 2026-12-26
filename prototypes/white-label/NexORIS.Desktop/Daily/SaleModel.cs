using System.Collections.ObjectModel;
using System.Windows;
using NexORIS.Demo;

namespace NexORIS.Desktop.Daily;

/// <summary>A line of the basket. It keeps what the person typed, also while it is not a number yet.</summary>
public sealed class SaleLine(DailyWork daily, Item item, Action changed) : Model
{
    public Item Item => item;
    public string Name => item.Name;
    public string Detail => $"{item.Code} · {Numbers.Money(item.Price)}";
    public string Quantity { get; set => Set(ref field, value); } = "1";
    public string Discount { get; set => Set(ref field, value); } = "";
    public string QuantityName => $"{daily["line.quantity"]}, {item.Name}";
    public string DiscountName => $"{daily["line.discount"]}, {item.Name}";
    public string RemoveName => $"{daily["line.remove"]}, {item.Name}";

    /// <summary>Null while the quantity or the discount cannot be read.</summary>
    public Line? Line => Numbers.Parse(Quantity, 0) is { } quantity and > 0 && (Discount.Trim().Length == 0 ? 0 : Numbers.Parse(Discount, 2)) is { } discount and <= 100
        ? new(item, quantity, discount) : null;
    public string Amount => Line is { } line ? Numbers.Money((line with { Discount = Math.Max(line.Discount, Quantitative) }).Total) : "";
    /// <summary>Percent for the quantity of the whole basket.</summary>
    internal decimal Quantitative { get; set; }
    /// <summary>Set by the basket, which knows whether another line takes the same goods.</summary>
    internal bool Short { get; set; }
    public Notice? Remark => Line is null ? new("Danger", daily["line.wrong"])
        : Short ? new("Warning", daily.Format("line.short", daily.Store.Shop.Code, Numbers.Quantity(Math.Max(0, daily.Store.Stock(item, daily.Store.Shop).Available)))) : null;
    public Visibility RemarkVisibility => ShowWhen(Remark is not null);

    private void Set(ref string field, string value)
    {
        field = value;
        changed();
    }
}

public sealed class PaymentRow(PaymentMethod method, string name, string fill, Action changed) : Model
{
    public PaymentMethod Method => method;
    public string Name => name;
    public string FillName => $"{fill}, {name}";
    public string Text
    {
        get;
        set
        {
            field = value;
            changed();
        }
    } = "";
    /// <summary>Null when it cannot be read; an empty field is zero.</summary>
    public decimal? Amount => Text.Trim().Length == 0 ? 0 : Numbers.Parse(Text, 2);
}

/// <summary>The basket of the shop. It ends as a sale, when the customer takes the goods, or as an order.</summary>
public sealed class SaleModel : Model
{
    private readonly DailyWork _daily;

    public SaleModel(DailyWork daily)
    {
        _daily = daily;
        Search = new(daily, Add);
        Gate = new(daily, () => Readable);
        Payments = [.. daily.PaymentMethods.Select(m => new PaymentRow(m.Value, m.Text, daily["pay.all"], Edited))];
    }

    public ItemSearch Search { get; }
    public DiscountGate Gate { get; }
    public ObservableCollection<SaleLine> Lines { get; } = [];
    public IReadOnlyList<PaymentRow> Payments { get; }
    public Notice? Problem { get; private set; }
    /// <summary>The code of the last refusal, so that the view can put the cursor into the field.</summary>
    public string ProblemCode { get; private set; } = "";
    /// <summary>Stays until the next basket: the change must not disappear while the cashier counts it.</summary>
    public Receipt? Last { get; private set; }

    public string Place => $"{_daily.Store.Shop.Name} · {_daily.Store.Seller}";
    public Visibility EmptyVisibility => ShowWhen(Lines.Count == 0);
    public Visibility LinesVisibility => ShowWhen(Lines.Count > 0);
    public Visibility ProblemVisibility => ShowWhen(Problem is not null);
    public Visibility LastVisibility => ShowWhen(Last is not null);
    public string LastTitle => Last is null ? "" : _daily.Format("sale.done", Last.Number);
    public string LastChange => Last is null ? "" : _daily.Format("sale.change", Numbers.Money(Last.Change));
    public bool HasLines => Lines.Count > 0;
    public Visibility OrderVisibility => ShowWhen(_daily.Store.May("order.manage"));

    private IReadOnlyList<Line> Readable => [.. Lines.Select(l => l.Line).OfType<Line>()];
    private decimal Sum => _daily.Store.Priced(Readable).Sum(l => l.Total);
    public string Quantitative => _daily.Quantitative(Readable);
    public Visibility QuantitativeVisibility => ShowWhen(Quantitative.Length > 0);
    private decimal NotCash => Payments.Where(p => p.Method != PaymentMethod.Cash).Sum(p => p.Amount ?? 0);
    private decimal Paid => Payments.Sum(p => p.Amount ?? 0);
    public string Total => Numbers.Money(Sum);
    public string Tax => Numbers.Money(_daily.Store.VatIn(Sum));
    public string RestName => _daily[Paid <= Sum ? "sale.rest" : NotCash > Sum ? "sale.over" : "sale.back"];
    public string Rest => Numbers.Money(Math.Abs(Sum - Paid));

    public void Add(Item item)
    {
        Last = null;
        if (Lines.FirstOrDefault(l => l.Item == item) is { Line: { } line } same)
            same.Quantity = Numbers.Quantity(line.Quantity + 1);
        else
            Lines.Add(new(_daily, item, Edited));
        Edited();
    }

    public void Remove(SaleLine line)
    {
        Lines.Remove(line);
        Edited();
    }

    public void Clear()
    {
        if (Lines.Count > 0 && _daily.Ask(new(_daily["sale.clear"], _daily["sale.clear.t"], _daily["sale.clear"], _daily["cancel"])))
            Empty();
    }

    /// <summary>Puts what is still open on one way of paying.</summary>
    public void Fill(PaymentRow row)
    {
        var open = Sum - Paid + (row.Amount ?? 0);
        row.Text = open > 0 ? Numbers.Money(open) : "";
        row.Changed();
    }

    public void Pay()
    {
        if (Typed() is not { } lines)
            return;
        if (Payments.Any(p => p.Amount is null))
        {
            Refuse(new("amount"));
            return;
        }
        var shortages = _daily.Store.Shortages(lines);
        if (shortages.Count > 0 && Paid >= Sum && NotCash <= Sum && !_daily.Ask(new(_daily["sale.short"], _daily.Format("sale.short.t", _daily.Store.Shop.Name, string.Join(", ", shortages.Select(i => i.Name))), _daily["sale.short.go"], _daily["cancel"])))
            return;
        try
        {
            var receipt = _daily.Store.Sell(lines, Payments.ToDictionary(p => p.Method, p => p.Amount!.Value));
            Empty();
            Last = receipt;
            _daily.Refresh();
        }
        catch (RefusedException e)
        {
            Refuse(e);
        }
    }

    /// <summary>The goods move into the order, so they cannot be sold as well. Giving up the order brings them back.</summary>
    public void Order()
    {
        if (Typed() is not { } lines)
            return;
        // Checked before the basket is emptied: on the page of orders this person could not reach the goods again.
        if (!_daily.Store.May("order.manage"))
        {
            Refuse(new("permission"));
            return;
        }
        _daily.Open("orders");
        if (_daily.Orders.Draft is not null)
        {
            _daily.Notify("Warning", _daily["draft.first"]);
            return;
        }
        IReadOnlyList<SaleLine> moved = [.. Lines];
        IReadOnlyList<string> typed = [.. Payments.Select(p => p.Text)];
        Empty();
        _daily.Orders.Start(lines, () => Return(moved, typed));
    }

    private void Return(IReadOnlyList<SaleLine> moved, IReadOnlyList<string> typed)
    {
        Last = null; // The change of another customer must not stand over this basket.
        foreach (var line in moved)
            Lines.Add(line);
        foreach (var (payment, text) in Payments.Zip(typed))
        {
            payment.Text = text;
            payment.Changed();
        }
        Edited();
    }

    private IReadOnlyList<Line>? Typed()
    {
        if (Lines.Count > 0 && Lines.All(l => l.Line is not null))
            return [.. Lines.Select(l => l.Line!)];
        Refuse(new(Lines.Count == 0 ? "empty" : "line"));
        return null;
    }

    private void Refuse(RefusedException e)
    {
        (Problem, ProblemCode) = (_daily.Refusal(e), e.Code);
        Changed();
    }

    private void Empty()
    {
        Lines.Clear();
        foreach (var payment in Payments)
        {
            payment.Text = "";
            payment.Changed();
        }
        Edited();
    }

    private void Edited()
    {
        (Problem, ProblemCode) = (null, "");
        Refresh();
    }

    /// <summary>What is free changes with every sale and order.</summary>
    internal void Refresh()
    {
        var shortages = _daily.Store.Shortages(Readable);
        var percent = _daily.Store.QuantityPercent(Readable);
        foreach (var line in Lines)
        {
            (line.Short, line.Quantitative) = (shortages.Contains(line.Item), line.Item.Service ? 0 : percent);
            line.Changed();
        }
        Gate.Changed();
        Changed();
    }
}
