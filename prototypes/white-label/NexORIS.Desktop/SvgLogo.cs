using System.Globalization;
using System.IO;
using System.Windows;
using System.Windows.Media;
using System.Xml.Linq;

namespace NexORIS.Desktop;

/// <summary>
/// Draws the subset of SVG that the validator lets through: paths with fill, stroke and transform.
/// Colors and proportions come from the file and are not touched.
/// </summary>
internal static class SvgLogo
{
    public static DrawingImage Load(string file)
    {
        var svg = XDocument.Load(file).Root!;
        var box = Rect.Parse(((string)svg.Attribute("viewBox")!).Replace(' ', ','));
        var group = new DrawingGroup();
        // A transparent frame keeps the clear space of the original.
        group.Children.Add(new GeometryDrawing(Brushes.Transparent, null, new RectangleGeometry(box)));
        foreach (var path in svg.Descendants().Where(e => e.Name.LocalName == "path"))
            group.Children.Add(Draw(path));
        group.Freeze();
        return new DrawingImage(group);
    }

    private static DrawingGroup Draw(XElement path)
    {
        string? Value(string name) => (string?)path.AncestorsAndSelf().Select(e => e.Attribute(name)).FirstOrDefault(a => a is not null);
        Brush? Paint(string? color) => color is null or "none" ? null : new SolidColorBrush((Color)ColorConverter.ConvertFromString(color));
        var stroke = Paint(Value("stroke"));
        var pen = stroke is null ? null : new Pen(stroke, double.Parse(Value("stroke-width") ?? "1", CultureInfo.InvariantCulture))
        {
            StartLineCap = Value("stroke-linecap") == "round" ? PenLineCap.Round : PenLineCap.Flat,
            EndLineCap = Value("stroke-linecap") == "round" ? PenLineCap.Round : PenLineCap.Flat,
            LineJoin = Value("stroke-linejoin") == "round" ? PenLineJoin.Round : PenLineJoin.Miter,
        };
        // SVG fills with the nonzero rule, which is F1 in the WPF path syntax.
        var shape = new GeometryDrawing(Paint(Value("fill") ?? "#000000"), pen, Geometry.Parse("F1 " + (string)path.Attribute("d")!));
        var group = new DrawingGroup { Children = { shape } };
        if ((string?)path.Attribute("transform") is { } transform)
            group.Transform = Parse(transform);
        return group;
    }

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
