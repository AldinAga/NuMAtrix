using NexORIS.Core;

namespace NexORIS.Prototype.Tests;

public class ExtensionPointTests
{
    private static readonly TenantId Company = new("company-a");
    private static readonly ModuleCatalog Catalog = ModuleCatalog.Load(Path.Combine(Repo.Root, "config/defaults/modules.json"));

    private sealed class NothingEntitled : IEntitlements
    {
        public bool MayWrite(TenantId tenant, string moduleId) => false;
    }

    private sealed record Pack(string Country, IReadOnlySet<RegulatoryCapability> Capabilities) : IJurisdictionPack;

    private static ModuleGate Gate(IEntitlements entitlements, params string[] enabled) => new(Catalog, _ => enabled.ToHashSet(), entitlements);

    private static TenantSession User(params string[] permissions) => new(Company, "ana", permissions.ToHashSet());

    [Fact]
    public void Catalog_is_complete_and_consistent()
    {
        Assert.Equal(17, Catalog.Modules.Count);
        Assert.Empty(Catalog.Check(Catalog.Modules.Select(m => m.Id).ToHashSet()));
        Assert.Equal(["retail requires pricing", "retail requires fiscal"], Catalog.Check(new HashSet<string> { "retail", "inventory" }));
    }

    [Fact]
    public void Server_refuses_a_module_that_is_not_active()
    {
        var user = User("claims.write");
        Gate(new EverythingEntitled(), "claims").Demand(user, "claims", ModuleOperation.Write);
        Assert.Throws<ModuleUnavailableException>(() => Gate(new EverythingEntitled()).Demand(user, "claims", ModuleOperation.Write));
    }

    [Fact]
    public void Active_module_still_needs_the_users_permission() =>
        Assert.Throws<UnauthorizedAccessException>(() => Gate(new EverythingEntitled(), "claims").Demand(User(), "claims", ModuleOperation.Read));

    [Fact]
    public void Licence_problem_never_blocks_reading_or_export()
    {
        var user = User("finance.read", "finance.export", "finance.write");
        foreach (var gate in new[] { Gate(new NothingEntitled(), "finance"), Gate(new EverythingEntitled()) })
        {
            gate.Demand(user, "finance", ModuleOperation.Read);
            gate.Demand(user, "finance", ModuleOperation.Export);
            Assert.Throws<ModuleUnavailableException>(() => gate.Demand(user, "finance", ModuleOperation.Write));
        }
    }

    [Fact]
    public void Serbian_rules_are_not_applied_to_another_country()
    {
        var packs = new Jurisdictions([new Pack("RS", new HashSet<RegulatoryCapability> { RegulatoryCapability.Fiscalization })]);
        Assert.Equal("RS", packs.Require("RS", RegulatoryCapability.Fiscalization).Country);
        Assert.Throws<JurisdictionNotSupportedException>(() => packs.Require("BA", RegulatoryCapability.Fiscalization));
        Assert.Throws<JurisdictionNotSupportedException>(() => packs.Require("RS", RegulatoryCapability.Payroll));
    }
}
