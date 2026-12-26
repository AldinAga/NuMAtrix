namespace NexORIS.Reports;

public enum ReportKind { Contracts, Takings, Summary }

/// <summary>Turns the figures of a day into reports. Every figure is defined in docs/integrations/daily-reports/REPORTS.md.</summary>
public static class Reports
{
    private const string Currency = "Svi iznosi su u RSD, sa PDV-om. Iznosi na vrhu su zaokruženi na ceo dinar.";

    /// <param name="notice">Why this copy differs from an ordinary one, for example that it came late.</param>
    public static IReadOnlyList<Report> Create(ReportKind kind, DateOnly day, IReadOnlyList<ShopDay> shops, string notice = "")
    {
        IReadOnlyList<Report> reports = kind switch
        {
            ReportKind.Contracts => [.. shops.Select(Contracts)],
            ReportKind.Takings => [.. shops.Select(Takings)],
            ReportKind.Summary => [Summary(day, shops)],
            _ => throw new ArgumentOutOfRangeException(nameof(kind)),
        };
        return notice == "" ? reports : [.. reports.Select(r => r with { Warnings = [notice, .. r.Warnings] })];
    }

    private static Report Contracts(ShopDay shop)
    {
        var valid = shop.Contracts.Where(c => !c.Cancelled).ToList();
        var lines = valid.SelectMany(c => c.Lines).ToList();
        var total = lines.Sum(Shown);
        var warnings = Open([shop]).Concat(ContractRemarks(shop)).ToList();

        Column[] columns = [new("Ugovor", 78, Under: "Šifra"), new("Kupac", Under: "Naziv"), new("Prodavac", 130), new("Rok, dana", 66, true), new("Isporuka", 92, true, "Kol. × cena"), new("Iznos", 106, true)];
        var groups = shop.Contracts.Select(c => new Group(
            new([new(c.Number, Bold: true), new(c.Buyer + (c.Cancelled ? " – STORNO" : ""), Bold: true), new(Person(c.Seller)), new(Written.Whole(c.TermDays)), new(Written.Date(c.Delivery)), new(Written.Money(c.Lines.Sum(Shown)), Bold: true)]),
            [.. c.Lines.Select(l => new Row([new(l.Code), new(l.Name, l.Note, Span: 2), new($"{Written.Quantity(l.Quantity)} × {Written.Price(l.Price)}", Span: 2), new(Written.Money(Shown(l)))]))])).ToList();

        var sellers = Breakdown("Po prodavcu", "Ugovora", valid.GroupBy(c => Person(c.Seller))
            .Select(g => (g.Key, Count: (decimal)g.Count(), Total: g.SelectMany(c => c.Lines).Sum(Shown), Note: string.Join(", ", g.Select(c => c.Number)), Rows: (IEnumerable<Row>)[])), total);
        var suppliers = Breakdown("Po dobavljaču", "Kol.", lines.GroupBy(l => string.IsNullOrWhiteSpace(l.Supplier) ? "Bez dobavljača" : l.Supplier)
            .Select(g => (g.Key, Count: g.Sum(l => l.Quantity), Total: g.Sum(Shown), Note: "", Rows: g.GroupBy(l => (l.Code, l.Name)).OrderBy(i => i.Key.Code, StringComparer.Ordinal)
                .Select(i => new Row([new($"{i.Key.Code} {i.Key.Name}"), new(Written.Quantity(i.Sum(l => l.Quantity))), new(Written.Money(i.Sum(Shown))), new("")], RowStyle.Small, Line: false)))), total);

        return new($"ugovori_{shop.ShopId}_{shop.Day:yyyy-MM-dd}", "Dnevni pregled ugovora", $"{shop.Shop}, {Written.Date(shop.Day)}",
            [new("Ukupno, RSD", Written.Whole(total)), new("Ugovora", Written.Whole(valid.Count)), new("Prosečan ugovor, RSD", valid.Count == 0 ? "–" : Written.Whole(total / valid.Count)), new("Stavki", Written.Whole(lines.Count))],
            warnings,
            shop.Contracts.Count == 0 ? [new Note("Za ovaj dan nema ugovora.")] : [new Table("", columns, groups), new Pair(sellers, suppliers)],
            Currency);
    }

    private static Report Takings(ShopDay entered)
    {
        var shop = Rounded(entered);
        var total = shop.Tills.Sum(t => t.Total);
        var payments = shop.Tills.SelectMany(t => t.Payments).ToList();
        // Without a till there is no figure; a zero would claim that nothing was sold.
        string Amount(decimal value) => shop.Tills.Count == 0 ? "–" : Written.Whole(value);
        var cash = payments.Where(p => p.Cash).Sum(p => p.Amount);
        var warnings = Open([shop]).ToList();
        warnings.AddRange(TillRemarks(entered));

        var means = payments.Select(p => p.Means).Distinct().ToList();
        // Five means of payment fit next to the name and the total; the table by means below always has all of them.
        var shown = means.Count <= 5 ? means : [];
        var width = shown.Count <= 3 ? 116 : 96;
        var tills = new Table("Po kasi", [new("Kasa"), .. shown.Select(m => new Column(m, width, true)), new("Ukupno", 116, true)],
            [.. shop.Tills.Select(t => new Group(null, [Row.Of([t.Till, .. shown.Select(m => Written.Money(t.Payments.Where(p => p.Means == m).Sum(p => p.Amount))), Written.Money(t.Total)])]))],
            Row.Of(["Ukupno", .. shown.Select(m => Written.Money(payments.Where(p => p.Means == m).Sum(p => p.Amount))), Written.Money(total)]));
        var byMeans = Plain("Po načinu plaćanja", "Način", payments.GroupBy(p => p.Means).Select(g => (g.Key, g.Sum(p => p.Amount))), payments.Sum(p => p.Amount));
        var rates = shop.Tills.SelectMany(t => t.Vat).GroupBy(v => v.Rate).Select(g => (Rate: g.Key, Turnover: g.Sum(v => v.Turnover), Vat: g.Sum(v => v.Vat))).ToList();
        var vat = new Table("Po stopi PDV-a", [new("Stopa"), new("Osnovica", 92, true), new("PDV", 84, true), new("Ukupno", 92, true)],
            [.. rates.Select(r => new Group(null, [Row.Of(r.Rate, Written.Money(r.Turnover - r.Vat), Written.Money(r.Vat), Written.Money(r.Turnover))]))],
            Row.Of("Ukupno", Written.Money(rates.Sum(r => r.Turnover - r.Vat)), Written.Money(rates.Sum(r => r.Vat)), Written.Money(rates.Sum(r => r.Turnover))));

        return new($"pazar_{shop.ShopId}_{shop.Day:yyyy-MM-dd}", "Dnevni pazar", $"{shop.Shop}, {Written.Date(shop.Day)}",
            [new("Pazar, RSD", Amount(total)), new("Gotovina, RSD", Amount(cash)), new("Bezgotovinski, RSD", Amount(payments.Sum(p => p.Amount) - cash)), new("Broj kasa", Written.Whole(shop.Tills.Count))],
            warnings,
            shop.Tills.Count == 0 ? [new Note("Za ovaj dan nema evidentiranog pazara.")] : [tills, new Pair(byMeans, vat)],
            Currency + " Izveštaj ne zamenjuje fiskalni dnevni izveštaj.");
    }

    private static Report Summary(DateOnly day, IReadOnlyList<ShopDay> entered)
    {
        IReadOnlyList<ShopDay> shops = [.. entered.Select(Rounded)];
        var rows = shops.Select(s =>
        {
            var valid = s.Contracts.Where(c => !c.Cancelled).ToList();
            return (s.Shop, s.Closed, HasTills: s.Tills.Count > 0, Count: valid.Count, Contracted: valid.SelectMany(c => c.Lines).Sum(Shown), Takings: s.Tills.Sum(t => t.Total), Cash: s.Tills.SelectMany(t => t.Payments).Where(p => p.Cash).Sum(p => p.Amount));
        }).ToList();
        var warnings = Open(shops).ToList();
        warnings.AddRange(entered.SelectMany(s => ContractRemarks(s).Concat(TillRemarks(s)).Select(w => $"{s.Shop}: {w}")));
        var (contracted, takings) = (rows.Sum(r => r.Contracted), rows.Sum(r => r.Takings));
        var anyTill = rows.Any(r => r.HasTills);
        var table = new Table("Po prodavnici", [new("Prodavnica"), new("Ugovora", 62, true), new("Ugovoreno", 116, true), new("Pazar", 116, true), new("Od toga gotovina", 116, true), new("Dan zaključen", 92, true)],
            [.. rows.Select(r => new Group(null, [Row.Of(r.Shop, Written.Whole(r.Count), Written.Money(r.Contracted), r.HasTills ? Written.Money(r.Takings) : "–", r.HasTills ? Written.Money(r.Cash) : "–", r.Closed ? "da" : "NE")]))],
            Row.Of("Ukupno", Written.Whole(rows.Sum(r => r.Count)), Written.Money(contracted), anyTill ? Written.Money(takings) : "–", anyTill ? Written.Money(rows.Sum(r => r.Cash)) : "–", $"{rows.Count(r => r.Closed)} od {rows.Count}"));
        return new($"zbirni-pregled_{day:yyyy-MM-dd}", "Zbirni dnevni pregled", $"Sve prodavnice, {Written.Date(day)}",
            [new("Ugovoreno, RSD", Written.Whole(contracted)), new("Pazar, RSD", anyTill ? Written.Whole(takings) : "–"), new("Ugovora", Written.Whole(rows.Sum(r => r.Count))), new("Prodavnica", Written.Whole(rows.Count))],
            warnings, [table],
            Currency + " Ugovoreno i pazar se ne sabiraju: ugovoreno je vrednost novih ugovora, a pazar je naplaćen novac, i po ranijim ugovorima.");
    }

    /// <summary>What the paper shows. Sums are made of the shown values, so that the reader can add them up.</summary>
    private static decimal Shown(SaleLine line) => decimal.Round(line.Value, 2, MidpointRounding.AwayFromZero);

    private static string Person(string name) => string.IsNullOrWhiteSpace(name) ? "Bez prodavca" : name;

    private static IEnumerable<string> Open(IReadOnlyList<ShopDay> shops)
    {
        var open = shops.Where(s => !s.Closed).Select(s => s.Shop).ToList();
        if (open.Count > 0)
            yield return $"PRIVREMENO: dan nije zaključen ({string.Join(", ", open)}). Iznosi mogu da se promene.";
    }

    private static IEnumerable<string> ContractRemarks(ShopDay shop)
    {
        var valid = shop.Contracts.Where(c => !c.Cancelled).ToList();
        if (shop.Contracts.Count - valid.Count is var cancelled && cancelled > 0)
            yield return $"Stornirani ugovori su prikazani, ali nisu u zbirovima: {cancelled}.";
        if (valid.SelectMany(c => c.Lines).Sum(l => l.Value - Shown(l)) is var hidden && Math.Abs(hidden) >= 0.005m)
            yield return $"Zbir vrednosti pre zaokruživanja stavki razlikuje se za {Written.Money(hidden)} RSD.";
        var terms = valid.Where(c => c.Delivery != shop.Day.AddDays(c.TermDays)).Select(c => c.Number).ToList();
        if (terms.Count > 0)
            yield return $"Rok u danima i datum isporuke se ne slažu: {string.Join(", ", terms)}.";
    }

    /// <summary>A till is shown in two decimals, and every sum is made of the shown amounts.</summary>
    private static ShopDay Rounded(ShopDay shop)
    {
        static decimal Two(decimal value) => decimal.Round(value, 2, MidpointRounding.AwayFromZero);
        return shop with { Tills = [.. shop.Tills.Select(t => t with { Total = Two(t.Total), Payments = [.. t.Payments.Select(p => p with { Amount = Two(p.Amount) })], Vat = [.. t.Vat.Select(v => v with { Turnover = Two(v.Turnover), Vat = Two(v.Vat) })] })] };
    }

    /// <summary>
    /// What is wrong between the entries of a till. It cannot find an error that keeps the sums equal, such as turnover under the wrong rate
    /// or a card entered as cash; only a comparison with the report of the fiscal device can.
    /// </summary>
    private static IEnumerable<string> TillRemarks(ShopDay entered)
    {
        var shop = Rounded(entered);
        if (shop is { Closed: true, Contracts.Count: > 0, Tills.Count: 0 })
            yield return "Dan je zaključen i ima ugovora, a pazar nije evidentiran.";
        if (entered.Tills.Sum(t => t.Total) - shop.Tills.Sum(t => t.Total) is var hidden && Math.Abs(hidden) >= 0.005m)
            yield return $"Zbir kasa pre zaokruživanja razlikuje se za {Written.Money(hidden)} RSD.";
        foreach (var (till, source) in shop.Tills.Zip(entered.Tills))
        {
            string Cause(decimal difference) => difference == 0 ? ", samo zbog zaokruživanja" : "";
            if (till.Total - till.Payments.Sum(p => p.Amount) is var paid && paid != 0)
                yield return $"{till.Till}: zbir po načinu plaćanja ne odgovara iznosu, razlika {Written.Money(paid)} RSD{Cause(source.Total - source.Payments.Sum(p => p.Amount))}.";
            if (till.Total - till.Vat.Sum(v => v.Turnover) is var taxed && taxed != 0)
                yield return $"{till.Till}: zbir po stopama PDV-a ne odgovara iznosu, razlika {Written.Money(taxed)} RSD{Cause(source.Total - source.Vat.Sum(v => v.Turnover))}.";
            foreach (var rate in till.Vat)
                if (decimal.Round(rate.Vat - rate.Turnover * rate.Percent / (100 + rate.Percent), 2, MidpointRounding.AwayFromZero) is var vat && Math.Abs(vat) > VatTolerance)
                    yield return $"{till.Till}: PDV po stopi {rate.Rate} odstupa od računskog za {Written.Money(vat)} RSD.";
        }
    }

    /// <summary>Tax is rounded on every receipt, so the sum of a day differs a little from the tax on the sum. The limit is a proposal (U-42).</summary>
    private const decimal VatTolerance = 1;

    private static Table Breakdown(string title, string count, IEnumerable<(string Name, decimal Count, decimal Total, string Note, IEnumerable<Row> Rows)> groups, decimal whole)
    {
        var sorted = groups.OrderByDescending(g => g.Total).ThenBy(g => g.Name, StringComparer.Ordinal).ToList();
        whole = ShareBase(whole, sorted.Select(g => g.Total));
        return new(title, [new(""), new(count, 58, true), new("Iznos", 92, true), new("Udeo", 46, true)],
            [.. sorted.Select(g => new Group(null, [new([new(g.Name, g.Note), new(Written.Quantity(g.Count)), new(Written.Money(g.Total)), new(Written.Share(g.Total, whole))], Line: !g.Rows.Any()), .. g.Rows.Select((r, i) => r with { Line = i == g.Rows.Count() - 1 })]))],
            Row.Of("Ukupno", Written.Quantity(sorted.Sum(g => g.Count)), Written.Money(sorted.Sum(g => g.Total)), ""));
    }

    private static Table Plain(string title, string name, IEnumerable<(string Name, decimal Total)> rows, decimal whole)
    {
        var all = rows.ToList();
        var shares = ShareBase(whole, all.Select(r => r.Total));
        return new(title, [new(name), new("Iznos", 92, true), new("Udeo", 46, true)],
            [.. all.Select(r => new Group(null, [Row.Of(r.Name, Written.Money(r.Total), Written.Share(r.Total, shares))]))], Row.Of("Ukupno", Written.Money(whole), ""));
    }

    /// <summary>One negative part makes the others add up to more than the whole, so then no share is shown at all.</summary>
    private static decimal ShareBase(decimal whole, IEnumerable<decimal> parts) => parts.Any(p => p < 0) ? 0 : whole;
}
