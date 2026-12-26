using System.Text.RegularExpressions;
using System.Xml;

namespace NexORIS.Branding;

/// <summary>
/// Lets through only what the client draws: groups, paths and rectangles with plain numbers and #RRGGBB colors.
/// Everything is an allow-list, because a logo is a file from outside that every client of the company opens.
/// </summary>
internal static partial class SafeSvg
{
    private const int MaxDepth = 32, MaxElements = 5_000, MaxCharacters = 1_000_000;

    public static string? Problem(string file)
    {
        try
        {
            using var reader = XmlReader.Create(file, new XmlReaderSettings { DtdProcessing = DtdProcessing.Prohibit, XmlResolver = null, MaxCharactersInDocument = MaxCharacters });
            var elements = 0;
            while (reader.Read())
            {
                if (reader.NodeType == XmlNodeType.ProcessingInstruction)
                    return "processing instruction is not allowed";
                if (reader.NodeType != XmlNodeType.Element)
                    continue;
                if (reader.Depth > MaxDepth || ++elements > MaxElements)
                    return "too complex";
                if (elements == 1 != (reader.LocalName == "svg"))
                    return "must have one svg element, at the top";
                if (reader.LocalName is not ("svg" or "g" or "path" or "rect" or "title" or "desc"))
                    return $"element {reader.LocalName} is not allowed";
                if (Attributes(reader) is { } problem)
                    return problem;
            }
            return null;
        }
        catch (XmlException e)
        {
            return "not valid XML, line " + e.LineNumber;
        }
        catch (IOException)
        {
            return "cannot be read";
        }
    }

    private static string? Attributes(XmlReader reader)
    {
        var element = reader.LocalName;
        string[] required = element switch { "svg" => ["viewBox"], "path" => ["d"], "rect" => ["width", "height"], _ => [] };
        if (required.FirstOrDefault(name => reader.GetAttribute(name) is null) is { } missing)
            return $"{element} without {missing}";
        while (reader.MoveToNextAttribute())
        {
            var allowed = reader.Prefix == "xmlns" || reader.Name switch
            {
                "xmlns" or "role" or "aria-label" or "aria-labelledby" or "id" => true,
                "fill" or "stroke" => Color().IsMatch(reader.Value),
                "viewBox" => ViewBox().IsMatch(reader.Value),
                "d" => PathData().IsMatch(reader.Value) && !LongNumber().IsMatch(reader.Value),
                "transform" => Transform().IsMatch(reader.Value),
                "x" or "y" => Number().IsMatch(reader.Value),
                "width" or "height" or "rx" or "ry" or "stroke-width" => Number().IsMatch(reader.Value) && !reader.Value.StartsWith('-'),
                "stroke-linecap" or "stroke-linejoin" => reader.Value is "round" or "butt" or "miter",
                _ => false,
            };
            if (!allowed)
                return $"attribute {reader.Name} is not allowed or has a wrong value";
        }
        reader.MoveToElement();
        return null;
    }

    private const string N = @"[+-]?([0-9]{1,7}(\.[0-9]{0,9})?|\.[0-9]{1,9})";

    [GeneratedRegex(@"\A(none|#[0-9A-Fa-f]{6})\z")]
    private static partial Regex Color();

    [GeneratedRegex(@"\A" + N + @"\z")]
    private static partial Regex Number();

    [GeneratedRegex(@"\A" + N + " " + N + @" (?!0+(\.0*)? )[0-9]{1,7}(\.[0-9]+)? (?!0+(\.0*)?\z)[0-9]{1,7}(\.[0-9]+)?\z")]
    private static partial Regex ViewBox();

    [GeneratedRegex(@"\A(\s*((translate|scale)\(\s*" + N + @"([\s,]+" + N + @")?\s*\)|matrix\(\s*" + N + @"([\s,]+" + N + @"){5}\s*\)))+\s*\z", RegexOptions.NonBacktracking)]
    private static partial Regex Transform();

    // Empty path data is valid SVG and draws nothing.
    [GeneratedRegex(@"\A(\s*[Mm][MmLlHhVvCcSsQqTtAaZz0-9+\-.,\s]*)?\z", RegexOptions.NonBacktracking)]
    private static partial Regex PathData();

    // A number that overflows gives the drawing an endless size, and then the window cannot be laid out.
    [GeneratedRegex(@"[0-9]{10,}")]
    private static partial Regex LongNumber();
}
