using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;

namespace NexORIS.Branding;

/// <param name="Changes">The company's own values only. Product defaults stay in the product, so an update can improve them.</param>
public sealed record BrandVersion(int Number, DateTimeOffset At, string By, string Reason, JsonObject Changes);

public sealed class BrandConflictException(int newest) : Exception($"Version {newest} was published in the meantime")
{
    public int Newest { get; } = newest;
}

public sealed class BrandRefusedException(IReadOnlyList<BrandFinding> findings) : Exception("Not published. " + string.Join("; ", findings))
{
    public IReadOnlyList<BrandFinding> Findings { get; } = findings;
}

/// <summary>
/// Append-only versions of one company's branding. A rollback publishes the old content as a new version,
/// so history is never rewritten. The caller checks the permission `branding.publish` on the server.
/// The file is a stand-in: a real backend gets the same guarantee from a unique version number in the company's database.
/// </summary>
public sealed class BrandHistory
{
    private readonly string _file;
    private readonly BrandValidator _validator;
    private static readonly JsonSerializerOptions Strict = new() { AllowDuplicateProperties = false };
    private IReadOnlyList<BrandVersion> _versions = [];

    /// <param name="shipped">
    /// The profile delivered with the program. It becomes the first version, and a newer delivery becomes the next one
    /// as long as no person has published anything and every line can be read, since a damaged line may be a person's version.
    /// After that only a person changes the branding.
    /// </param>
    public BrandHistory(string file, BrandValidator validator, JsonObject shipped)
    {
        (_file, _validator) = (file, validator);
        Exclusive(append =>
        {
            if (_versions.Count == 0)
                append(shipped, "system", "Initial profile");
            else if (DamagedLines == 0 && _versions.All(v => v.By == "system") && !JsonNode.DeepEquals(Current.Changes, shipped) && Errors(shipped).Count == 0)
                append(shipped, "system", "Updated profile");
        });
    }

    public IReadOnlyList<BrandVersion> Versions => _versions;
    public BrandVersion Current => _versions[^1];

    /// <summary>Lines that cannot be read, for example after an interrupted write. They stay in the file and are never used.</summary>
    public int DamagedLines { get; private set; }

    /// <summary>
    /// Changes of the newest version that passes today's rules, or none. An update may tighten a rule, and an old version must not stop the program.
    /// </summary>
    public JsonObject UsableChanges => _versions.LastOrDefault(v => Errors(v.Changes).Count == 0)?.Changes ?? [];

    public BrandProfile Profile => _validator.Compose(UsableChanges);

    /// <param name="basedOn">The version the editor started from; protects against overwriting someone else's change.</param>
    public BrandVersion Publish(JsonObject changes, int basedOn, string by, string reason)
    {
        if (string.IsNullOrWhiteSpace(reason))
            throw new ArgumentException("A reason is required", nameof(reason));
        return Append(changes, basedOn, by, reason);
    }

    public BrandVersion Rollback(int number, int basedOn, string by) =>
        Append(_versions.Single(v => v.Number == number).Changes, basedOn, by, $"Rollback to version {number}");

    private IReadOnlyList<BrandFinding> Errors(JsonObject changes) => [.. _validator.Check(changes).Findings.Where(f => f.Severity == Severity.Error)];

    private BrandVersion Append(JsonObject changes, int basedOn, string by, string reason)
    {
        Exclusive(append =>
        {
            if (basedOn != Current.Number)
                throw new BrandConflictException(Current.Number);
            append(changes, by, reason);
        });
        return Current;
    }

    /// <summary>Reads the newest state and appends to it while nobody else can open the file.</summary>
    private void Exclusive(Action<Action<JsonObject, string, string>> work)
    {
        using var stream = Lock();
        using var reader = new StreamReader(stream, Encoding.UTF8);
        var versions = new List<BrandVersion>();
        var text = reader.ReadToEnd();
        var lines = text.Split('\n', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries);
        for (var i = 0; i < lines.Length; i++)
            // A number above the line count was not written by this class.
            if (Parse(lines[i]) is { } version && version.Number > (versions.LastOrDefault()?.Number ?? 0) && version.Number <= i + 1)
                versions.Add(version);
        (_versions, DamagedLines) = (versions, lines.Length - versions.Count);
        work((changes, by, reason) =>
        {
            if (Errors(changes) is { Count: > 0 } errors)
                throw new BrandRefusedException(errors);
            var version = new BrandVersion(lines.Length + 1, DateTimeOffset.UtcNow, by, reason, (JsonObject)changes.DeepClone());
            // An interrupted write may have left half a line; the new version must not be joined to it.
            var start = text.Length > 0 && text[^1] != '\n' ? "\n" : "";
            stream.Write(Encoding.UTF8.GetBytes(start + JsonSerializer.Serialize(version) + "\n"));
            versions.Add(version);
        });
    }

    private static BrandVersion? Parse(string line)
    {
        try
        {
            return JsonSerializer.Deserialize<BrandVersion>(line, Strict) is { Changes: not null } version ? version : null;
        }
        catch (Exception e) when (e is JsonException or ArgumentException) // ArgumentException: the same name twice inside Changes
        {
            return null;
        }
    }

    private FileStream Lock()
    {
        for (var attempt = 0; ; attempt++)
            try
            {
                return new FileStream(_file, FileMode.OpenOrCreate, FileAccess.ReadWrite, FileShare.None);
            }
            catch (IOException) when (attempt < 50)
            {
                Thread.Sleep(20);
            }
    }
}
