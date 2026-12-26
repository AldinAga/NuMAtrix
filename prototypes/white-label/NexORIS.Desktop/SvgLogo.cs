using System.Globalization;
using System.IO;
using System.Windows;
using System.Windows.Media;
using System.Xml.Linq;

namespace NexORIS.Desktop;

/// <summary>
/// Draws the subset of SVG that the validator lets through: groups, paths and rectangles with fill, stroke and transform.
/// Colors and proportions come from the file and are not touched.
/// </summary>
internal static class SvgLogo
{
    public static DrawingImage Load(string file)
    {
        var svg = XDocument.Load(file).Root!;
        var box = Rect.Parse(((string)svg.Attribute("viewBox")!).Replace(' ', ','));
        var drawing = Draw(svg);
        // A transparent frame keeps the clear space of the original.
        drawing.Children.Insert(0, new GeometryDrawing(Brushes.Transparent, null, new RectangleGeometry(box)));
        if (!double.IsFinite(drawing.Bounds.Width + drawing.Bounds.Height))
            throw new FormatException("The drawing has no finite size");
        drawing.Freeze();
        return new DrawingImage(drawing);
    }

    private static DrawingGroup Draw(XElement element)
    {
        var group = new DrawingGroup();
        if (Shape(element) is { } shape)
            group.Children.Add(new GeometryDrawing(Paint(Value(element, "fill") ?? "#000000"), Stroke(element), shape));
        foreach (var child in element.Elements())
            group.Children.Add(Draw(child));
        if ((string?)element.Attribute("transform") is { } transform)
            group.Transform = Parse(transform);
        return group;
    }

    private static Geometry? Shape(XElement e) => e.Name.LocalName switch
    {
        // SVG fills with the nonzero rule, which is F1 in the WPF path syntax.
        "path" => Geometry.Parse("F1 " + (string)e.Attribute("d")!),
        "rect" => new RectangleGeometry(new Rect(Number(e, "x"), Number(e, "y"), Number(e, "width"), Number(e, "height")),
            Number(e, "rx", Number(e, "ry")), Number(e, "ry", Number(e, "rx"))),
        _ => null,
    };

    private static Pen? Stroke(XElement e) => Paint(Value(e, "stroke")) is not { } brush ? null
        : new Pen(brush, double.Parse(Value(e, "stroke-width") ?? "1", CultureInfo.InvariantCulture))
        {
            StartLineCap = Value(e, "stroke-linecap") == "round" ? PenLineCap.Round : PenLineCap.Flat,
            EndLineCap = Value(e, "stroke-linecap") == "round" ? PenLineCap.Round : PenLineCap.Flat,
            LineJoin = Value(e, "stroke-linejoin") == "round" ? PenLineJoin.Round : PenLineJoin.Miter,
        };

    private static string? Value(XElement e, string name) =>
        (string?)e.AncestorsAndSelf().Select(a => a.Attribute(name)).FirstOrDefault(a => a is not null);

    private static double Number(XElement e, string name, double fallback = 0) =>
        (string?)e.Attribute(name) is { } text ? double.Parse(text, CultureInfo.InvariantCulture) : fallback;

    private static SolidColorBrush? Paint(string? color) =>
        color is null or "none" ? null : new SolidColorBrush((Color)ColorConverter.ConvertFromString(color));

    private static MatrixTransform Parse(string text)
    {
        var matrix = Matrix.Identity;
        foreach (var part in text.Split(')', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries))
        {
            var pieces = part.Split('(');
            var n = pieces[1].Split([' ', ','], StringSplitOptions.RemoveEmptyEntries).Select(v => double.Parse(v, CultureInfo.InvariantCulture)).ToArray();
            matrix.Prepend(pieces[0].Trim() switch
            {
                "translate" => new Matrix(1, 0, 0, 1, n[0], n.Length > 1 ? n[1] : 0),
                "scale" => new Matrix(n[0], 0, 0, n.Length > 1 ? n[1] : n[0], 0, 0),
                "matrix" => new Matrix(n[0], n[1], n[2], n[3], n[4], n[5]),
                var other => throw new NotSupportedException($"SVG transform {other}"),
            });
        }
        return new MatrixTransform(matrix);
    }
}
