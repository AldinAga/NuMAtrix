using System.Text.Json.Nodes;
using NexORIS.Configuration;
using NexORIS.Core;

namespace NexORIS.Prototype.Tests;

public class CompanyConfigurationTests
{
    private static readonly CompanyConfigurationPolicy Policy = new(Repo.Json("config/schemas/company.schema.json"),
        ModuleCatalog.Load(Path.Combine(Repo.Root, "config/defaults/modules.json")));
    private static readonly BusinessApproval Accountant = new("vera", "chief accountant");

    private static JsonObject Numanovic => JsonMergePatch.Apply(Repo.Json("config/defaults/company.json"), Repo.Json("config/company-profiles/numanovic/company.json"));

    private static JsonObject With(string patch) => JsonMergePatch.Apply(Numanovic, (JsonObject)JsonNode.Parse(patch)!);

    [Fact]
    public void Numanovic_draft_is_valid_but_cannot_be_activated_with_unknown_data()
    {
        Assert.Empty(Policy.Problems(Numanovic));
        Assert.Contains("/identity/taxId", Policy.Missing(Numanovic));
        var active = With("""{"lifecycle":"active"}""");
        Assert.Throws<ConfigurationRefusedException>(() => Policy.Authorize(Numanovic, active, "ana", false, Accountant));
    }

    [Theory]
    [InlineData("""{"regional":{"dateFormat":"yyyy-MM-dd"}}""", "/regional/dateFormat", ChangeClass.Standard)]
    [InlineData("""{"identity":{"taxId":"000"}}""", "/identity/taxId", ChangeClass.Approval)]
    [InlineData("""{"identity":{"contact":{"email":"a@example.com"}}}""", "/identity/contact/email", ChangeClass.Standard)]
    [InlineData("""{"operational":{"discountPolicy":{"maxPercentWithoutApproval":5}}}""", "/operational/discountPolicy/maxPercentWithoutApproval", ChangeClass.Approval)]
    [InlineData("""{"regional":{"decimals":{"money":0}}}""", "/regional/decimals/money", ChangeClass.Locked)]
    [InlineData("""{"operational":{"inventoryValuation":"fifo"}}""", "/operational/inventoryValuation", ChangeClass.Locked)]
    public void Change_class_comes_from_the_schema(string patch, string path, ChangeClass expected) =>
        Assert.Equal(new ConfigurationChange(path, expected), Assert.Single(Policy.Changes(Numanovic, With(patch))));

    [Fact]
    public void Accounting_basis_cannot_change_after_the_first_posting()
    {
        var after = With("""{"operational":{"inventoryValuation":"fifo"}}""");
        Policy.Authorize(Numanovic, after, "ana", hasPostings: false, Accountant);
        Assert.Throws<ConfigurationRefusedException>(() => Policy.Authorize(Numanovic, after, "ana", hasPostings: true, Accountant));
    }

    [Fact]
    public void Controlled_change_needs_another_person()
    {
        var after = With("""{"identity":{"taxId":"000"}}""");
        Assert.Throws<ConfigurationRefusedException>(() => Policy.Authorize(Numanovic, after, "ana", false, null));
        Assert.Throws<ConfigurationRefusedException>(() => Policy.Authorize(Numanovic, after, "vera", false, Accountant));
        Assert.Single(Policy.Authorize(Numanovic, after, "ana", false, Accountant));
    }

    [Theory]
    [InlineData("""{"operational":{"enabledModules":["retail"]}}""")]
    [InlineData("""{"operational":{"enabledModules":["spaceships"]}}""")]
    [InlineData("""{"operational":{"skipVat":true}}""")]
    public void Unusable_configuration_is_refused(string patch) =>
        Assert.Throws<ConfigurationRefusedException>(() => Policy.Authorize(Numanovic, With(patch), "ana", false, Accountant));
}
