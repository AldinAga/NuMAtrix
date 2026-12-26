using NexORIS.Branding;
using NexORIS.Core;
using SkiaSharp;

namespace NexORIS.Reports;

/// <summary>
/// Draws a report as an A4 PDF in the look approved for internal documents (docs/branding/DOCUMENT-CATALOG.md).
/// Measures are the ones of Paper.xaml in the white-label prototype: pixels at 96 dots per inch.
/// Pages are first collected as lists of drawing steps, because a footer needs the number of pages.
/// </summary>
public sealed class Paper : IDisposable
{
    private const float Width = 794, Height = 1123, Side = 52, Top = 44, Bottom = Height - 44 - 32, Inner = Width - 2 * Side;
    private const float TextSize = 12, NoteSize = 11, ColumnGap = 8;
    private static readonly SKColor Ink = SKColor.Parse("#1C1A20"), Soft = OnWhite(Ink, 0.72f), Hair = OnWhite(Ink, 0.14f);

    private readonly BrandProfile brand;
    private readonly SKColor primary, tint;
    private readonly SKTypeface book, medium, bold;
    private readonly SKImage? logo;

    public Paper(BrandProfile brand, string assets)
    {
        this.brand = brand;
        primary = SKColor.Parse(brand.Palette.Primary);
        tint = OnWhite(primary, 0.08f);
        // A family that does not ship with the program would look different on every server, so it is not used.
        var family = brand.Typography.Usable().FirstOrDefault(f => Directory.Exists(Path.Combine(assets, "fonts", f.ToLowerInvariant()))) ?? "Nunito";
        SKTypeface Face(string weight) => SKTypeface.FromFile(Path.Combine(assets, "fonts", family.ToLowerInvariant(), $"{family}-{weight}.ttf"))
            ?? throw new FileNotFoundException($"Font {family}-{weight} cannot be read");
        (book, medium, bold) = (Face("Regular"), Face("SemiBold"), Face("Bold"));
        if (brand.Documents.PdfShowLogo && brand.Assets.CompanyLogo is { } name)
            logo = SKImage.FromEncodedData(SafePath.Inside(Path.Combine(assets, "branding"), name) ?? throw new InvalidDataException($"Logo outside the asset folder: {name}"));
    }

    /// <param name="created">Goes into the properties of the file. The same report and time give the same bytes.</param>
    public byte[] Pdf(Report report, DateTimeOffset created, string sample = "")
    {
        var flow = new Flow();
        var spot = Heading(flow, report, sample);
        foreach (var section in report.Sections)
            spot = section switch
            {
                Table table => Draw(flow, table, spot, Side, Inner, 12),
                Pair pair => Draw(flow, pair, spot),
                Note note => Text(flow, note.Text, book, 14, Ink, spot, Side + 12, Inner - 24),
                _ => throw new NotSupportedException(section.GetType().Name),
            };
        Text(flow, report.Remark, book, NoteSize, Soft, new(spot.Page, spot.Y + 6), Side, Inner);

        using var stream = new MemoryStream();
        var metadata = new SKDocumentPdfMetadata { Title = $"{report.Title}, {report.Subtitle}", Author = brand.Identity.CompanyName ?? brand.Identity.ProductName, Creator = brand.Identity.ProductName, Producer = "Skia", Creation = created.UtcDateTime, Modified = created.UtcDateTime, RasterDpi = 300, EncodingQuality = 101 };
        using (var document = SKDocument.CreatePdf(stream, metadata))
        {
            foreach (var (steps, index) in flow.Pages.Select((p, i) => (p, i)))
            {
                var canvas = document.BeginPage(Width * 0.75f, Height * 0.75f);
                canvas.Scale(0.75f);
                foreach (var step in steps)
                    step(canvas);
                var footer = brand.Expand(brand.Documents.ReportFooter, "sr-Latn-RS", page: index + 1, pages: flow.Pages.Count) ?? "";
                Write(canvas, footer, book, NoteSize, Soft, Width / 2, Height - 44 - 4, SKTextAlign.Center);
                document.EndPage();
            }
            document.Close();
        }
        return stream.ToArray();
    }

    private readonly record struct Spot(int Page, float Y);

    private sealed class Flow
    {
        public List<List<Action<SKCanvas>>> Pages { get; } = [[]];
        public void Add(int page, Action<SKCanvas> step)
        {
            while (Pages.Count <= page)
                Pages.Add([]);
            Pages[page].Add(step);
        }
    }

    private static Spot Later(Spot a, Spot b) => (a.Page, a.Y).CompareTo((b.Page, b.Y)) >= 0 ? a : b;

    private Spot Heading(Flow flow, Report report, string sample)
    {
        // The logo takes 230 on the left; a long subtitle goes on below instead of over it.
        var subtitle = Wrap(report.Subtitle, book, TextSize, Inner - 250);
        var more = (subtitle.Count - 1) * LineHeight(book, TextSize);
        flow.Add(0, canvas =>
        {
            if (logo is not null)
            {
                var scale = Math.Min(230f / logo.Width, 36f / logo.Height);
                var box = SKRect.Create(Side, Top + 5, logo.Width * scale, logo.Height * scale);
                canvas.DrawImage(logo, box, new SKSamplingOptions(SKCubicResampler.Mitchell));
            }
            else
                Write(canvas, brand.Identity.CompanyName ?? brand.Identity.ProductName, medium, 24, primary, Side, Top + 28);
            Write(canvas, report.Title, bold, 20, Ink, Width - Side, Top + 20, SKTextAlign.Right);
            foreach (var (line, i) in subtitle.Select((l, i) => (l, i)))
                Write(canvas, line, book, TextSize, Ink, Width - Side, Top + 42 + i * LineHeight(book, TextSize), SKTextAlign.Right);
            Fill(canvas, primary, Side, Top + 60 + more, Inner, 2);
            if (sample != "")
                Write(canvas, sample, book, NoteSize, Soft, Width - Side, Top + 78 + more, SKTextAlign.Right);
        });
        var (page, y) = (0, Top + more + (sample == "" ? 74 : 90));

        if (report.Warnings.Count > 0)
        {
            // A frame, a sign and words, so that a warning is not carried by color alone. Many warnings go on in a frame on the next page.
            var lines = report.Warnings.SelectMany(w => Wrap("! " + w, medium, TextSize, Inner - 36)).ToList();
            var step = LineHeight(medium, TextSize);
            while (lines.Count > 0)
            {
                var part = lines.Take(Math.Max(1, (int)((Bottom - y - 16) / step))).ToList();
                lines.RemoveRange(0, part.Count);
                var (start, high) = (y, part.Count * step + 16);
                flow.Add(page, canvas =>
                {
                    using var paint = new SKPaint { Color = Ink, IsStroke = true, StrokeWidth = 1.5f, IsAntialias = true };
                    canvas.DrawRoundRect(SKRect.Create(Side + 1, start, Inner - 2, high), brand.Corners.Small, brand.Corners.Small, paint);
                    foreach (var (line, i) in part.Select((l, i) => (l, i)))
                        Write(canvas, line, medium, TextSize, Ink, Side + 18, start + 8 + i * step + Ascent(medium, TextSize));
                });
                (page, y) = lines.Count > 0 ? (page + 1, Top) : (page, y + high + 12);
            }
        }

        if (y + 66 > Bottom)
            (page, y) = (page + 1, Top);
        var facts = y;
        flow.Add(page, canvas =>
        {
            Rounded(canvas, tint, SKRect.Create(Side, facts, Inner, 66), brand.Corners.Control);
            var step = (Inner - 36) / 4;
            foreach (var (fact, i) in report.Facts.Select((f, i) => (f, i)))
            {
                Write(canvas, fact.Label, book, NoteSize, Soft, Side + 18 + i * step, facts + 23);
                Write(canvas, fact.Value, bold, Fit(fact.Value, bold, 19, step - ColumnGap), Ink, Side + 18 + i * step, facts + 48);
            }
        });
        return new(page, y + 86);
    }

    private Spot Text(Flow flow, string text, SKTypeface face, float size, SKColor color, Spot spot, float x, float width)
    {
        var (page, y) = spot;
        foreach (var line in Wrap(text, face, size, width))
        {
            if (y + LineHeight(face, size) > Bottom)
                (page, y) = (page + 1, Top);
            var baseline = y + Ascent(face, size);
            flow.Add(page, canvas => Write(canvas, line, face, size, color, x, baseline));
            y += LineHeight(face, size);
        }
        return new(page, y + 12);
    }

    /// <summary>Two tables side by side. On a page that only one of them reaches, it takes the whole width.</summary>
    private Spot Draw(Flow flow, Pair pair, Spot spot)
    {
        const float half = Inner / 2 - 16, right = Side + Inner / 2 + 16;
        // A trial run tells where each one ends, before anything is drawn.
        var alone = Math.Min(Draw(new Flow(), pair.Left, spot, Side, half, 0).Page, Draw(new Flow(), pair.Right, spot, right, half, 0).Page);
        return Later(Draw(flow, pair.Left, spot, Side, half, 0, alone), Draw(flow, pair.Right, spot, right, half, 0, alone));
    }

    /// <param name="aloneAfter">On pages after this one nothing stands next to the table, so it takes the whole width.</param>
    private Spot Draw(Flow flow, Table table, Spot spot, float x, float width, float padding, int aloneAfter = int.MaxValue)
    {
        RowLayout Layout(float left, float room)
        {
            var rest = room - 2 * padding - table.Columns.Sum(c => c.Width);
            return new RowLayout(this, table.Columns, [.. table.Columns.Select(c => c.Width == 0 ? rest : c.Width)], left, room, padding);
        }
        var layout = Layout(x, width);
        var heading = (table.Title == "" ? 0 : 25) + layout.HeadHeight;

        Spot Head(Spot at, string more = " (nastavak)")
        {
            if (at.Page > aloneAfter && width < Inner)
                layout = Layout(x = Side, width = Inner);
            var (current, left, top) = (layout, x + padding, at.Y + (table.Title == "" ? 0 : 25));
            if (table.Title != "")
                flow.Add(at.Page, canvas => Write(canvas, table.Title + more, bold, 14, Ink, left, at.Y + 15));
            flow.Add(at.Page, canvas => current.DrawHead(canvas, top));
            return new(at.Page, top + layout.HeadHeight);
        }

        var groups = table.Groups.Select(layout.Split).ToList();
        // The room that a group needs below it to start here. A short group stays in one piece; the last one also keeps the total company.
        float Need(Group group)
        {
            var band = group.Head is { } head ? layout.Measure(head, true) + 8 : 0;
            var whole = band + group.Rows.Sum(r => layout.Measure(r, false)) + (table.Sum is { } total && group == groups[^1] ? layout.Measure(total, false) : 0);
            return whole < (Bottom - Top) / 3 ? whole : band + (group.Rows.Count > 0 ? layout.Measure(group.Rows[0], false) : 0);
        }

        var first = groups.Count == 0 ? 0 : Need(groups[0]);
        spot = Head(spot.Y + heading + first > Bottom && spot.Y > Top ? new(spot.Page + 1, Top) : spot, "");

        foreach (var group in groups)
        {
            void Band(string more)
            {
                if (group.Head is not { } row)
                    return;
                row = more == "" ? row : row with { Cells = [row.Cells[0], row.Cells[1] with { Text = row.Cells[1].Text + more }, .. row.Cells.Skip(2)] };
                var (page, y, current) = (spot.Page, spot.Y + 8, layout);
                flow.Add(page, canvas => current.Draw(canvas, row, y, true));
                spot = new(page, y + layout.Measure(row, true));
            }
            if (spot.Y + Need(group) > Bottom)
                spot = Head(new(spot.Page + 1, Top));
            Band("");
            foreach (var row in group.Rows)
            {
                if (spot.Y + layout.Measure(row, false) > Bottom)
                {
                    spot = Head(new(spot.Page + 1, Top));
                    Band(" (nastavak)");
                }
                var (page, y, current) = (spot.Page, spot.Y, layout);
                flow.Add(page, canvas => current.Draw(canvas, row, y, false));
                spot = new(page, y + layout.Measure(row, false));
            }
        }
        if (table.Sum is { } sum)
        {
            sum = sum with { Style = RowStyle.Bold, Line = false };
            if (spot.Y + layout.Measure(sum, false) > Bottom)
                spot = Head(new(spot.Page + 1, Top));
            var (page, y, current) = (spot.Page, spot.Y, layout);
            flow.Add(page, canvas => current.Draw(canvas, sum, y, false));
            spot = new(page, y + layout.Measure(sum, false));
        }
        return new(spot.Page, spot.Y + 24);
    }

    private sealed class RowLayout(Paper paper, IReadOnlyList<Column> columns, float[] widths, float x, float width, float padding)
    {
        private readonly bool under = columns.Any(c => c.Under != "");
        // A label comes from the data, for example the name of a means of payment, so it may need several lines.
        private readonly List<List<string>> labels = [.. columns.Select((c, i) => Wrap(c.Label, paper.medium, NoteSize, widths[i] - 6))];
        private float LabelHeight => labels.Max(l => l.Count) * LineHeight(paper.medium, NoteSize);
        public float HeadHeight => LabelHeight + (under ? LineHeight(paper.medium, NoteSize) : 0) + 6 + 2;

        public void DrawHead(SKCanvas canvas, float y)
        {
            var left = x + padding;
            foreach (var (column, i) in columns.Select((c, i) => (c, i)))
            {
                var (at, align) = column.Number ? (left + widths[i], SKTextAlign.Right) : (left, SKTextAlign.Left);
                foreach (var (line, row) in labels[i].Select((l, r) => (l, r)))
                    Write(canvas, line, paper.medium, NoteSize, Soft, at, y + row * LineHeight(paper.medium, NoteSize) + Ascent(paper.medium, NoteSize), align);
                Write(canvas, column.Under, paper.book, NoteSize, Soft, at, y + LabelHeight + Ascent(paper.book, NoteSize), align);
                left += widths[i];
            }
            Fill(canvas, paper.primary, x, y + HeadHeight - 1.5f, width, 1.5f);
        }

        private const int MostLines = 10;

        /// <summary>A row must fit on a page. A text or a note of more than ten lines goes on in rows of its own.</summary>
        public Group Split(Group group)
        {
            var head = group.Head is { } h ? Pieces(h).ToList() : [];
            return new(head.FirstOrDefault(), [.. head.Skip(1), .. group.Rows.SelectMany(Pieces)]);
        }

        private IEnumerable<Row> Pieces(Row row)
        {
            var cells = Cells(row).Select(c =>
            {
                var (face, size, _) = Look(row, c.Cell);
                return (c.Cell, Text: c.Number ? [c.Cell.Text] : Wrap(c.Cell.Text, face, size, c.Width - ColumnGap), Note: c.Cell.Note == "" ? [] : Wrap(c.Cell.Note, paper.book, NoteSize, c.Width - ColumnGap));
            }).ToList();
            var count = cells.Max(c => (Math.Max(c.Text.Count, c.Note.Count) + MostLines - 1) / MostLines);
            if (count == 1)
                return [row];
            static string Part(List<string> lines, int i) => string.Join(' ', lines.Skip(i * MostLines).Take(MostLines));
            return Enumerable.Range(0, count).Select(i => row with { Line = i == count - 1 && row.Line, Cells = [.. cells.Select(c => c.Cell with { Text = Part(c.Text, i), Note = Part(c.Note, i) })] });
        }

        private IEnumerable<(Cell Cell, bool Number, float Left, float Width)> Cells(Row row)
        {
            var (i, left) = (0, x + padding);
            foreach (var cell in row.Cells)
            {
                var span = widths.Skip(i).Take(cell.Span).Sum();
                // A cell over several columns takes the side of its last column.
                yield return (cell, columns[i + cell.Span - 1].Number, left, span);
                (i, left) = (i + cell.Span, left + span);
            }
        }

        private (SKTypeface Face, float Size, SKColor Color) Look(Row row, Cell cell) => row.Style == RowStyle.Small ? (paper.book, NoteSize, Soft) : (cell.Bold || row.Style == RowStyle.Bold ? paper.bold : paper.book, TextSize, Ink);

        private static float Space(Row row, bool band) => band ? 6 : row.Style == RowStyle.Small ? 1 : 5;

        public float Measure(Row row, bool band) => 2 * Space(row, band) + Cells(row).Max(c =>
        {
            var (face, size, _) = Look(row, c.Cell);
            if (c.Number)
                return LineHeight(face, size);
            var notes = c.Cell.Note == "" ? 0 : Wrap(c.Cell.Note, paper.book, NoteSize, c.Width - ColumnGap).Count;
            return Wrap(c.Cell.Text, face, size, c.Width - ColumnGap).Count * LineHeight(face, size) + notes * LineHeight(paper.book, NoteSize);
        });

        public void Draw(SKCanvas canvas, Row row, float y, bool band)
        {
            var high = Measure(row, band);
            if (band)
                Rounded(canvas, paper.tint, SKRect.Create(x, y, width, high), paper.brand.Corners.Small);
            else if (row.Line)
                Fill(canvas, Hair, x, y + high - 1, width, 1);
            foreach (var (cell, number, left, room) in Cells(row))
            {
                var (face, size, color) = Look(row, cell);
                var top = y + Space(row, band);
                if (number)
                {
                    // A figure is never cut or wrapped; one that is too long is written smaller.
                    Write(canvas, cell.Text, face, Fit(cell.Text, face, size, room - 4), color, left + room, top + Ascent(face, size), SKTextAlign.Right);
                    continue;
                }
                foreach (var line in Wrap(cell.Text, face, size, room - ColumnGap))
                {
                    Write(canvas, line, face, size, color, left, top + Ascent(face, size));
                    top += LineHeight(face, size);
                }
                foreach (var line in cell.Note == "" ? [] : Wrap(cell.Note, paper.book, NoteSize, room - ColumnGap))
                {
                    Write(canvas, line, paper.book, NoteSize, Soft, left, top + Ascent(paper.book, NoteSize));
                    top += LineHeight(paper.book, NoteSize);
                }
            }
        }
    }

    private static List<string> Wrap(string text, SKTypeface face, float size, float width)
    {
        using var font = new SKFont(face, size);
        var lines = new List<string>();
        var line = "";
        foreach (var word in text.Split((char[]?)null, StringSplitOptions.RemoveEmptyEntries))
        {
            var rest = word;
            if (line != "" && font.MeasureText($"{line} {rest}") <= width)
            {
                line = $"{line} {rest}";
                continue;
            }
            if (line != "")
                lines.Add(line);
            // A word longer than the line, such as a code without spaces, is broken instead of cut off.
            while (font.MeasureText(rest) > width && rest.Length > 1)
            {
                var count = rest.Length - 1;
                while (count > 1 && (font.MeasureText(rest[..count]) > width || char.IsLowSurrogate(rest[count])))
                    count--;
                lines.Add(rest[..count]);
                rest = rest[count..];
            }
            line = rest;
        }
        lines.Add(line);
        return lines;
    }

    private static float Fit(string text, SKTypeface face, float size, float room)
    {
        using var font = new SKFont(face, size);
        return size * Math.Min(1, room / Math.Max(1, font.MeasureText(text)));
    }

    private static float Ascent(SKTypeface face, float size) { using var font = new SKFont(face, size); return -font.Metrics.Ascent; }

    private static float LineHeight(SKTypeface face, float size) { using var font = new SKFont(face, size); return font.Metrics.Descent - font.Metrics.Ascent; }

    private static void Write(SKCanvas canvas, string text, SKTypeface face, float size, SKColor color, float x, float baseline, SKTextAlign align = SKTextAlign.Left)
    {
        if (text == "")
            return;
        using var font = new SKFont(face, size) { Subpixel = true };
        using var paint = new SKPaint { Color = color, IsAntialias = true };
        canvas.DrawText(text, x, baseline, align, font, paint);
    }

    private static void Fill(SKCanvas canvas, SKColor color, float x, float y, float width, float height)
    {
        using var paint = new SKPaint { Color = color };
        canvas.DrawRect(x, y, width, height, paint);
    }

    private static void Rounded(SKCanvas canvas, SKColor color, SKRect box, float radius)
    {
        using var paint = new SKPaint { Color = color, IsAntialias = true };
        radius = Math.Min(radius, box.Height / 2);
        canvas.DrawRoundRect(box, radius, radius, paint);
    }

    private static SKColor OnWhite(SKColor color, float share)
    {
        byte Mix(byte part) => (byte)Math.Round(255 - (255 - part) * share);
        return new(Mix(color.Red), Mix(color.Green), Mix(color.Blue));
    }

    public void Dispose()
    {
        logo?.Dispose();
        book.Dispose();
        medium.Dispose();
        bold.Dispose();
    }
}
