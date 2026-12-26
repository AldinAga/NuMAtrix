using System.Text.Json;

namespace NexORIS.Core;

public sealed record PermissionPackage(string Id, IReadOnlyList<string> Permissions);

public sealed record PermissionCatalog(IReadOnlyList<PermissionPackage> Packages)
{
    public static PermissionCatalog Load(string file) => JsonSerializer.Deserialize<PermissionCatalog>(File.ReadAllText(file), JsonSerializerOptions.Web)!;

    public IEnumerable<string> All => Packages.SelectMany(p => p.Permissions);
}

/// <param name="Id">Never changes and is never given to another person.</param>
/// <param name="Permissions">The only source of rights: a package or a title gives nothing by itself.</param>
public sealed record UserAccount(string Id, string Name, string Title, string Email, bool Active, IReadOnlySet<string> Permissions);

/// <param name="Subject">Id of a permission, or "active".</param>
public sealed record AccessChange(DateTimeOffset At, string By, string User, string Subject, bool On);

/// <summary>Why a change was refused. The code names the text that explains it.</summary>
public sealed class AccessRefusedException(string code) : Exception(code)
{
    public string Code => Message;
}

/// <summary>
/// Who may do what. In memory only: it shows the rules, and is not a place to keep accounts.
/// Every question is answered from the present state, so a switch that was turned off works at once.
/// </summary>
public sealed class AccessBook
{
    public const string Manage = "user.manage", ActiveSubject = "active";

    private readonly List<UserAccount> _users;
    private readonly List<AccessChange> _changes = [];
    private readonly TimeProvider _clock;

    public AccessBook(PermissionCatalog catalog, IEnumerable<UserAccount> users, TimeProvider? clock = null)
    {
        (Catalog, _users, _clock) = (catalog, [.. users], clock ?? TimeProvider.System);
        if (_users.Select(u => u.Id).Distinct().Count() != _users.Count)
            throw new ArgumentException("Two users have the same id");
        if (_users.SelectMany(u => u.Permissions).Except(catalog.All).FirstOrDefault() is { } unknown)
            throw new ArgumentException($"Unknown permission: {unknown}");
    }

    public PermissionCatalog Catalog { get; }
    public IReadOnlyList<UserAccount> Users => _users;
    /// <summary>Oldest first. Nothing is ever taken out of it.</summary>
    public IReadOnlyList<AccessChange> Changes => _changes;

    public UserAccount this[string id] => _users.FirstOrDefault(u => u.Id == id) ?? throw new ArgumentException($"Unknown user: {id}");

    public bool May(string user, string permission)
    {
        if (!Catalog.All.Contains(permission))
            throw new ArgumentException($"Unknown permission: {permission}"); // A typing error must not look like a refusal.
        return this[user] is { Active: true } account && account.Permissions.Contains(permission);
    }

    public void Switch(string by, string user, string permission, bool on) => Switch(by, user, [permission], on);

    /// <summary>Turns every permission of the package on or off.</summary>
    public void SwitchPackage(string by, string user, string package, bool on) => Switch(by, user, Catalog.Packages.Single(p => p.Id == package).Permissions, on);

    public void SetActive(string by, string user, bool active)
    {
        Demand(by);
        if (by == user && !active)
            throw new AccessRefusedException("self");
        if (this[user].Active != active)
            Change(by, this[user] with { Active = active }, ActiveSubject, active);
    }

    private void Switch(string by, string user, IReadOnlyList<string> permissions, bool on)
    {
        Demand(by);
        if (permissions.Except(Catalog.All).FirstOrDefault() is { } unknown)
            throw new ArgumentException($"Unknown permission: {unknown}");
        // Otherwise nobody might be left who can open the settings.
        if (by == user && !on && permissions.Contains(Manage))
            throw new AccessRefusedException("self");
        foreach (var permission in permissions.Where(p => this[user].Permissions.Contains(p) != on))
            Change(by, this[user] with { Permissions = on ? new HashSet<string>(this[user].Permissions) { permission } : this[user].Permissions.Where(p => p != permission).ToHashSet() }, permission, on);
    }

    private void Demand(string by)
    {
        if (!May(by, Manage))
            throw new AccessRefusedException("permission");
    }

    private void Change(string by, UserAccount changed, string subject, bool on)
    {
        _users[_users.FindIndex(u => u.Id == changed.Id)] = changed;
        _changes.Add(new(_clock.GetUtcNow(), by, changed.Id, subject, on));
    }
}
