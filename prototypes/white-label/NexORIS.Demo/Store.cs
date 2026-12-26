using System.Globalization;

namespace NexORIS.Demo;

/// <summary>
/// The company of the demo, in memory only: closing the program forgets everything. No database, till or fiscal device.
/// Every quantity on every screen comes from the same list of movements and the same open orders.
/// </summary>
public sealed class Store
{
    private readonly List<Movement> _movements = [];
    private readonly List<Order> _orders = [];
    private int _receipt = 830, _order = 411;

    public DateOnly Today { get; internal set; }
    public IReadOnlyList<Location> Locations { get; init; } = [];
    public IReadOnlyList<Item> Items { get; init; } = [];
    /// <summary>Percent. A country rule, so it belongs to the data of the company and not to this code.</summary>
    public required decimal VatRate { get; init; }
    /// <summary>The shop in which the demo user works.</summary>
    public required Location Shop { get; init; }
    /// <summary>Goods made or bought for an order arrive here.</summary>
    public required Location Warehouse { get; init; }
    public required string Seller { get; init; }
    public TravelDesk Travel { get; internal set; } = null!;
    /// <summary>Newest first.</summary>
    public IReadOnlyList<Order> Orders => [.. _orders.AsEnumerable().Reverse()];

    public decimal VatIn(decimal total) => Math.Round(total * VatRate / (100 + VatRate), 2, MidpointRounding.AwayFromZero);

    /// <summary>By the start of the code, or by any part of the name, also when it is typed without diacritics.</summary>
    public IReadOnlyList<Item> Find(string query)
    {
        var words = Plain(query).Split(' ', StringSplitOptions.RemoveEmptyEntries);
        return words.Length == 0 ? [] : [.. Items.Where(i => words.All(w => i.Code.StartsWith(w, StringComparison.Ordinal) || Plain(i.Name).Contains(w, StringComparison.Ordinal)))];
    }

    private static string Plain(string text) => string.Concat(text.ToLowerInvariant().Replace("đ", "dj").Normalize(System.Text.NormalizationForm.FormD)
        .Where(c => CharUnicodeInfo.GetUnicodeCategory(c) != UnicodeCategory.NonSpacingMark));

    public Stock Stock(Item item, Location location) => new(
        _movements.Where(m => m.Item == item && m.Location == location).Sum(m => m.Quantity),
        Reservations(item).Where(r => r.Line.Source == location).Sum(r => r.Line.Line.Quantity));

    public Stock Stock(Item item) => Locations.Select(l => Stock(item, l)).Aggregate(new Stock(0, 0), (a, b) => new(a.OnHand + b.OnHand, a.Reserved + b.Reserved));

    public IEnumerable<(Order Order, OrderLine Line)> Reservations(Item item) =>
        from order in _orders where order.State != OrderState.Delivered from line in order.Lines where line.Line.Item == item && line.Source is not null select (order, line);

    /// <summary>Oldest first. A transfer inside the company cancels itself out when no location is chosen.</summary>
    public IReadOnlyList<LedgerRow> Ledger(Item item, Location? location)
    {
        var balance = 0m;
        return [.. _movements.Where(m => m.Item == item && (location is null || m.Location == location)).OrderBy(m => m.Date).Select(m => new LedgerRow(m, balance += m.Quantity))];
    }

    /// <summary>Goods that the shop does not have free for these lines. ACIS does not forbid negative stock (BR-INV-003), so this is a warning and not a refusal.</summary>
    public IReadOnlyList<Item> Shortages(IEnumerable<Line> lines) =>
        [.. lines.Where(l => !l.Item.Service).GroupBy(l => l.Item).Where(g => g.Sum(l => l.Quantity) > Stock(g.Key, Shop).Available).Select(g => g.Key)];

    /// <summary>A sale took goods that were kept, so somebody who has a reservation there will not get them.</summary>
    public bool Endangered(Order order) => order.State != OrderState.Delivered && Together(order.Lines).Any(g => Stock(g.Item, g.Source).Available < 0);

    /// <summary>Goods of the order that are not in the place that kept them; to deliver now would make the stock negative.</summary>
    public IReadOnlyList<Item> Missing(Order order) => [.. Together(order.Lines).Where(g => g.Quantity > Stock(g.Item, g.Source).OnHand).Select(g => g.Item)];

    private static IEnumerable<(Item Item, Location Source, decimal Quantity)> Together(IEnumerable<OrderLine> lines) =>
        lines.Where(l => l.Source is not null).GroupBy(l => (l.Line.Item, Source: l.Source!)).Select(g => (g.Key.Item, g.Key.Source, g.Sum(l => l.Line.Quantity)));

    /// <summary>The customer pays and takes the goods from this shop.</summary>
    public Receipt Sell(IReadOnlyList<Line> lines, IReadOnlyDictionary<PaymentMethod, decimal> payments)
    {
        Check(lines);
        var (total, paid) = (lines.Sum(l => l.Total), payments.Values.Sum());
        if (paid < total)
            throw new RefusedException("unpaid");
        if (paid - payments.GetValueOrDefault(PaymentMethod.Cash) > total)
            throw new RefusedException("change"); // Only cash can be given back.
        var number = $"MP-{++_receipt:0000}/{Today:yy}";
        TakeOut(lines.Select(l => (l, Shop)), number);
        return new(number, total, paid - total);
    }

    /// <param name="days">Delivery time in days.</param>
    public Order PlaceOrder(string customer, string contact, string address, int days, IReadOnlyList<OrderLine> lines, Payment? advance = null, string? seller = null)
    {
        Check([.. lines.Select(l => l.Line)]);
        if (string.IsNullOrWhiteSpace(customer))
            throw new RefusedException("customer");
        if (days is < 0 or > 365)
            throw new RefusedException("days");
        if (advance is not null && (advance.Amount <= 0 || advance.Amount > lines.Sum(l => l.Line.Total)))
            throw new RefusedException("payment");
        // Two lines can ask for the same goods, so they are added up first.
        if (Together(lines).FirstOrDefault(g => g.Quantity > Stock(g.Item, g.Source).Available) is { Item: not null } missing)
            throw new RefusedException("reserve", $"{missing.Item.Name}, {missing.Source.Code}");
        var order = new Order($"NK-{++_order:0000}/{Today:yy}", Today, Today.AddDays(days), customer.Trim(), contact.Trim(), address.Trim(), seller ?? Seller, lines)
        {
            State = lines.All(l => l.Source is not null || l.Line.Item.Service) ? OrderState.Ready : OrderState.InProgress,
            Payments = advance is null ? [] : [advance],
        };
        _orders.Add(order);
        return order;
    }

    public void Pay(Order order, PaymentMethod method, decimal amount)
    {
        if (amount <= 0 || amount > order.Remaining)
            throw new RefusedException("payment");
        order.Payments = [.. order.Payments, new(Today, method, amount)];
    }

    /// <summary>What was made or bought for the order enters the warehouse and is reserved there.</summary>
    public void Complete(Order order)
    {
        if (order.State != OrderState.InProgress)
            throw new RefusedException("state");
        foreach (var line in order.Lines.Where(l => l.Source is null && !l.Line.Item.Service))
            Move(line.Line.Item, Warehouse, line.Line.Item.Produced ? MovementKind.Production : MovementKind.Purchase, order.Number, line.Line.Quantity);
        order.Lines = [.. order.Lines.Select(l => l.Line.Item.Service ? l : l with { Source = l.Source ?? Warehouse })];
        order.State = OrderState.Ready;
    }

    public void Deliver(Order order)
    {
        if (order.State != OrderState.Ready)
            throw new RefusedException("state");
        TakeOut(order.Lines.Where(l => l.Source is not null).Select(l => (l.Line, l.Source!)), order.Number);
        order.State = OrderState.Delivered;
        order.Delivered = Today;
    }

    internal void Move(Item item, Location location, MovementKind kind, string document, decimal quantity) => _movements.Add(new(Today, item, location, kind, document, quantity));

    private void TakeOut(IEnumerable<(Line Line, Location From)> lines, string document)
    {
        foreach (var (line, from) in lines.Where(l => !l.Line.Item.Service))
            Move(line.Item, from, MovementKind.Sale, document, -line.Quantity);
    }

    private static void Check(IReadOnlyList<Line> lines)
    {
        if (lines.Count == 0)
            throw new RefusedException("empty");
        if (lines.Any(l => l.Quantity <= 0 || l.Discount is < 0 or > 100))
            throw new RefusedException("line");
    }
}
