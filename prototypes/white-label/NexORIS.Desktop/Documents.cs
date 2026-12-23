using System.Windows;

namespace NexORIS.Desktop;

/// <summary>The parts that every document is put together from. A new kind of document is new data, never a new layout.</summary>
public sealed record Fact(string Label, string Value);

public sealed record Party(string Role, string Name, IReadOnlyList<string> Lines);

/// <summary>A cell already knows its width, because rows of one table are laid out one by one. Numbers never wrap, so a number that does not fit is found by the tests.</summary>
public sealed record Cell(string Text, string Note, double Width, bool Number)
{
    public TextAlignment Align => Number ? TextAlignment.Right : TextAlignment.Left;
    /// <summary>Keeps a text away from the number that follows it.</summary>
    public Thickness Gap => new(0, 0, Number ? 0 : TableSection.Gap, 0);
    public TextWrapping Wrapping => Number ? TextWrapping.NoWrap : TextWrapping.Wrap;
}

/// <param name="Width">Zero for the one column that takes the space the others leave.</param>
public sealed record Column(string Label, double Width = 0, bool Number = false);

public abstract record Section(string Title);

public sealed record TextSection(string Title, string Text) : Section(Title);

public sealed record TableSection(string Title, IReadOnlyList<Cell> Head, IReadOnlyList<IReadOnlyList<Cell>> Rows, IReadOnlyList<Cell> Sum) : Section(Title)
{
    /// <summary>Margins, the border of the page and the padding of the table take the rest.</summary>
    private const double Around = 138;
    public const double Gap = 8;

    /// <param name="rows">One text for each column. A line break separates the name from the note under it.</param>
    public static TableSection Of(string title, Column[] columns, IEnumerable<string[]> rows, string[]? sum = null, bool wide = false)
    {
        var rest = (wide ? SampleDocument.LongSide : SampleDocument.ShortSide) - Around - columns.Sum(c => c.Width);
        IReadOnlyList<Cell> Cells(string[] texts) => [.. columns.Zip(texts, (c, text) =>
        {
            var parts = text.Split('\n', 2);
            return new Cell(parts[0], parts.Length > 1 ? parts[1] : "", (c.Width == 0 ? rest : c.Width) - (c.Number ? 0 : Gap), c.Number);
        })];
        return new(title, Cells([.. columns.Select(c => c.Label)]), [.. rows.Select(Cells)], sum is null ? [] : Cells(sum));
    }
}

/// <param name="Internal">Stays in the company: small logo and more room. Everything else carries the full letterhead.</param>
/// <param name="Wide">The page lies on its side, for tables with many amounts.</param>
public sealed record SampleDocument(string Id, string Group, string Title, bool Internal = false, bool Wide = false)
{
    /// <summary>A4 at 96 dots per inch.</summary>
    public const double ShortSide = 794, LongSide = 1123;
    public double PageWidth => Wide ? LongSide : ShortSide;
    public double PageHeight => Wide ? ShortSide : LongSide;
    public string Subtitle { get; init; } = "";
    public IReadOnlyList<Fact> Facts { get; init; } = [];
    public IReadOnlyList<Party> Parties { get; init; } = [];
    public IReadOnlyList<Section> Sections { get; init; } = [];
    public IReadOnlyList<Fact> Notes { get; init; } = [];
    public IReadOnlyList<Fact> Sums { get; init; } = [];
    /// <summary>The one amount that the reader looks for.</summary>
    public Fact? Main { get; init; }
    public string Remark { get; init; } = "";
    /// <summary>A warning that must be at least twice as large as the data, also the total.</summary>
    public string Mark { get; init; } = "";
    /// <summary>What belongs in the place of a code. A sample never carries a code that can be scanned.</summary>
    public string Code { get; init; } = "";
    /// <summary>Closes the part that the law sets. What follows it is not part of the receipt.</summary>
    public string Ending { get; init; } = "";
    public string AfterEnding { get; init; } = "";
    public IReadOnlyList<string> Signatures { get; init; } = [];

    public Visibility FactsVisibility => Show(Facts.Count > 0);
    public Visibility PartiesVisibility => Show(Parties.Count > 0);
    public Visibility TotalsVisibility => Show(Main is not null || Notes.Count > 0 || Remark.Length > 0);
    public Visibility MainVisibility => Show(Main is not null);
    public Visibility RemarkVisibility => Show(Remark.Length > 0);
    public Visibility MarkVisibility => Show(Mark.Length > 0);
    public Visibility CodeVisibility => Show(Code.Length > 0);
    public Visibility EndingVisibility => Show(Ending.Length > 0);
    public Visibility SignaturesVisibility => Show(Signatures.Count > 0);
    /// <summary>Room to sign; a page on its side is shorter.</summary>
    public Thickness SignatureSpace => new(0, Wide ? 40 : 64, 0, 0);
    /// <summary>Screen readers announce a row of a list by this text.</summary>
    public override string ToString() => Title;
    private static Visibility Show(bool yes) => yes ? Visibility.Visible : Visibility.Collapsed;
}
