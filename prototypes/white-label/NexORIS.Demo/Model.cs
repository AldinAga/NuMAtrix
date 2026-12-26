namespace NexORIS.Demo;

/// <param name="QuantityDiscount">The discount for quantity is given here. Which shops give it is a decision of the company.</param>
public sealed record Location(string Code, string Name, bool QuantityDiscount = false);

/// <param name="Price">Retail price with VAT.</param>
/// <param name="Cost">Purchase price or cost of production. Only some people may see it.</param>
/// <param name="Produced">Made in the own factory; otherwise bought.</param>
/// <param name="ToOrder">Usually made for one customer, so an order does not take it from stock by default.</param>
/// <param name="Minimum">Smallest quantity that should be available in the whole company.</param>
public sealed record Item(string Code, string Name, string Group, string Unit, decimal Price, decimal Cost, bool Produced = false, bool ToOrder = false, bool Service = false, int Minimum = 0);

public enum MovementKind { Opening, Purchase, Production, TransferIn, TransferOut, Sale, Return, Count }

/// <param name="Quantity">Positive into the location, negative out of it.</param>
public sealed record Movement(DateOnly Date, Item Item, Location Location, MovementKind Kind, string Document, decimal Quantity);

/// <summary>A movement and the quantity in the chosen locations after it.</summary>
public sealed record LedgerRow(Movement Movement, decimal Balance);

public sealed record Stock(decimal OnHand, decimal Reserved)
{
    public decimal Available => OnHand - Reserved;
}

/// <param name="Discount">Percent.</param>
public sealed record Line(Item Item, decimal Quantity, decimal Discount = 0)
{
    /// <summary>Demo arithmetic: one rounding, half away from zero. The rule for the real system is still open.</summary>
    public decimal Total => Math.Round(Quantity * Item.Price * (100 - Discount) / 100, 2, MidpointRounding.AwayFromZero);
}

public enum PaymentMethod { Cash, Card, Transfer }

public sealed record Payment(DateOnly Date, PaymentMethod Method, decimal Amount);

public sealed record Receipt(string Number, decimal Total, decimal Change);

public enum OrderState { InProgress, Ready, OnTheWay, Delivered }

/// <summary>How the customer pays what the advance leaves open. Agreed when the contract is made; without another agreement it is due at delivery.</summary>
public enum Settlement { AtDelivery, Cheques, Credit, Other }

/// <summary>Goods worth more than this under one contract or receipt get this discount without anybody asking.</summary>
public sealed record QuantityDiscount(decimal Above, decimal Percent);

/// <param name="Note">Fabric, side, legs and other wishes, in the seller's words.</param>
/// <param name="Source">Where the goods are reserved; null while they are being made or bought.</param>
public sealed record OrderLine(Line Line, string Note, Location? Source);

public sealed class Order(string number, DateOnly date, DateOnly due, string customer, string contact, string address, string seller, IReadOnlyList<OrderLine> lines, Settlement settlement = Settlement.AtDelivery, string agreement = "")
{
    public string Number => number;
    public DateOnly Date => date;
    public DateOnly Due => due;
    public string Customer => customer;
    public string Contact => contact;
    public string Address => address;
    public string Seller => seller;
    public Settlement Settlement => settlement;
    /// <summary>What the contract says, when it is none of the usual ways of paying.</summary>
    public string Agreement => agreement;
    /// <summary>The goods are still with us, so they are kept for this customer.</summary>
    public bool Kept => State is OrderState.InProgress or OrderState.Ready;
    public IReadOnlyList<OrderLine> Lines { get; internal set; } = lines;
    public OrderState State { get; internal set; }
    public DateOnly? Delivered { get; internal set; }
    public IReadOnlyList<Payment> Payments { get; internal set; } = [];
    public decimal Total => Lines.Sum(l => l.Line.Total);
    public decimal Paid => Payments.Sum(p => p.Amount);
    public decimal Remaining => Total - Paid;
    public bool Late(DateOnly today) => State != OrderState.Delivered && Due < today;
}

public enum RequestState { Waiting, Approved, Refused, Used }

/// <summary>A seller asks for a discount. The answer holds for exactly these goods, quantities, prices and percents, and once.</summary>
/// <param name="By">Id of the user who asks.</param>
/// <param name="Lines">The whole basket as it was typed; the answer holds only for it.</param>
/// <param name="Basket">The same basket with the percents that would be charged, so that the amounts shown are the real ones.</param>
/// <param name="QuantityPercent">Discount for quantity in the shop that asks; the approver may work in another one.</param>
public sealed class DiscountRequest(string number, DateOnly date, string by, IReadOnlyList<Line> lines, IReadOnlyList<Line> basket, decimal quantityPercent)
{
    public string Number => number;
    public DateOnly Date => date;
    public string By => by;
    public IReadOnlyList<Line> Lines => lines;
    public IReadOnlyList<Line> Basket => basket;
    public decimal QuantityPercent => quantityPercent;
    public RequestState State { get; internal set; }
    /// <summary>Id of the user who answered.</summary>
    public string? DecidedBy { get; internal set; }
}

/// <summary>The demo refuses an action. The code names the text that explains it.</summary>
public sealed class RefusedException(string code, string about = "") : Exception(code)
{
    public string Code => Message;
    /// <summary>The item, place or amount that the refusal is about.</summary>
    public string About => about;
}
