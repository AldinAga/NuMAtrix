using System.Text.Json;
using System.Text.Json.Nodes;
using NexORIS.Core;

namespace NexORIS.Configuration;

public enum ChangeClass { Standard, Approval, Locked }

public sealed record ConfigurationChange(string Path, ChangeClass Class);

/// <param name="Role">Business role of the person who approves, for example the chief accountant.</param>
public sealed record BusinessApproval(string UserId, string Role);

public sealed class ConfigurationRefusedException(string message) : Exception(message);

/// <summary>
/// Applies the rules written in config/schemas/company.schema.json (x-change, x-required-for-activation).
/// The schema is the only place where a setting is classified.
/// </summary>
public sealed class CompanyConfigurationPolicy(JsonObject schema, ModuleCatalog modules)
{
    public IReadOnlyList<ConfigurationChange> Changes(JsonObject before, JsonObject after)
    {
        var changes = new List<ConfigurationChange>();
        Compare(before, after, schema, ChangeClass.Standard, "", changes);
        return changes;
    }

    /// <summary>Refuses a change that is not allowed in this situation; returns what will be written to the audit log.</summary>
    public IReadOnlyList<ConfigurationChange> Authorize(JsonObject before, JsonObject after, string author, bool hasPostings, BusinessApproval? approval)
    {
        var problems = SchemaCheck.Check(schema, after).Select(p => $"{p.Path}: {p.Rule}").ToList();
        if (problems.Count == 0)
            problems.AddRange(Problems(after));
        if (problems.Count > 0)
            throw new ConfigurationRefusedException(string.Join("; ", problems));
        var changes = Changes(before, after);
        if (hasPostings && changes.FirstOrDefault(c => c.Class == ChangeClass.Locked) is { } locked)
            throw new ConfigurationRefusedException($"{locked.Path} is locked after the first posting");
        if (changes.FirstOrDefault(c => c.Class != ChangeClass.Standard) is { } controlled)
        {
            if (approval is null)
                throw new ConfigurationRefusedException($"{controlled.Path} needs approval by a business owner");
            if (string.IsNullOrWhiteSpace(author) || string.IsNullOrWhiteSpace(approval.UserId) || string.IsNullOrWhiteSpace(approval.Role))
                throw new ConfigurationRefusedException("A controlled change names its author, the person who approves it and their business role");
            if (string.Equals(approval.UserId.Trim(), author.Trim(), StringComparison.OrdinalIgnoreCase))
                throw new ConfigurationRefusedException("The author of a change cannot approve it");
        }
        return changes;
    }

    /// <summary>Values that an active company must have and this configuration lacks.</summary>
    public IReadOnlyList<string> Missing(JsonObject configuration) =>
        [.. schema["x-required-for-activation"]!.AsArray().Select(p => (string)p!).Where(p => At(configuration, p) is null or JsonArray { Count: 0 })];

    public IReadOnlyList<string> Problems(JsonObject configuration)
    {
        var problems = new List<string>();
        if ((string?)configuration["lifecycle"] == "active")
            problems.AddRange(Missing(configuration).Select(p => $"{p} is required for an active company"));
        if (At(configuration, "/operational/enabledModules") is JsonArray enabled)
            problems.AddRange(modules.Check(enabled.Select(m => (string)m!).ToHashSet()));
        return problems;
    }

    private void Compare(JsonNode? before, JsonNode? after, JsonObject rule, ChangeClass inherited, string path, List<ConfigurationChange> changes)
    {
        if (rule["$ref"] is { } reference)
            rule = (JsonObject)At(schema, ((string)reference!)[1..])!;
        if (rule["x-change"] is { } own)
            inherited = Enum.Parse<ChangeClass>((string)own!, ignoreCase: true);
        if (JsonNode.DeepEquals(before, after))
            return;
        if (rule["additionalProperties"] is JsonObject && before is JsonObject or null && after is JsonObject)
        {
            // A new entry changes no history, so a locked list may grow with approval. An existing entry keeps its class.
            var (old, current) = (before as JsonObject ?? [], (JsonObject)after);
            foreach (var name in old.Select(p => p.Key).Union(current.Select(p => p.Key)).Where(n => !JsonNode.DeepEquals(old[n], current[n])))
                changes.Add(new($"{path}/{name}", inherited == ChangeClass.Locked && !old.ContainsKey(name) ? ChangeClass.Approval : inherited));
            return;
        }
        if (rule["properties"] is not JsonObject properties || before is not (JsonObject or null) || after is not (JsonObject or null))
        {
            changes.Add(new(path, inherited));
            return;
        }
        var (left, right) = (before as JsonObject ?? [], after as JsonObject ?? []);
        foreach (var name in left.Select(p => p.Key).Union(right.Select(p => p.Key)))
        {
            if (properties[name] is not JsonObject child)
                throw new ConfigurationRefusedException($"Unknown setting: {path}/{name}");
            Compare(left[name], right[name], child, inherited, $"{path}/{name}", changes);
        }
    }

    private static JsonNode? At(JsonNode? node, string pointer) =>
        pointer.Split('/', StringSplitOptions.RemoveEmptyEntries).Aggregate(node, (n, key) => (n as JsonObject)?[key]);
}
