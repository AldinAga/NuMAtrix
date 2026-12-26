using System.Globalization;
using NexORIS.Core;

namespace NexORIS.Demo;

/// <summary>
/// The company of the demo, in memory only: closing the program forgets everything. No database, till or fiscal device.
/// Every quantity on every screen comes from the same list of movements and the same open orders.
/// </summary>
public sealed class Store
{
    private readonly List<Movement> _movements = [];
    private readonly List<Order> _orders = [];
    private readonly List<DiscountRequest> _requests = [];
    private int _receipt = 830, _order = 411, _request = 26;

    public DateOnly Today { get; internal set; }
    public IReadOnlyList<Location> Locations { get; init; } = [];
    public IReadOnlyList<Item> Items { get; init; } = [];
    /// <summary>Percent. A country rule, so it belongs to the data of the company and not to this code.</summary>
    public required decimal VatRate { get; init; }
    /// <summary>Where people work, by their id, when it is not the first shop.</summary>
    public IReadOnlyDictionary<string, Location> Workplaces { get; init; } = new Dictionary<string, Location>();
    /// <summary>The shop in which the present user works.</summary>
    public Location Shop => Workplaces.GetValueOrDefault(UserId, Shops[0]);
    /// <summary>Goods made or bought for an order arrive here.</summary>
    public required Location Warehouse { get; init; }
    public TravelDesk Travel { get; internal set; } = null!;
    /// <summary>Percent of the order that must be paid before its goods leave. A rule of the company, so it belongs to its data.</summary>
    public required decimal PaidBeforeDelivery { get; init; }
    /// <summary>Percent that somebody with the permission may give without asking. Rules of the company, like the next one.</summary>
    public required decimal DiscountLimit { get; init; }
    /// <summary>Lowest step first.</summary>
    public IReadOnlyList<QuantityDiscount> QuantityDiscounts { get; init; } = [];
    public required IReadOnlyList<Location> Shops { get; init; }
    public required AccessBook Access { get; init; }
    /// <summary>Id of the person who works now. Every action below asks what this person may do.</summary>
    public required string UserId { get; set; }
    public UserAccount User => Access[UserId];
    public string Seller => User.Name;
    public bool May(string permission) => Access.May(UserId, permission);
    /// <summary>Newest first.</summary>
    public IReadOnlyList<DiscountRequest> Requests => [.. _requests.AsEnumerable().Reverse()];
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
        from order in _orders where order.Kept from line in order.Lines where line.Line.Item == item && line.Source is not null select (order, line);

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
    public bool Endangered(Order order) => order.Kept && Together(order.Lines).Any(g => Stock(g.Item, g.Source).Available < 0);

    /// <summary>Goods of the order that are not in the place that kept them; to deliver now would make the stock negative.</summary>
    public IReadOnlyList<Item> Missing(Order order) => [.. Together(order.Lines).Where(g => g.Quantity > Stock(g.Item, g.Source).OnHand).Select(g => g.Item)];

    private static IEnumerable<(Item Item, Location Source, decimal Quantity)> Together(IEnumerable<OrderLine> lines) =>
        lines.Where(l => l.Source is not null).GroupBy(l => (l.Line.Item, Source: l.Source!)).Select(g => (g.Key.Item, g.Key.Source, g.Sum(l => l.Line.Quantity)));

    /// <summary>The customer pays and takes the goods from this shop.</summary>
    public Receipt Sell(IReadOnlyList<Line> lines, IReadOnlyDictionary<PaymentMethod, decimal> payments)
    {
        Demand("sale.create");
        Check(lines);
        var approval = Approval(lines);
        lines = Priced(lines);
        var (total, paid) = (lines.Sum(l => l.Total), payments.Values.Sum());
        if (paid < total)
            throw new RefusedException("unpaid");
        if (paid - payments.GetValueOrDefault(PaymentMethod.Cash) > total)
            throw new RefusedException("change"); // Only cash can be given back.
        var number = $"MP-{++_receipt:0000}/{Today:yy}";
        TakeOut(lines.Select(l => (l, Shop)), number);
        Use(approval);
        return new(number, total, paid - total);
    }

    /// <param name="days">Delivery time in days.</param>
    public Order PlaceOrder(string customer, string contact, string address, int days, IReadOnlyList<OrderLine> lines, Payment? advance = null, string? seller = null, Settlement settlement = Settlement.AtDelivery, string agreement = "")
    {
        Demand("order.manage");
        Check([.. lines.Select(l => l.Line)]);
        var approval = Approval([.. lines.Select(l => l.Line)]);
        lines = [.. lines.Zip(Priced([.. lines.Select(l => l.Line)]), (l, priced) => l with { Line = priced })];
        if (string.IsNullOrWhiteSpace(customer))
            throw new RefusedException("customer");
        if (days is < 0 or > 365)
            throw new RefusedException("days");
        if (settlement == Settlement.Other && string.IsNullOrWhiteSpace(agreement))
            throw new RefusedException("agreement");
        if (advance is not null && (advance.Amount <= 0 || advance.Amount > lines.Sum(l => l.Line.Total)))
            throw new RefusedException("payment");
        // Two lines can ask for the same goods, so they are added up first.
        if (Together(lines).FirstOrDefault(g => g.Quantity > Stock(g.Item, g.Source).Available) is { Item: not null } missing)
            throw new RefusedException("reserve", $"{missing.Item.Name}, {missing.Source.Code}");
        var order = new Order($"NK-{++_order:0000}/{Today:yy}", Today, Today.AddDays(days), customer.Trim(), contact.Trim(), address.Trim(), seller ?? Seller, lines, settlement, settlement == Settlement.Other ? agreement.Trim() : "")
        {
            State = lines.All(l => l.Source is not null || l.Line.Item.Service) ? OrderState.Ready : OrderState.InProgress,
            Payments = advance is null ? [] : [advance],
        };
        _orders.Add(order);
        Use(approval);
        return order;
    }

    /// <summary>Also by the person who hands the goods over, because the rest is collected there.</summary>
    public void Pay(Order order, PaymentMethod method, decimal amount)
    {
        Demand("order.manage", "order.deliver");
        if (amount <= 0 || amount > order.Remaining)
            throw new RefusedException("payment");
        order.Payments = [.. order.Payments, new(Today, method, amount)];
    }

    /// <summary>What was made or bought for the order enters the warehouse and is reserved there.</summary>
    public void Complete(Order order)
    {
        Demand("order.manage");
        if (order.State != OrderState.InProgress)
            throw new RefusedException("state");
        foreach (var line in order.Lines.Where(l => l.Source is null && !l.Line.Item.Service))
            Move(line.Line.Item, Warehouse, line.Line.Item.Produced ? MovementKind.Production : MovementKind.Purchase, order.Number, line.Line.Quantity);
        order.Lines = [.. order.Lines.Select(l => l.Line.Item.Service ? l : l with { Source = l.Source ?? Warehouse })];
        order.State = OrderState.Ready;
    }

    /// <summary>What the customer still has to pay before the goods may leave; zero when enough is paid.</summary>
    public decimal MissingForDelivery(Order order) => Math.Max(0, Math.Round(order.Total * PaidBeforeDelivery / 100, 2, MidpointRounding.ToPositiveInfinity) - order.Paid);

    /// <summary>The goods leave us, when enough is paid.</summary>
    public void Dispatch(Order order)
    {
        Demand("order.deliver");
        if (order.State != OrderState.Ready)
            throw new RefusedException("state");
        if (MissingForDelivery(order) is > 0 and var missing)
            throw new RefusedException("advance", Numbers.Money(missing));
        TakeOut(order.Lines.Where(l => l.Source is not null).Select(l => (l.Line, l.Source!)), order.Number);
        order.State = OrderState.OnTheWay;
    }

    /// <summary>What has to be paid while the goods are handed over; zero when the contract agrees another way of paying.</summary>
    public static decimal DueAtDelivery(Order order) => order.Settlement == Settlement.AtDelivery ? order.Remaining : 0;

    /// <summary>The customer has the goods.</summary>
    public void Deliver(Order order)
    {
        Demand("order.deliver");
        if (order.State != OrderState.OnTheWay)
            throw new RefusedException("state");
        if (DueAtDelivery(order) is > 0 and var due)
            throw new RefusedException("rest", Numbers.Money(due));
        order.State = OrderState.Delivered;
        order.Delivered = Today;
    }

    /// <summary>Percent on all goods, by their value before any discount, in a shop that gives it.</summary>
    public decimal QuantityPercent(IEnumerable<Line> lines)
    {
        if (!Shop.QuantityDiscount)
            return 0;
        var value = lines.Where(l => !l.Item.Service).Sum(l => (l with { Discount = 0 }).Total);
        return QuantityDiscounts.LastOrDefault(d => value > d.Above)?.Percent ?? 0;
    }

    /// <summary>Discounts do not add up: each line keeps the higher one.</summary>
    public IReadOnlyList<Line> Priced(IReadOnlyList<Line> lines)
    {
        var percent = QuantityPercent(lines);
        return [.. lines.Select(l => l.Item.Service ? l : l with { Discount = Math.Max(l.Discount, percent) })];
    }

    /// <summary>What this person may give without asking.</summary>
    public decimal OwnDiscount => May("discount.approve") ? 100 : May("discount.give") ? DiscountLimit : 0;

    /// <summary>The discount needs an answer from somebody else. One that everybody gets for the quantity does not.</summary>
    public bool NeedsApproval(IReadOnlyList<Line> lines)
    {
        var (own, percent) = (OwnDiscount, QuantityPercent(lines));
        return lines.Any(l => l.Discount > Math.Max(own, l.Item.Service ? 0 : percent));
    }

    /// <summary>The newest request of this person for exactly this basket that was not used yet. All of it counts, because the approver saw all of it.</summary>
    public DiscountRequest? Request(IEnumerable<Line> lines)
    {
        var wanted = Sorted(lines);
        return Requests.FirstOrDefault(r => r.By == UserId && r.State != RequestState.Used && r.Lines.SequenceEqual(wanted));
    }

    /// <summary>Who can answer a request of this person now.</summary>
    public IReadOnlyList<UserAccount> Approvers => [.. Access.Users.Where(u => u.Id != UserId && Access.May(u.Id, "discount.approve"))];

    public DiscountRequest AskForDiscount(IReadOnlyList<Line> lines)
    {
        Demand("sale.create", "order.manage");
        Check(lines);
        if (!NeedsApproval(lines) || Request(lines) is { State: RequestState.Waiting or RequestState.Approved })
            throw new RefusedException("state");
        if (Approvers.Count == 0)
            throw new RefusedException("nobody");
        var request = new DiscountRequest($"UP-{++_request:0000}/{Today:yy}", Today, UserId, Sorted(lines), Priced(lines), QuantityPercent(lines));
        _requests.Add(request);
        return request;
    }

    public void Answer(DiscountRequest request, bool approve)
    {
        Demand("discount.approve");
        if (request.By == UserId)
            throw new RefusedException("own");
        if (request.State != RequestState.Waiting)
            throw new RefusedException("state");
        (request.State, request.DecidedBy) = (approve ? RequestState.Approved : RequestState.Refused, UserId);
    }

    private static IReadOnlyList<Line> Sorted(IEnumerable<Line> lines) => [.. lines.OrderBy(l => l.Item.Code, StringComparer.Ordinal).ThenBy(l => l.Quantity).ThenBy(l => l.Discount)];

    /// <summary>Null when none is needed.</summary>
    private DiscountRequest? Approval(IReadOnlyList<Line> lines) => !NeedsApproval(lines) ? null
        : Request(lines) is { State: RequestState.Approved } request ? request : throw new RefusedException("discount");

    private static void Use(DiscountRequest? approval)
    {
        if (approval is not null)
            approval.State = RequestState.Used;
    }

    /// <summary>A hidden button is not protection, so the rule stands here too.</summary>
    private void Demand(params string[] oneOf)
    {
        if (!oneOf.Any(May))
            throw new RefusedException("permission");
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
