using System.Text.Json;
using System.Text.Json.Nodes;
using System.Text.RegularExpressions;

namespace NexORIS.Core;

public sealed record SchemaProblem(string Path, string Rule);

/// <summary>
/// Checks a document against the part of JSON Schema 2020-12 that config/schemas uses. An unknown keyword is an error,
/// so a rule can never be written in a schema and silently ignored here. tools/config runs a full implementation over the same files.
/// </summary>
public static class SchemaCheck
{
    private static readonly HashSet<string> Annotations = ["$schema", "$defs", "title", "description"];

    public static IReadOnlyList<SchemaProblem> Check(JsonObject schema, JsonNode? document)
    {
        var problems = new List<SchemaProblem>();
        Check(schema, schema, document, "", problems);
        return problems;
    }

    private static void Check(JsonObject root, JsonObject rule, JsonNode? value, string path, List<SchemaProblem> problems)
    {
        void Require(bool ok, string text)
        {
            if (!ok)
                problems.Add(new(path.TrimStart('.'), text));
        }

        foreach (var (keyword, setting) in rule)
        {
            switch (keyword)
            {
                case "$ref":
                    var target = ((string)setting!)[2..].Split('/').Aggregate((JsonNode?)root, (n, key) => n![key]);
                    Check(root, (JsonObject)target!, value, path, problems);
                    break;
                case "type":
                    var types = setting is JsonArray list ? list.Select(t => (string)t!).ToArray() : [(string)setting!];
                    Require(types.Any(t => IsType(value, t)), "type " + string.Join(" or ", types));
                    break;
                case "const":
                    Require(JsonNode.DeepEquals(value, setting), "must be " + setting);
                    break;
                case "enum":
                    Require(setting!.AsArray().Any(v => JsonNode.DeepEquals(v, value)), "one of " + setting.ToJsonString());
                    break;
                case "pattern" when Text(value) is { } text:
                    Require(Matches((string)setting!, text), "format " + setting);
                    break;
                case "minLength" when Text(value) is { } text:
                    Require(text.Length >= (int)setting!, "minimum length " + setting);
                    break;
                case "maxLength" when Text(value) is { } text:
                    Require(text.Length <= (int)setting!, "maximum length " + setting);
                    break;
                case "minimum" when Number(value) is { } number:
                    Require(number >= (decimal)setting!, "minimum " + setting);
                    break;
                case "maximum" when Number(value) is { } number:
                    Require(number <= (decimal)setting!, "maximum " + setting);
                    break;
                case "minItems" when value is JsonArray items:
                    Require(items.Count >= (int)setting!, "minimum items " + setting);
                    break;
                case "uniqueItems" when value is JsonArray items:
                    Require(items.Select(i => i?.ToJsonString()).Distinct().Count() == items.Count, "items must differ");
                    break;
                case "items" when value is JsonArray items:
                    for (var i = 0; i < items.Count; i++)
                        Check(root, (JsonObject)setting!, items[i], $"{path}[{i}]", problems);
                    break;
                case "required" when value is JsonObject parent:
                    foreach (var name in setting!.AsArray().Select(n => (string)n!).Where(n => !parent.ContainsKey(n)))
                        problems.Add(new($"{path}.{name}".TrimStart('.'), "required"));
                    break;
                case "propertyNames" when value is JsonObject parent:
                    foreach (var (name, _) in parent)
                        Check(root, (JsonObject)setting!, JsonValue.Create(name), $"{path}.{name}", problems);
                    break;
                case "properties" when value is JsonObject parent:
                    foreach (var (name, child) in setting!.AsObject().Where(p => parent.ContainsKey(p.Key)))
                        Check(root, (JsonObject)child!, parent[name], $"{path}.{name}", problems);
                    break;
                case "additionalProperties" when value is JsonObject parent:
                    foreach (var (name, child) in parent.Where(p => rule["properties"]?[p.Key] is null))
                        if (setting is JsonObject other)
                            Check(root, other, child, $"{path}.{name}", problems);
                        else if (!(bool)setting!)
                            problems.Add(new($"{path}.{name}".TrimStart('.'), "unknown setting"));
                    break;
                case "pattern" or "minLength" or "maxLength" or "minimum" or "maximum" or "minItems" or "uniqueItems" or "items" or "required"
                    or "propertyNames" or "properties" or "additionalProperties":
                    break; // The value has another type; "type" decides whether that is allowed.
                default:
                    if (!Annotations.Contains(keyword) && !keyword.StartsWith("x-", StringComparison.Ordinal))
                        throw new NotSupportedException($"JSON Schema keyword {keyword}");
                    break;
            }
        }
    }

    // "$" also matches before a final line break, which would let one through.
    private static bool Matches(string pattern, string text) =>
        Regex.IsMatch(text, pattern.EndsWith('$') ? pattern[..^1] + @"\z" : pattern, RegexOptions.CultureInvariant, TimeSpan.FromSeconds(1));

    private static string? Text(JsonNode? value) => value?.GetValueKind() == JsonValueKind.String ? value.GetValue<string>() : null;

    private static decimal? Number(JsonNode? value) =>
        value?.GetValueKind() == JsonValueKind.Number && decimal.TryParse(value.ToJsonString(), System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out var n) ? n : null;

    private static bool IsType(JsonNode? value, string type) => type switch
    {
        "null" => value is null,
        "object" => value is JsonObject,
        "array" => value is JsonArray,
        "string" => value?.GetValueKind() == JsonValueKind.String,
        "boolean" => value?.GetValueKind() is JsonValueKind.True or JsonValueKind.False,
        "number" => Number(value) is not null,
        "integer" => Number(value) is { } n && n == decimal.Truncate(n),
        _ => throw new NotSupportedException($"JSON Schema type {type}"),
    };
}
