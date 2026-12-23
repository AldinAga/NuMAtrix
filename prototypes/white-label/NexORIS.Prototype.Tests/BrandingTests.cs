using System.Reflection;
using System.Security.Cryptography;
using System.Text.Json.Nodes;
using NexORIS.Branding;
using NexORIS.Configuration;
using NexORIS.Core;

namespace NexORIS.Prototype.Tests;

public class BrandingTests
{
    private static IReadOnlyList<BrandFinding> Check(string changes, string? assets = null) =>
        BrandValidator.Check(Repo.BrandDefaults, (JsonObject)JsonNode.Parse(changes)!, assets ?? Repo.Assets).Findings;

    private static void AssertError(string expected, IEnumerable<BrandFinding> findings) =>
        Assert.Contains(findings, f => f.Severity == Severity.Error && $"{f.Path} {f.Message}".Contains(expected));

    [Fact]
    public void Default_and_Numatrix_profiles_have_no_errors()
    {
        Assert.Empty(BrandValidator.Check(Repo.BrandDefaults, null, Repo.Assets).Findings);
        var finding = Assert.Single(BrandValidator.Check(Repo.BrandDefaults, Repo.Numatrix, Repo.Assets).Findings);
        Assert.Equal((Severity.Warning, "typography.family"), (finding.Severity, finding.Path));
    }

    [Fact]
    public void Same_modules_get_their_names_from_the_profile()
    {
        var modules = ModuleCatalog.Load(Path.Combine(Repo.Root, "config/defaults/modules.json"));
        var nexoris = BrandProfile.Compose(Repo.BrandDefaults, null);
        var numatrix = BrandProfile.Compose(Repo.BrandDefaults, Repo.Numatrix);
        Assert.Equal("NexORIS Executive", nexoris.ModuleName("executive", modules["executive"].Name));
        Assert.Equal("Numatrix Executive", numatrix.ModuleName("executive", modules["executive"].Name));
        Assert.Equal("NUMANOVIĆ Edition", numatrix.Identity.EditionName);
        Assert.Equal("Powered by NexORIS", numatrix.Identity.Attribution);
    }

    [Fact]
    public void Numatrix_uses_only_its_own_logo_files()
    {
        var numatrix = BrandProfile.Compose(Repo.BrandDefaults, Repo.Numatrix);
        Assert.Equal(5, numatrix.Assets.All().Count());
        Assert.All(numatrix.Assets.All(), asset => Assert.StartsWith("numatrix/", asset));
        Assert.Equal("Celokupno poslovanje. Jedan sistem.", numatrix.Tagline("sr-Latn-RS"));
        Assert.Null(numatrix.Tagline("en"));
    }

    [Fact]
    public void Numatrix_is_rounded_and_the_product_default_is_not_changed_by_it()
    {
        var nexoris = BrandProfile.Compose(Repo.BrandDefaults, null).Corners;
        var numatrix = BrandProfile.Compose(Repo.BrandDefaults, Repo.Numatrix).Corners;
        Assert.True(numatrix.Window > nexoris.Window && numatrix.Card > nexoris.Card && numatrix.Control > nexoris.Control && numatrix.Indicator > nexoris.Indicator);
    }

    /// <summary>Another company must be able to replace the whole look, so the client may not know any brand.</summary>
    [Fact]
    public void Desktop_program_names_no_edition_and_contains_no_brand_color()
    {
        var folder = Path.Combine(Repo.Root, "prototypes/white-label/NexORIS.Desktop");
        var files = Directory.EnumerateFiles(folder, "*", SearchOption.AllDirectories)
            .Where(f => Path.GetExtension(f) is ".cs" or ".xaml" or ".json" && !f.Contains("/bin/") && !f.Contains("/obj/")).ToList();
        Assert.True(files.Count > 15);
        foreach (var file in files)
        {
            var text = File.ReadAllText(file);
            Assert.DoesNotMatch("(?i)numatrix|numanovi", text);
            if (file.EndsWith(".xaml"))
                Assert.All(System.Text.RegularExpressions.Regex.Matches(text, "#[0-9A-Fa-f]{6,8}"), m => Assert.Equal(PaperInk, m.Value));
        }
    }

    private const string PaperInk = "#1C1A20";

    [Fact]
    public void Unlicensed_font_is_not_used()
    {
        var typography = BrandProfile.Compose(Repo.BrandDefaults, Repo.Numatrix).Typography;
        Assert.Equal("Gotham Rounded", typography.Family);
        Assert.DoesNotContain("Gotham Rounded", typography.Usable());
    }

    [Theory]
    [InlineData("""{"themes":{"light":{"text":"#CCCCCC"}}}""", "Contrast of text on background")]
    [InlineData("""{"themes":{"dark":{"action":"red"}}}""", "themes.dark.action")]
    [InlineData("""{"palette":{"accent":"#12"}}""", "palette.accent")]
    [InlineData("""{"windowTitle":"{password}"}""", "Unknown placeholder")]
    [InlineData("""{"identity":{"attribution":"Powered by Nexoris"}}""", "exactly as NexORIS")]
    [InlineData("""{"identity":{"companyName":"Numanović"}}""", "exactly as NUMANOVIĆ")]
    [InlineData("""{"assets":{"icon":"../../SECURITY.md"}}""", "Not allowed")]
    [InlineData("""{"assets":{"icon":"nexoris/missing.svg"}}""", "File not found")]
    [InlineData("""{"corners":{"card":33}}""", "corners.card Must be between 0 and 32")]
    [InlineData("""{"motion":{"normal":5000}}""", "motion.normal")]
    [InlineData("""{"typography":{"weights":{"bold":750}}}""", "not a font weight")]
    [InlineData("""{"themes":{"light":{"series2":"#C7A96B"}}}""", "Contrast of series2 on surface")]
    [InlineData("""{"vatRate":20}""", "unknown")]
    [InlineData("""{"identity":{"productName":null}}""", "Missing")]
    public void Bad_profile_is_refused(string changes, string expected) => AssertError(expected, Check(changes));

    [Theory]
    [InlineData("<svg xmlns='http://www.w3.org/2000/svg'><script/></svg>")]
    [InlineData("<svg xmlns='http://www.w3.org/2000/svg' onload='x()'/>")]
    [InlineData("<svg xmlns='http://www.w3.org/2000/svg'><path fill='url(http://x)'/></svg>")]
    [InlineData("<!DOCTYPE svg [<!ENTITY a 'b'>]><svg xmlns='http://www.w3.org/2000/svg'/>")]
    [InlineData("not xml")]
    public void Unsafe_logo_is_refused(string svg)
    {
        using var folder = new TempFolder();
        Directory.CreateDirectory(folder.File("x"));
        File.WriteAllText(folder.File("x/logo.svg"), svg);
        AssertError("x/logo.svg", Check("""{"assets":{"logoLight":"x/logo.svg"}}""", folder.Path));
    }

    [Theory]
    [InlineData("nexoris", 4)]
    [InlineData("numatrix", 18)]
    public void Official_logos_are_unchanged(string brand, int count)
    {
        var official = (JsonObject)Repo.Json($"assets/branding/{brand}/manifest.json")["official"]!;
        Assert.Equal(count, official.Count);
        foreach (var (name, hash) in official)
            Assert.Equal((string?)hash, Convert.ToHexStringLower(SHA256.HashData(File.ReadAllBytes(Path.Combine(Repo.Assets, brand, name)))));
    }

    /// <summary>The repository is public and most commercial fonts may not be redistributed.</summary>
    [Fact]
    public void Every_font_folder_has_an_open_licence()
    {
        var fonts = Path.Combine(Repo.Root, "assets/fonts");
        Assert.All(Directory.GetDirectories(fonts), f => Assert.Contains("SIL Open Font License", File.ReadAllText(Path.Combine(f, "OFL.txt"))));
    }

    [Fact]
    public void Versions_are_kept_and_rollback_adds_a_new_one()
    {
        using var folder = new TempFolder();
        BrandHistory Open() => new(folder.File("history.jsonl"), Repo.BrandDefaults, Repo.Numatrix, Repo.Assets);
        var history = Open();
        var changed = (JsonObject)Repo.Numatrix.DeepClone();
        changed["identity"]!["editionName"] = "Test";
        history.Publish(changed, basedOn: 1, "ana", "Trial");
        Assert.Throws<BrandConflictException>(() => history.Publish(changed, basedOn: 1, "marko", "Late"));
        history.Rollback(1, "ana");

        var reopened = Open();
        Assert.Equal([1, 2, 3], reopened.Versions.Select(v => v.Number));
        Assert.Equal("NUMANOVIĆ Edition", reopened.Profile.Identity.EditionName);
        Assert.Equal("Test", (string?)reopened.Versions[1].Changes["identity"]!["editionName"]);
    }

    [Fact]
    public void Invalid_profile_cannot_be_published()
    {
        using var folder = new TempFolder();
        var history = new BrandHistory(folder.File("history.jsonl"), Repo.BrandDefaults, [], Repo.Assets);
        var bad = (JsonObject)JsonNode.Parse("""{"themes":{"light":{"text":"#FFFFFF"}}}""")!;
        Assert.Throws<InvalidOperationException>(() => history.Publish(bad, 1, "ana", "Bad"));
        Assert.Single(history.Versions);
    }

    [Fact]
    public void Business_code_does_not_depend_on_branding()
    {
        foreach (var assembly in new[] { typeof(TenantId).Assembly, typeof(CompanyConfigurationPolicy).Assembly })
            Assert.DoesNotContain(assembly.GetReferencedAssemblies(), (AssemblyName a) => a.Name == "NexORIS.Branding");
    }
}
