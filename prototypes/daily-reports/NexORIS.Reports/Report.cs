namespace NexORIS.Reports;

/// <summary>What a report says, without any layout. A new report is new data, never a new layout.</summary>
/// <param name="FileName">Without the extension.</param>
/// <param name="Warnings">What the reader must know before trusting the figures.</param>
public sealed record Report(string FileName, string Title, string Subtitle, IReadOnlyList<Fact> Facts, IReadOnlyList<string> Warnings, IReadOnlyList<Section> Sections, string Remark);

public sealed record Fact(string Label, string Value);

/// <param name="Width">Zero for the one column that takes the space the others leave.</param>
/// <param name="Under">Second line of the heading.</param>
public sealed record Column(string Label, float Width = 0, bool Number = false, string Under = "");

public abstract record Section;

/// <param name="Columns">Columns of the table.</param>
/// <param name="Groups">Rows that belong together. The first row of a group never stands alone at the bottom of a page.</param>
public sealed record Table(string Title, IReadOnlyList<Column> Columns, IReadOnlyList<Group> Groups, Row? Sum = null) : Section;

/// <summary>Two tables next to each other, each on its own way through the pages.</summary>
public sealed record Pair(Table Left, Table Right) : Section;

public sealed record Note(string Text) : Section;

/// <param name="Head">Shown on a tinted band and repeated when the group goes on to the next page.</param>
public sealed record Group(Row? Head, IReadOnlyList<Row> Rows);

public enum RowStyle { Normal, Small, Bold }

public sealed record Row(IReadOnlyList<Cell> Cells, RowStyle Style = RowStyle.Normal, bool Line = true)
{
    public static Row Of(params string[] texts) => new([.. texts.Select(t => new Cell(t))]);
}

/// <param name="Note">Smaller text under the main one.</param>
/// <param name="Span">How many columns the cell takes.</param>
public sealed record Cell(string Text, string Note = "", bool Bold = false, int Span = 1);
