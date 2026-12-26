using System.Text.Json;
using System.Text.Json.Nodes;
using System.Text.RegularExpressions;

namespace NexORIS.Core;

public sealed record SchemaProblem(string Path, string Rule);

/// <summary>
/// Checks a document against the part of JSON Schema 2020-12 that config/schemas uses. The whole schema is read first and an
/// unknown keyword is an error, so no rule is silently ignored. tools/config runs a full implementation over the same files,
/// and both run the same cases (tools/config/tests/schema-cases.json).
/// </summary>
public static class SchemaCheck
{
    private static readonly HashSet<string> Known =
    [
        "$schema", "$defs", "title", "description", "$ref", "type", "const", "enum", "pattern", "minLength", "maxLength", "minimum", "maximum",
        "minItems", "uniqueItems", "items", "required", "propertyNames", "properties", "additionalProperties",
    ];

    public static IReadOnlyList<SchemaProblem> Check(JsonObject schema, JsonNode? document)
    {
        RequireSupported(schema);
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
                    Require(Length(text) >= (int)setting!, "minimum length " + setting);
                    break;
                case "maxLength" when Text(value) is { } text:
                    Require(Length(text) <= (int)setting!, "maximum length " + setting);
                    break;
                case "minimum" when Number(value) is { } number:
                    Require(number >= (double)setting!, "minimum " + setting);
                    break;
                case "maximum" when Number(value) is { } number:
                    Require(number <= (double)setting!, "maximum " + setting);
                    break;
                case "minItems" when value is JsonArray items:
                    Require(items.Count >= (int)setting!, "minimum items " + setting);
                    break;
                case "uniqueItems" when value is JsonArray items:
                    Require(!items.Where((item, i) => items.Take(i).Any(earlier => JsonNode.DeepEquals(earlier, item))).Any(), "items must differ");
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
            }
        }
    }

    private static void RequireSupported(JsonObject rule)
    {
        foreach (var (keyword, setting) in rule)
        {
            if (!Known.Contains(keyword) && !keyword.StartsWith("x-", StringComparison.Ordinal))
                throw new NotSupportedException($"JSON Schema keyword {keyword}");
            if (keyword is "properties" or "$defs")
                foreach (var (_, child) in (JsonObject)setting!)
                    RequireSupported((JsonObject)child!);
            else if (keyword is "items" or "propertyNames" or "additionalProperties" && setting is JsonObject child)
                RequireSupported(child);
        }
    }

    // "$" also matches before a final line break, which would let one through.
    private static bool Matches(string pattern, string text) =>
        Regex.IsMatch(text, pattern.EndsWith('$') ? pattern[..^1] + @"\z" : pattern, RegexOptions.CultureInvariant, TimeSpan.FromSeconds(1));

    private static string? Text(JsonNode? value) => value?.GetValueKind() == JsonValueKind.String ? value.GetValue<string>() : null;

    // JSON Schema counts characters, not UTF-16 units.
    private static int Length(string text) => text.EnumerateRunes().Count();

    private static double? Number(JsonNode? value) =>
        value?.GetValueKind() == JsonValueKind.Number && double.Parse(value.ToJsonString(), System.Globalization.CultureInfo.InvariantCulture) is var n && double.IsFinite(n) ? n : null;

    private static bool IsType(JsonNode? value, string type) => type switch
    {
        "null" => value is null,
        "object" => value is JsonObject,
        "array" => value is JsonArray,
        "string" => value?.GetValueKind() == JsonValueKind.String,
        "boolean" => value?.GetValueKind() is JsonValueKind.True or JsonValueKind.False,
        "number" => Number(value) is not null,
        "integer" => Number(value) is { } n && n == Math.Truncate(n),
        _ => throw new NotSupportedException($"JSON Schema type {type}"),
    };
}
