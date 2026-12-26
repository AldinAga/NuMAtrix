using System.Globalization;

namespace Bench;

/// <summary>
/// Invents a trading company. Row counts at scale 1 follow the upper bounds seen in ACIS generators
/// (13,000 items, 9,500 partners, 29 locations, about 130,000 documents and 255,000 lines in one year).
/// Scale 10 spreads ten times as many documents over ten years. Skew is an assumption, not a measurement.
/// </summary>
public sealed class Generator(int scale)
{
    public const int ItemCount = 13_000, PartnerCount = 9_500, LocationCount = 29, KindCount = 68, SyncLogRows = 480_000;
    public const int Retail = 1, Wholesale = 2, Purchase = 3, Transfer = 4;
    public const int LastYear = 2026;
    public int DocumentCount => 130_000 * scale;
    public int FirstYear => LastYear - scale + 1;

    static readonly string[] Words = ["STO", "STOLICA", "ORMAR", "KREVET", "POLICA", "KOMODA", "FOTELJA", "GARNITURA", "VITRINA", "DUSEK",
        "BARSKA", "KLUB", "DECIJI", "RADNI", "UGAONA", "HRAST", "BUKVA", "ORAH", "BELA", "SIVA", "CRNA", "NATUR", "MEDIJAPAN", "LAMINAT"];

    public static decimal Round(decimal v, int digits) => Math.Round(v, digits, MidpointRounding.AwayFromZero);

    /// <summary>Calls <paramref name="emit"/> with a table name and one row, in ID order for each table.</summary>
    public void Run(bool withLegacy, Action<string, object?[]> emit)
    {
        var rng = new Rng(20261223);
        var price = new decimal[ItemCount + 1];
        var cost = new decimal[ItemCount + 1];
        var vatRate = new decimal[ItemCount + 1];
        for (int id = 1; id <= ItemCount; id++)
        {
            string name = $"{Words[rng.Below(24)]} {Words[rng.Below(24)]} {Words[rng.Below(24)]} {id}";
            cost[id] = Round(100 + (decimal)(rng.Unit() * rng.Unit()) * 80_000, 4);
            price[id] = Round(cost[id] * (1.2m + rng.Below(60) / 100m), 4);
            vatRate[id] = id % 20 == 0 ? 10 : 20;
            emit("items", [id, $"A{id:000000}", name, "KOM", 1 + rng.Below(120), vatRate[id], price[id], cost[id]]);
        }
        for (int id = 1; id <= PartnerCount; id++)
            emit("partners", [id, $"PARTNER {Words[rng.Below(24)]} {id}", $"MESTO {rng.Below(180)}", $"{100_000_000 + id}", 1 + rng.Below(20)]);
        for (int id = 1; id <= LocationCount; id++)
            emit("locations", [id, $"OBJEKAT {id}", id % 3]);

        var counters = new Dictionary<(int, int, int), int>();
        var balance = new Dictionary<(int, int), (decimal Qty, decimal Amount)>();
        long line = 0, movement = 0, entry = 0, book = 0;
        var firstDay = new DateOnly(FirstYear, 1, 1);
        int days = new DateOnly(LastYear, 12, 31).DayNumber - firstDay.DayNumber + 1;
        for (int doc = 1; doc <= DocumentCount; doc++)
        {
            // Documents arrive in date order, as they do in a live system.
            var date = firstDay.AddDays((int)((long)(doc - 1) * days / DocumentCount));
            double k = rng.Unit();
            int kind = k < 0.45 ? Retail : k < 0.60 ? Wholesale : k < 0.70 ? Purchase : k < 0.78 ? Transfer : 5 + rng.Below(KindCount - 4);
            int location = rng.Skewed(LocationCount, 2), partner = rng.Skewed(PartnerCount, 2), pay = 1 + rng.Below(4);
            var key = (kind, location, date.Year);
            int number = counters[key] = counters.GetValueOrDefault(key) + 1;
            double c = rng.Unit();
            int lines = c < 0.62 ? 1 : c < 0.83 ? 2 : c < 0.97 ? rng.Between(3, 5) : c < 0.999 ? rng.Between(6, 20) : rng.Between(50, 200);
            decimal net = 0, vat = 0;
            var used = new HashSet<int>();
            for (int n = 1; n <= lines; n++)
            {
                int item = rng.Skewed(ItemCount, 2.5);
                while (!used.Add(item)) item = 1 + rng.Below(ItemCount);
                decimal qty = kind == Purchase ? rng.Between(5, 40) : rng.Between(1, 6);
                decimal discount = rng.Below(3) == 0 ? rng.Between(1, 30) : 0;
                decimal unitCost = Round(cost[item] * (0.9m + rng.Below(21) / 100m), 4);
                decimal unitPrice = kind == Purchase ? unitCost : price[item];
                decimal valueNet = Round(qty * unitPrice * (100 - discount) / 100, 2);
                decimal valueVat = Round(valueNet * vatRate[item] / 100, 2);
                net += valueNet;
                vat += valueVat;
                line++;
                emit("n_line", [line, doc, n, item, qty, unitPrice, discount, vatRate[item], valueNet, valueVat, unitCost]);
                if (withLegacy)
                {
                    bool stock = kind <= Transfer;
                    emit("l_line", [line, doc, item, vatRate[item] == 20 ? 1 : 2, stock && kind == Purchase ? qty : 0m, stock && kind != Purchase ? qty : 0m,
                        unitPrice, discount, vatRate[item], Round(unitPrice * (100 + vatRate[item]) / 100, 4), valueNet, valueVat, unitCost]);
                }
                if (kind > Transfer) continue;
                decimal signed = kind == Purchase ? qty : -qty, amount = Round(signed * unitCost, 2);
                emit("n_movement", [++movement, doc, item, location, date, signed, amount]);
                var b = balance.GetValueOrDefault((item, location));
                balance[(item, location)] = (b.Qty + signed, b.Amount + amount);
            }
            emit("n_document", [doc, kind, location, partner, date.Year, number, date, pay, net, vat, "NAPOMENA", $"seed-{doc}"]);
            if (withLegacy) emit("l_header", [doc, kind, location, partner, number, date, pay, net, vat, "NAPOMENA"]);
            if (kind <= Purchase)
            {
                bool buying = kind == Purchase;
                foreach (var (account, amount, debit) in new[]
                    { (buying ? "4350" : "2040", net + vat, !buying), ($"{(buying ? "1320" : "6040")}{location:00}", net, buying), (buying ? "2700" : "4700", vat, buying) })
                {
                    object?[] row = [++entry, doc, account, partner, date, debit ? amount : 0m, debit ? 0m : amount];
                    emit("n_entry", row);
                    if (withLegacy) emit("l_entry", row);
                }
            }
            if (kind == Wholesale)
            {
                object?[] row = [++book, doc, date, location, partner, 20m, net, vat];
                emit("n_salesbook", row);
                if (withLegacy) emit("l_salesbook", row);
            }
        }
        // Every item exists at every location, so a posting only ever updates the balance.
        int stockId = 0;
        for (int item = 1; item <= ItemCount; item++)
            for (int location = 1; location <= LocationCount; location++)
            {
                bool moved = balance.TryGetValue((item, location), out var b);
                emit("n_balance", [item, location, b.Qty, b.Amount]);
                if (withLegacy && moved)
                    emit("l_stock", [++stockId, item, location, b.Qty, cost[item]]);
            }
        foreach (var ((kind, location, year), last) in counters)
            emit("n_counter", [kind, location, year, last]);
        if (withLegacy)
            for (int id = 1; id <= SyncLogRows; id++)
                emit("l_synclog", [id, id % 4 == 0 ? "PARTNERS" : "ITEMS", id % 4 == 0 ? id / 4 : ItemCount + id, new DateOnly(LastYear, 1, 1)]);
    }

    public static string Text(object? value) => value switch
    {
        null => "",
        DateOnly d => d.ToString("yyyy-MM-dd", CultureInfo.InvariantCulture),
        IFormattable f => f.ToString(null, CultureInfo.InvariantCulture),
        _ => value.ToString()!,
    };
}
