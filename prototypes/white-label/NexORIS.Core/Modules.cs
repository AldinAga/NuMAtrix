using System.Text.Json;

namespace NexORIS.Core;

public sealed record ModuleDefinition(string Id, string Name, IReadOnlyList<string> Requires, bool AlwaysOn, string Scope);

public sealed record ModuleCatalog(IReadOnlyList<ModuleDefinition> Modules)
{
    public static ModuleCatalog Load(string file) =>
        JsonSerializer.Deserialize<ModuleCatalog>(File.ReadAllText(file), JsonSerializerOptions.Web)!;

    public ModuleDefinition this[string id] =>
        Modules.FirstOrDefault(m => m.Id == id) ?? throw new ArgumentException($"Unknown module: {id}");

    /// <summary>Problems that prevent this set of modules from being activated.</summary>
    public IReadOnlyList<string> Check(IReadOnlySet<string> enabled)
    {
        var known = Modules.Select(m => m.Id).ToHashSet();
        var unknown = enabled.Where(id => !known.Contains(id)).Select(id => $"Unknown module: {id}");
        var missing = Modules.Where(m => enabled.Contains(m.Id))
            .SelectMany(m => m.Requires.Where(r => !enabled.Contains(r)).Select(r => $"{m.Id} requires {r}"));
        return [.. unknown, .. missing];
    }
}

public enum ModuleOperation { Read, Export, Write }

/// <summary>
/// Extension point for licensing. There is no licence check behind it yet: the business model is not approved.
/// </summary>
public interface IEntitlements
{
    bool MayWrite(TenantId tenant, string moduleId);
}

public sealed class EverythingEntitled : IEntitlements
{
    public bool MayWrite(TenantId tenant, string moduleId) => true;
}

public sealed class ModuleUnavailableException(string message) : Exception(message);

/// <summary>
/// The server calls this before every module operation. A missing entitlement stops new entries only:
/// reading and exporting the company's own data stay available. The same holds for a module that was switched off.
/// </summary>
public sealed class ModuleGate(ModuleCatalog catalog, Func<TenantId, IReadOnlySet<string>> enabled, IEntitlements entitlements)
{
    public void Demand(TenantSession session, string moduleId, ModuleOperation operation)
    {
        var module = catalog[moduleId];
        session.Demand($"{moduleId}.{operation.ToString().ToLowerInvariant()}");
        if (operation != ModuleOperation.Write)
            return;
        if (!module.AlwaysOn && !enabled(session.Tenant).Contains(moduleId))
            throw new ModuleUnavailableException($"Module {moduleId} is not active for this company");
        if (!module.AlwaysOn && !entitlements.MayWrite(session.Tenant, moduleId))
            throw new ModuleUnavailableException($"Module {moduleId} is read-only: no valid entitlement");
    }
}
