namespace NexORIS.Reports;

/// <param name="Price">Retail price with VAT, after the discount.</param>
/// <param name="Value">The stored value of the line. It is never recalculated as quantity times price: with some settings ACIS rounds the two separately (BR-PRC-054).</param>
public sealed record SaleLine(string Code, string Name, string Note, string Supplier, decimal Quantity, decimal Price, decimal Value);

/// <param name="TermDays">The agreed term. The planned delivery date is entered separately and may differ from it.</param>
public sealed record Contract(string Number, string Buyer, string Seller, int TermDays, DateOnly Delivery, bool Cancelled, IReadOnlyList<SaleLine> Lines);

/// <param name="Rate">Name of the rate, for example "20%".</param>
/// <param name="Percent">The rate itself. It comes with the data, so that no rate of any country is written in the program.</param>
/// <param name="Turnover">With VAT.</param>
public sealed record VatTurnover(string Rate, decimal Percent, decimal Turnover, decimal Vat);

public sealed record Payment(string Means, bool Cash, decimal Amount);

/// <summary>The daily report of one till. The total, the split by means of payment and the split by VAT rate are three separate entries, so they can disagree.</summary>
public sealed record TillDay(string Till, decimal Total, IReadOnlyList<Payment> Payments, IReadOnlyList<VatTurnover> Vat);

/// <param name="Closed">The shop has confirmed that nothing more will be entered for the day.</param>
public sealed record ShopDay(string ShopId, string Shop, DateOnly Day, bool Closed, IReadOnlyList<Contract> Contracts, IReadOnlyList<TillDay> Tills);

/// <summary>The only way to the figures. It is read only; the prototype has one implementation, with invented data.</summary>
public interface IDaySource
{
    IReadOnlyList<ShopDay> Read(DateOnly day);
}
