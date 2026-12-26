namespace NexORIS.Reports;

/// <summary>Invented data. The same day always gives the same figures.</summary>
public sealed class DemoSource : IDaySource
{
    private sealed record Item(string Code, string Name, string Note, string Supplier, decimal Price);

    private static readonly Item[] Catalog =
    [
        new("100001", "Trosed (demo)", "Štof siva 05, noge bukva", "Proizvodnja (demo)", 89_400),
        new("100011", "Ugaona garnitura (demo)", "Leva strana, štof bež 12, sa tabureom", "Proizvodnja (demo)", 135_000),
        new("100012", "Ukrasni jastuk (demo)", "Štof bež 12", "Proizvodnja (demo)", 1_950),
        new("200021", "Cipelarnik sa ogledalom (demo)", "Bela, visoki sjaj", "Dobavljač A (demo)", 9_700),
        new("200034", "Čiviluk zidni (demo)", "", "Dobavljač A (demo)", 4_990.14m),
        new("300012", "Klub sto (demo)", "Set od dva stola", "Dobavljač B (demo)", 22_500),
        new("300040", "Trpezarijski sto na razvlačenje, hrast sonoma, 160/200 x 90 cm (demo)", "Kupac traži đubretarac bez ogrebotina; isporuka posle 16 časova, sprat bez lifta", "Dobavljač B (demo)", 41_250.50m),
    ];

    private static readonly Item Delivery = new("900001", "Isporuka", "", "Usluge (demo)", 2_800);

    public static readonly IReadOnlyList<string> ShopIds = ["prodavnica-1", "prodavnica-2", "prodavnica-3", "prodavnica-4"];

    private readonly HashSet<(string Shop, DateOnly Day)> open = [];

    /// <summary>Makes a shop late with closing its day.</summary>
    public void LeaveOpen(string shop, DateOnly day) => open.Add((shop, day));
    public void Close(string shop, DateOnly day) => open.Remove((shop, day));

    public IReadOnlyList<ShopDay> Read(DateOnly day) =>
    [
        Shop(1, day, contracts: 3, tillError: 0),
        Shop(2, day, contracts: 26, tillError: 0),
        Shop(3, day, contracts: 0, tillError: 0),
        Shop(4, day, contracts: 6, tillError: day.DayOfWeek == DayOfWeek.Wednesday ? 500 : 0),
    ];

    private ShopDay Shop(int number, DateOnly day, int contracts, decimal tillError)
    {
        // Day number and shop decide everything; System.Random with a seed may change between versions of .NET.
        var next = (uint)(day.DayNumber * 31 + number);
        int Pick(int count) => (int)((next = next * 1664525 + 1013904223) >> 8) % count;
        var list = Enumerable.Range(1, contracts).Select(i =>
        {
            var lines = Enumerable.Range(0, 1 + Pick(3)).Select(_ => Line(Catalog[Pick(Catalog.Length)], 1 + Pick(2))).ToList();
            if (Pick(2) == 0)
                lines.Add(Line(Delivery, 1));
            var term = Pick(3) * 14;
            return new Contract($"D-{number}{i:000}", $"Kupac {i} (demo)", $"Prodavac {1 + Pick(3)} (demo)", term, day.AddDays(term), Cancelled: i == 5, lines);
        }).ToList();
        var tills = Enumerable.Range(1, contracts == 0 ? 0 : number == 2 ? 2 : 1).Select(t => Till(t, 20_000 + Pick(200_000), Pick(100) / 100m, tillError)).ToList();
        var id = $"prodavnica-{number}";
        return new(id, $"Prodavnica {number} (demo)", day, !open.Contains((id, day)), list, tills);
    }

    private static SaleLine Line(Item item, decimal quantity) => new(item.Code, item.Name, item.Note, item.Supplier, quantity, item.Price, quantity * item.Price);

    private static TillDay Till(int number, decimal whole, decimal cents, decimal error)
    {
        var total = whole + cents;
        var (card, transfer) = (decimal.Round(total * 0.4m, 2), decimal.Round(total * 0.1m, 2));
        return new($"Kasa {number} (demo)", total,
            [new("Gotovina", true, total - card - transfer - error), new("Platna kartica", false, card), new("Prenos na račun", false, transfer)],
            [new("20%", 20, total, decimal.Round(total * 20 / 120, 2, MidpointRounding.AwayFromZero))]);
    }
}
