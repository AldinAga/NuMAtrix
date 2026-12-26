using UglyToad.PdfPig;

namespace NexORIS.Reports.Tests;

public class PaperTests
{
    private static readonly Paper Paper = new(Setup.Brand("numanovic"), Setup.Assets);

    private static IEnumerable<string> Texts(Report report)
    {
        static IEnumerable<string> Of(Table t) => [t.Title, .. t.Columns.Select(c => c.Label), .. t.Groups.SelectMany(g => g.Rows.Append(g.Head ?? Row.Of())).Append(t.Sum ?? Row.Of()).SelectMany(r => r.Cells).SelectMany(c => new[] { c.Text, c.Note })];
        return [report.Title, report.Subtitle, report.Remark, .. report.Warnings, .. report.Facts.SelectMany(f => new[] { f.Label, f.Value }),
            .. report.Sections.SelectMany(s => s switch { Table t => Of(t), Pair p => Of(p.Left).Concat(Of(p.Right)), Note n => [n.Text], _ => [] })];
    }

    [Fact]
    public void Every_text_of_every_report_reaches_the_paper()
    {
        var shops = new DemoSource().Read(Given.Day);
        foreach (var report in Enum.GetValues<ReportKind>().SelectMany(k => Reports.Create(k, Given.Day, shops, "Čćžšđ ČĆŽŠĐ")))
        {
            var paper = Given.TextOf(Paper.Pdf(report, Given.Made));
            Assert.All(Texts(report), text => Assert.Contains(Given.Packed(text), paper));
        }
    }

    private static void InsideThePages(byte[] file)
    {
        using var pdf = PdfDocument.Open(file);
        foreach (var page in pdf.GetPages())
        {
            Assert.All(page.Letters, l => Assert.InRange(l.BoundingBox.Left, 38, page.Width));
            Assert.All(page.Letters, l => Assert.InRange(l.BoundingBox.Right, 0, page.Width - 38));
            Assert.All(page.Letters, l => Assert.InRange(l.BoundingBox.Bottom, 30, page.Height - 30));
            // Between the footer and the content nothing may stand.
            Assert.DoesNotContain(page.Letters, l => l.BoundingBox.Bottom is > 46 and < 54);
            var footer = Given.Packed(string.Concat(page.Letters.Where(l => l.BoundingBox.Bottom < 46).Select(l => l.Value)));
            Assert.Equal($"NUMANOVIĆ|Numatrix|{page.Number}/{pdf.NumberOfPages}", footer);
        }
    }

    [Fact]
    public void Very_long_content_goes_on_over_several_pages_without_a_loss()
    {
        var words = string.Join(' ', Enumerable.Range(1, 900).Select(i => $"reč{i}"));
        var warnings = Enumerable.Range(1, 120).Select(i => $"Prodavnica {i}: razlika {i},00 RSD.").ToList();
        var report = Given.Contracts(Given.Contract("1", "Ana", Given.Line(1, name: words, note: words)), Given.Contract("2", words, Given.Line(1, note: words))) with { Warnings = warnings };
        var file = Paper.Pdf(report, Given.Made);
        InsideThePages(file);
        var text = Given.TextOf(file);
        Assert.All(warnings, w => Assert.Contains(Given.Packed(w), text));
        Assert.Contains("reč900", text);
        Assert.Contains("Ukupno,RSD", text);
        for (var i = 1; i <= 900; i++)
            Assert.True(text.Split($"reč{i}").Length > 4, $"word {i} is not on the paper four times");
    }

    /// <summary>Letters of different texts may not lie on each other.</summary>
    [Fact]
    public void Long_names_from_the_data_do_not_print_over_each_other()
    {
        Payment[] payments = [new("Administrativna zabrana", false, 1), new("Čekovi građana na rate", false, 1), new("Instant plaćanje mobilnim telefonom", false, 1), new("Gotovina", true, 1), new("Platna kartica", false, 1)];
        var name = "Prodavnica sa veoma dugačkim nazivom u tržnom centru na obilaznici, drugi sprat, lokal broj dvadeset sedam";
        var shop = Given.Shop() with { Shop = name, Tills = [new("Kasa 1", 5, payments, [new("20%", 20, 5, 0.83m)])] };
        var file = Paper.Pdf(Reports.Create(ReportKind.Takings, Given.Day, [shop]).Single(), Given.Made);
        InsideThePages(file);
        using var pdf = PdfDocument.Open(file);
        var letters = pdf.GetPage(1).Letters.Where(l => l.Value.Trim() != "").ToList();
        foreach (var (a, i) in letters.Select((l, i) => (l.BoundingBox, i)))
            foreach (var b in letters.Skip(i + 1).Select(l => l.BoundingBox))
                Assert.False(Math.Min(a.Right, b.Right) - Math.Max(a.Left, b.Left) > 1.5 && Math.Min(a.Top, b.Top) - Math.Max(a.Bottom, b.Bottom) > 1.5, $"letters overlap at {a}");
        // The logo ends 230 pixels, 172 points, from the left margin.
        Assert.DoesNotContain(letters, l => l.BoundingBox.Bottom > pdf.GetPage(1).Height - 72 && l.BoundingBox.Left < 39 + 173);
    }

    /// <summary>Asked for by the owner: a column with nothing next to it does not stay narrow on the right.</summary>
    [Theory]
    [InlineData(40, 1)] // the right table goes on
    [InlineData(1, 60)] // the left table goes on
    public void A_table_that_goes_on_alone_takes_the_whole_width(int suppliers, int sellers)
    {
        var lines = Enumerable.Range(1, suppliers).Select(i => Given.Line(i, $"{i}", $"Dobavljač {i}")).ToArray();
        var contracts = Enumerable.Range(1, sellers).Select(i => Given.Contract($"{i}", $"Prodavac {i}", lines)).ToArray();
        var file = Paper.Pdf(Given.Contracts(contracts), Given.Made);
        InsideThePages(file);
        using var pdf = PdfDocument.Open(file);
        var last = pdf.GetPages().Last();
        var text = Given.Packed(string.Concat(last.Letters.Select(l => l.Value)));
        Assert.Contains(suppliers > sellers ? "Podobavljaču(nastavak)" : "Poprodavcu(nastavak)", text);
        Assert.DoesNotContain(suppliers > sellers ? "Poprodavcu" : "Podobavljaču", text);
        var content = last.Letters.Where(l => l.BoundingBox.Bottom > 54 && l.Value.Trim() != "").ToList();
        Assert.InRange(content.Min(l => l.BoundingBox.Left), 38, 42);
        Assert.InRange(content.Max(l => l.BoundingBox.Right), last.Width - 42, last.Width - 38);
    }

    [Fact]
    public void A_heading_never_stands_alone_at_the_end_of_a_page()
    {
        for (var count = 1; count < 45; count++)
        {
            using var pdf = PdfDocument.Open(Paper.Pdf(Given.Contracts(Given.Contract("1", "Ana", [.. Enumerable.Range(1, count).Select(i => Given.Line(i, $"{i}", supplier: "D"))])), Given.Made));
            foreach (var page in pdf.GetPages())
            {
                var text = Given.Packed(string.Concat(page.Letters.Select(l => l.Value)));
                if (text.Contains("Poprodavcu") && !text.Contains("Poprodavcu(nastavak)"))
                    Assert.Contains("Ana1", text[text.IndexOf("Poprodavcu")..]);
            }
        }
    }

    [Fact]
    public void Nothing_leaves_the_page_or_covers_the_footer()
    {
        var name = string.Join(' ', Enumerable.Repeat("Garnitura", 40));
        var lines = Enumerable.Range(1, 90).Select(i => Given.Line(999_999_999_999.99m, $"{i:000}", $"Dobavljač {i % 7}", name: i % 9 == 0 ? name : "Sto", note: i % 11 == 0 ? new string('X', 400) : "")).ToArray();
        var report = Given.Contracts(Given.Contract("1", "Ana", lines), Given.Contract("2", name, Given.Line(1)));
        InsideThePages(Paper.Pdf(report, Given.Made));
    }

    [Fact]
    public void A_contract_that_goes_on_says_so_on_the_next_page()
    {
        var report = Given.Contracts(Given.Contract("D-77", "Ana", [.. Enumerable.Range(1, 60).Select(i => Given.Line(i, $"{i}"))]));
        using var pdf = PdfDocument.Open(Paper.Pdf(report, Given.Made));
        var second = Given.Packed(string.Concat(pdf.GetPage(2).Letters.Select(l => l.Value)));
        Assert.Contains("D-77Kupac(nastavak)", second);
        Assert.Contains("Šifra", second);
    }

    [Fact]
    public void The_same_report_gives_the_same_bytes()
    {
        var report = Reports.Create(ReportKind.Contracts, Given.Day, new DemoSource().Read(Given.Day)).First();
        Assert.Equal(Paper.Pdf(report, Given.Made), Paper.Pdf(report, Given.Made));
    }

    [Fact]
    public void Brand_comes_from_the_profile_and_the_company_edition_hides_the_platform()
    {
        var report = Given.Contracts();
        Assert.DoesNotContain("NexORIS", Given.TextOf(Paper.Pdf(report, Given.Made)));
        using var pdf = PdfDocument.Open(Paper.Pdf(report, Given.Made));
        Assert.Equal(("NUMANOVIĆ", "Numatrix"), (pdf.Information.Author, pdf.Information.Creator));
        using var other = new Paper(Setup.Brand("nexoris"), Setup.Assets);
        Assert.DoesNotContain("NUMANOVI", Given.TextOf(other.Pdf(report, Given.Made)));
    }
}
