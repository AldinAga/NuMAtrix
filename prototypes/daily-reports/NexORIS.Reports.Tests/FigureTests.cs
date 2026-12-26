namespace NexORIS.Reports.Tests;

/// <summary>The figures of a report, checked on the texts that the reader sees.</summary>
public class FigureTests
{
    private static decimal Amount(Row row) => Given.Number(row.Cells[^1].Text);
    private static Table Lines(Report r) => (Table)r.Sections[0];
    private static Pair Totals(Report r) => (Pair)r.Sections[1];
    private static string Fact(Report r, string label) => r.Facts.Single(f => f.Label.StartsWith(label)).Value;

    [Fact]
    public void Everything_on_the_contract_report_adds_up_to_the_same_total()
    {
        var source = new DemoSource();
        for (var day = Given.Day; day < Given.Day.AddDays(14); day = day.AddDays(1))
            foreach (var shop in source.Read(day).Where(s => s.Contracts.Count > 0))
            {
                var expected = shop.Contracts.Where(c => !c.Cancelled).SelectMany(c => c.Lines).Sum(l => l.Quantity * l.Price);
                var report = Reports.Create(ReportKind.Contracts, day, [shop]).Single();
                var valid = Lines(report).Groups.Where(g => !g.Head!.Cells[1].Text.EndsWith("STORNO")).ToList();
                Assert.All(Lines(report).Groups, g => Assert.Equal(Amount(g.Head!), g.Rows.Sum(Amount)));
                Assert.Equal(expected, valid.Sum(g => Amount(g.Head!)));
                foreach (var table in new[] { Totals(report).Left, Totals(report).Right })
                {
                    Assert.Equal(expected, table.Groups.Sum(g => Given.Number(g.Rows[0].Cells[2].Text)));
                    Assert.Equal(expected, Given.Number(table.Sum!.Cells[2].Text));
                }
                Assert.Equal(valid.Count, Given.Number(Totals(report).Left.Sum!.Cells[1].Text));
                Assert.All(Totals(report).Right.Groups, g => Assert.Equal(Given.Number(g.Rows[0].Cells[2].Text), g.Rows.Skip(1).Sum(r => Given.Number(r.Cells[2].Text))));
            }
    }

    [Fact]
    public void A_cancelled_contract_is_shown_and_left_out_of_every_total()
    {
        var report = Given.Contracts(Given.Contract("1", "Ana", Given.Line(100)), Given.Contract("2", "Ana", Given.Line(900)) with { Cancelled = true });
        Assert.Equal(2, Lines(report).Groups.Count);
        Assert.Equal("100", Fact(report, "Ukupno"));
        Assert.Equal("1", Fact(report, "Ugovora"));
        Assert.Equal("1", Fact(report, "Stavki"));
        Assert.Equal("100,00", Totals(report).Left.Sum!.Cells[2].Text);
        Assert.Contains(report.Warnings, w => w.Contains("Stornirani"));
    }

    [Fact]
    public void The_stored_value_wins_over_quantity_times_price()
    {
        // BR-PRC-054: 7 pieces at 92.4907 are stored as 647.4349, and with parameter 569 as 647.4350.
        var report = Given.Contracts(Given.Contract("1", "Ana", new SaleLine("1", "Sto", "", "D", 7, 92.4907m, 647.4350m)));
        Assert.Equal("647,44", Lines(report).Groups[0].Rows[0].Cells[^1].Text);
    }

    [Fact]
    public void Sums_are_made_of_what_the_paper_shows_and_a_hidden_difference_is_reported()
    {
        var report = Given.Contracts(Given.Contract("1", "Ana", Given.Line(10.004m), Given.Line(10.004m), Given.Line(10.004m)));
        Assert.Equal("30,00", Lines(report).Groups[0].Head!.Cells[^1].Text);
        Assert.Contains(report.Warnings, w => w.Contains("razlikuje se za 0,01"));
        Assert.Empty(Given.Contracts(Given.Contract("1", "Ana", Given.Line(10.001m))).Warnings);
    }

    [Fact]
    public void Shares_disappear_when_a_return_makes_them_meaningless()
    {
        var report = Given.Contracts(Given.Contract("1", "Ana", Given.Line(300)), Given.Contract("2", "Vera", Given.Line(-100)));
        Assert.Equal("200,00", Totals(report).Left.Sum!.Cells[2].Text);
        Assert.All(Totals(report).Left.Groups, g => Assert.Equal("–", g.Rows[0].Cells[3].Text));
    }

    [Fact]
    public void A_day_without_contracts_is_a_report_and_not_an_error()
    {
        var report = Given.Contracts();
        Assert.Equal("0", Fact(report, "Ukupno"));
        Assert.Equal("–", Fact(report, "Prosečan"));
        Assert.IsType<Note>(Assert.Single(report.Sections));
    }

    [Fact]
    public void Missing_seller_and_supplier_get_a_name_of_their_own()
    {
        var report = Given.Contracts(Given.Contract("1", "", Given.Line(100, supplier: "")));
        Assert.Equal("Bez prodavca", Totals(report).Left.Groups[0].Rows[0].Cells[0].Text);
        Assert.Equal("Bez dobavljača", Totals(report).Right.Groups[0].Rows[0].Cells[0].Text);
    }

    [Fact]
    public void Takings_that_disagree_are_reported_with_the_difference()
    {
        TillDay till = new("Kasa 1", 1_200, [new("Gotovina", true, 700), new("Kartica", false, 400)], [new("20%", 20, 1_200, 200)]);
        var shop = Given.Shop() with { Tills = [till] };
        var report = Reports.Create(ReportKind.Takings, Given.Day, [shop]).Single();
        Assert.Equal("Kasa 1: zbir po načinu plaćanja ne odgovara iznosu, razlika 100,00 RSD.", Assert.Single(report.Warnings));
        Assert.Equal("1.200", Fact(report, "Pazar"));
        Assert.Equal(["Ukupno", "1.000,00", "200,00", "1.200,00"], Totals(report).Right.Sum!.Cells.Select(c => c.Text));

        var taxed = shop with { Tills = [till with { Payments = [new("Gotovina", true, 1_200)], Vat = [new("20%", 20, 1_100, 183.33m)] }] };
        Assert.Contains("po stopama PDV-a", Assert.Single(Reports.Create(ReportKind.Takings, Given.Day, [taxed]).Single().Warnings));
    }

    [Fact]
    public void The_summary_equals_the_reports_of_the_shops()
    {
        var shops = new DemoSource().Read(Given.Day);
        var summary = Reports.Create(ReportKind.Summary, Given.Day, shops).Single();
        var contracts = Reports.Create(ReportKind.Contracts, Given.Day, shops);
        var takings = Reports.Create(ReportKind.Takings, Given.Day, shops);
        foreach (var (group, i) in Lines(summary).Groups.Select((g, i) => (g.Rows[0].Cells, i)))
        {
            Assert.Equal(Given.Number(Fact(contracts[i], "Ugovora")), Given.Number(group[1].Text));
            Assert.Equal(contracts[i].Sections[^1] is Pair p ? p.Left.Sum!.Cells[2].Text : "0,00", group[2].Text);
            Assert.Equal(takings[i].Sections[0] is Table t ? t.Sum!.Cells[^1].Text : "–", group[3].Text);
        }
        Assert.Equal(Lines(summary).Groups.Sum(g => Given.Number(g.Rows[0].Cells[2].Text)), Given.Number(Lines(summary).Sum!.Cells[2].Text));
        // Wednesday: the demo till of shop 4 is 500 short, and the manager sees it too.
        Assert.Contains(summary.Warnings, w => w.StartsWith("Prodavnica 4") && w.Contains("500,00"));
    }

    [Fact]
    public void One_negative_part_removes_every_share()
    {
        var report = Given.Contracts(Given.Contract("1", "Ana", Given.Line(150)), Given.Contract("2", "Vera", Given.Line(150)), Given.Contract("3", "Iva", Given.Line(-100)));
        Assert.All(Totals(report).Left.Groups, g => Assert.Equal("–", g.Rows[0].Cells[3].Text));
        Assert.Equal(["50%", "50%"], Totals(Given.Contracts(Given.Contract("1", "Ana", Given.Line(150)), Given.Contract("2", "Vera", Given.Line(150)))).Left.Groups.Select(g => g.Rows[0].Cells[3].Text));
    }

    [Fact]
    public void Tills_are_added_up_as_they_are_shown()
    {
        TillDay Till(string name) => new(name, 10.004m, [new("Gotovina", true, 10.004m)], [new("20%", 20, 10.004m, 1.667m)]);
        var report = Reports.Create(ReportKind.Takings, Given.Day, [Given.Shop() with { Tills = [Till("1"), Till("2"), Till("3")] }]).Single();
        Assert.Equal("30,00", Lines(report).Sum!.Cells[^1].Text);
        Assert.Equal(["Ukupno", "24,99", "5,01", "30,00"], Totals(report).Right.Sum!.Cells.Select(c => c.Text));
        Assert.Equal("Zbir kasa pre zaokruživanja razlikuje se za 0,01 RSD.", Assert.Single(report.Warnings));

        // A difference that cannot be seen on the paper is not a warning about 0,00.
        TillDay hidden = new("1", 100.003m, [new("Gotovina", true, 100)], [new("20%", 20, 100, 16.665m)]);
        report = Reports.Create(ReportKind.Takings, Given.Day, [Given.Shop() with { Tills = [hidden] }]).Single();
        Assert.Empty(report.Warnings);
        Assert.Equal(["20%", "83,33", "16,67", "100,00"], Totals(report).Right.Groups[0].Rows[0].Cells.Select(c => c.Text));
    }

    [Theory]
    [InlineData(0, "-200,00")]
    [InlineData(198.99, "-1,01")]
    [InlineData(199, null)]
    [InlineData(201.0033, null)]
    [InlineData(201, null)]
    public void Tax_far_from_its_rate_is_reported(double vat, string? difference)
    {
        TillDay till = new("Kasa 1", 1_200, [new("Gotovina", true, 1_200)], [new("20%", 20, 1_200, (decimal)vat)]);
        var warnings = Reports.Create(ReportKind.Takings, Given.Day, [Given.Shop() with { Tills = [till] }]).Single().Warnings;
        Assert.Equal(difference is null ? [] : [$"Kasa 1: PDV po stopi 20% odstupa od računskog za {difference} RSD."], warnings);
    }

    [Fact]
    public void Without_a_till_there_is_a_dash_and_not_a_zero()
    {
        var shop = Given.Shop(Given.Contract("1", "Ana", Given.Line(100)));
        var takings = Reports.Create(ReportKind.Takings, Given.Day, [shop]).Single();
        Assert.Equal(["–", "–", "–", "0"], takings.Facts.Select(f => f.Value));
        Assert.Contains("pazar nije evidentiran", Assert.Single(takings.Warnings));
        var summary = Reports.Create(ReportKind.Summary, Given.Day, [shop]).Single();
        Assert.Equal("–", Fact(summary, "Pazar"));
        Assert.Equal(["Ukupno", "1", "100,00", "–", "–", "1 od 1"], Lines(summary).Sum!.Cells.Select(c => c.Text));
        Assert.Contains("pazar nije evidentiran", Assert.Single(summary.Warnings));
    }

    [Fact]
    public void A_difference_that_only_rounding_makes_says_so()
    {
        TillDay till = new("1", 100, [new("Gotovina", true, 33.3334m), new("Kartica", false, 33.3333m), new("Ček", false, 33.3333m)], [new("20%", 20, 100, 16.67m)]);
        Assert.EndsWith("razlika 0,01 RSD, samo zbog zaokruživanja.", Assert.Single(Reports.Create(ReportKind.Takings, Given.Day, [Given.Shop() with { Tills = [till] }]).Single().Warnings));
    }

    [Fact]
    public void The_summary_repeats_what_the_reports_of_the_shops_warn_about()
    {
        var shop = Given.Shop(Given.Contract("1", "Ana", Given.Line(10.004m), Given.Line(10.004m), Given.Line(10.004m)), Given.Contract("2", "Ana", Given.Line(5)) with { Cancelled = true });
        var warnings = Reports.Create(ReportKind.Summary, Given.Day, [shop]).Single().Warnings;
        // Cancelled contract, rounding, and contracts without takings.
        Assert.Equal(3, warnings.Count);
        Assert.All(warnings, w => Assert.StartsWith("Prodavnica: ", w));
    }

    [Fact]
    public void A_term_that_disagrees_with_the_delivery_date_is_named()
    {
        var report = Given.Contracts(Given.Contract("1", "Ana", Given.Line(1)), Given.Contract("2", "Ana", Given.Line(1)) with { TermDays = 14, Delivery = Given.Day.AddDays(20) });
        Assert.Equal("Rok u danima i datum isporuke se ne slažu: 2.", Assert.Single(report.Warnings));
    }

    [Fact]
    public void A_price_keeps_the_decimals_that_explain_the_value()
    {
        var report = Given.Contracts(Given.Contract("1", "Ana", new SaleLine("1", "Sto", "", " ", 7, 92.4907m, 647.4350m)));
        Assert.Equal("7 × 92,4907", Lines(report).Groups[0].Rows[0].Cells[2].Text);
        Assert.Equal("Bez dobavljača", Totals(report).Right.Groups[0].Rows[0].Cells[0].Text);
    }

    [Theory]
    [InlineData("1234567.005", "1.234.567,01")]
    [InlineData("-0.005", "-0,01")]
    [InlineData("0", "0,00")]
    public void Money_is_written_the_Serbian_way(string value, string expected) =>
        Assert.Equal(expected, Written.Money(decimal.Parse(value, System.Globalization.CultureInfo.InvariantCulture)));
}
