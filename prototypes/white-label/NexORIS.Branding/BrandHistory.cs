using System.Text.Json;
using System.Text.Json.Nodes;

namespace NexORIS.Branding;

/// <param name="Changes">The company's own values only. Product defaults stay in the product, so an update can improve them.</param>
public sealed record BrandVersion(int Number, DateTimeOffset At, string By, string Reason, JsonObject Changes);

public sealed class BrandConflictException(string message) : Exception(message);

/// <summary>
/// Append-only versions of one company's branding. A rollback publishes the old content as a new version,
/// so history is never rewritten. The caller checks the permission `branding.publish` on the server.
/// </summary>
public sealed class BrandHistory
{
    private readonly string _file;
    private readonly JsonObject _defaults;
    private readonly string _assetRoot;
    private readonly List<BrandVersion> _versions = [];

    public BrandHistory(string file, JsonObject defaults, JsonObject initial, string assetRoot)
    {
        (_file, _defaults, _assetRoot) = (file, defaults, assetRoot);
        if (File.Exists(file))
            _versions.AddRange(File.ReadLines(file).Select(line => JsonSerializer.Deserialize<BrandVersion>(line)!));
        else
            Append(initial, "system", "Initial profile");
    }

    public IReadOnlyList<BrandVersion> Versions => _versions;
    public BrandVersion Current => _versions[^1];
    public BrandProfile Profile => BrandProfile.Compose(_defaults, Current.Changes);

    public IReadOnlyList<BrandFinding> Validate(JsonObject changes) => BrandValidator.Check(_defaults, changes, _assetRoot).Findings;

    /// <param name="basedOn">The version the editor started from; protects against overwriting someone else's change.</param>
    public BrandVersion Publish(JsonObject changes, int basedOn, string by, string reason)
    {
        if (basedOn != Current.Number)
            throw new BrandConflictException($"Version {Current.Number} was published in the meantime");
        if (string.IsNullOrWhiteSpace(reason))
            throw new ArgumentException("A reason is required", nameof(reason));
        return Append(changes, by, reason);
    }

    public BrandVersion Rollback(int number, string by) =>
        Append(_versions.Single(v => v.Number == number).Changes, by, $"Rollback to version {number}");

    private BrandVersion Append(JsonObject changes, string by, string reason)
    {
        if (Validate(changes).FirstOrDefault(f => f.Severity == Severity.Error) is { } error)
            throw new InvalidOperationException($"Not published. {error.Path}: {error.Message}");
        var version = new BrandVersion(_versions.Count + 1, DateTimeOffset.UtcNow, by, reason, (JsonObject)changes.DeepClone());
        File.AppendAllText(_file, JsonSerializer.Serialize(version) + "\n");
        _versions.Add(version);
        return version;
    }
}
