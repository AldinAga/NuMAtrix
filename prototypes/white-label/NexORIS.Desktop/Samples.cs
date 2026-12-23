using System.Globalization;

namespace NexORIS.Desktop;

/// <summary>Writes numbers and dates on the sample documents the way they are written in Serbia.</summary>
internal static class Written
{
    private static readonly CultureInfo Culture = CultureInfo.GetCultureInfo("sr-Latn-RS");
    public static string Money(decimal value) => value.ToString("#,##0.00", Culture);
    public static string Whole(decimal value) => value.ToString("#,##0", Culture);
    public static string Date(DateOnly value) => value.ToString("dd.MM.yyyy.", Culture);
}

public sealed record ReportLine(string Code, string Name, string Note, string Supplier, decimal Quantity, decimal Price)
{
    public decimal Value => Quantity * Price;
    public string PriceText => $"{Written.Whole(Quantity)} × {Written.Money(Price)}";
    public string ValueText => Written.Money(Value);
}

/// <param name="TermDays">The agreed term. The planned delivery date is entered separately and may differ from it.</param>
public sealed record ReportContract(string Number, string Buyer, string Seller, int TermDays, DateOnly Delivery, IReadOnlyList<ReportLine> Lines)
{
    public string TermText => Written.Whole(TermDays);
    public decimal Total => Lines.Sum(l => l.Value);
    public string DeliveryText => Written.Date(Delivery);
    public string TotalText => Written.Money(Total);
}

public sealed record ReportItem(string Code, string Name, decimal Quantity, decimal Value)
{
    public string QuantityText => Written.Whole(Quantity);
    public string ValueText => Written.Money(Value);
}

/// <param name="Contracts">Numbers of the contracts in the group; empty where the report lists the items instead.</param>
public sealed record ReportGroup(string Name, decimal Count, decimal Total, decimal Share, string Contracts, IReadOnlyList<ReportItem> Items)
{
    public string CountText => Written.Whole(Count);
    public string TotalText => Written.Money(Total);
    public string ShareText => Written.Whole(Share * 100) + "%";
}

/// <summary>Invented data for one day in one shop. Every total is added up from the lines, so the sections must agree.</summary>
public sealed record SampleReport(string Shop, DateOnly Day, IReadOnlyList<ReportContract> Contracts)
{
    private IEnumerable<ReportLine> Lines => Contracts.SelectMany(c => c.Lines);
    public decimal Total => Contracts.Sum(c => c.Total);
    public string DayText => Written.Date(Day);
    public string TotalText => Written.Money(Total);
    public string TotalWhole => Written.Whole(Total);
    public string AverageWhole => Written.Whole(Total / Contracts.Count);
    public string ContractCount => Written.Whole(Contracts.Count);
    public string LineCount => Written.Whole(Lines.Count());
    public string PieceCount => Written.Whole(Lines.Sum(l => l.Quantity));
    public IReadOnlyList<ReportGroup> Sellers => [.. Contracts.GroupBy(c => c.Seller).Select(g => Group(g.Key, g.Count(), g.Sum(c => c.Total), string.Join(", ", g.Select(c => c.Number)), [])).OrderByDescending(g => g.Total)];
    public IReadOnlyList<ReportGroup> Suppliers => [.. Lines.GroupBy(l => l.Supplier).Select(g => Group(g.Key, g.Sum(l => l.Quantity), g.Sum(l => l.Value), "", Items(g))).OrderByDescending(g => g.Total)];

    private ReportGroup Group(string name, decimal count, decimal total, string contracts, IReadOnlyList<ReportItem> items) => new(name, count, total, total / Total, contracts, items);

    /// <summary>The same item from several contracts is one row.</summary>
    private static IReadOnlyList<ReportItem> Items(IEnumerable<ReportLine> lines) =>
        [.. lines.GroupBy(l => (l.Code, l.Name)).Select(g => new ReportItem(g.Key.Code, g.Key.Name, g.Sum(l => l.Quantity), g.Sum(l => l.Value))).OrderBy(i => i.Code, StringComparer.Ordinal)];

    public static SampleReport Demo { get; } = new("Prodavnica 1 (demo)", new(2026, 12, 23),
    [
        new("D-0101", "Kupac A (demo)", "Prodavac 1 (demo)", 28, new(2027, 1, 20),
        [
            new("100011", "Ugaona garnitura (demo)", "Leva strana, štof bež 12, sa tabureom", "Proizvodnja (demo)", 1, 135_000),
            new("100012", "Ukrasni jastuk (demo)", "Štof bež 12", "Proizvodnja (demo)", 2, 1_950),
            new("900001", "Isporuka", "", "Usluge (demo)", 1, 2_800),
        ]),
        new("D-0102", "Kupac B (demo)", "Prodavac 2 (demo)", 0, new(2026, 12, 23),
        [
            new("200021", "Cipelarnik sa ogledalom (demo)", "Bela, visoki sjaj", "Dobavljač A (demo)", 1, 9_700),
        ]),
        new("D-0103", "Kupac C (demo)", "Prodavac 1 (demo)", 30, new(2027, 1, 15),
        [
            new("100001", "Trosed (demo)", "Štof siva 05, noge bukva", "Proizvodnja (demo)", 1, 89_400),
            new("300012", "Klub sto (demo)", "Set od dva stola", "Dobavljač B (demo)", 1, 22_500),
            new("900001", "Isporuka", "", "Usluge (demo)", 1, 2_800),
        ]),
    ]);
}
