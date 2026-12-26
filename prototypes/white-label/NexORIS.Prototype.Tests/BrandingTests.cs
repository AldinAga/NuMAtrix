using System.Reflection;
using System.Security.Cryptography;
using System.Text.Json.Nodes;
using NexORIS.Branding;
using NexORIS.Configuration;
using NexORIS.Core;

namespace NexORIS.Prototype.Tests;

public class BrandingTests
{
    private static BrandValidator Validator(string? assets = null) => new(Repo.BrandDefaults, Repo.Json("config/schemas/branding.schema.json"), assets ?? Repo.Assets);

    private static IReadOnlyList<BrandFinding> Check(string changes, string? assets = null) => Validator(assets).Check((JsonObject)JsonNode.Parse(changes)!).Findings;

    private static void AssertError(string expected, IEnumerable<BrandFinding> findings) =>
        Assert.Contains(findings, f => f.Severity == Severity.Error && f.ToString().Contains(expected));

    [Fact]
    public void Default_and_Numatrix_profiles_have_no_errors()
    {
        Assert.Empty(Validator().Check(null).Findings);
        var finding = Assert.Single(Validator().Check(Repo.Numatrix).Findings);
        Assert.Equal((Severity.Warning, "fontLicence"), (finding.Severity, finding.Code));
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
        Assert.Null(numatrix.Identity.Attribution);
        Assert.DoesNotContain("NexORIS", Repo.Numatrix.ToJsonString());
    }

    [Fact]
    public void Numatrix_uses_only_its_own_logo_files()
    {
        var numatrix = BrandProfile.Compose(Repo.BrandDefaults, Repo.Numatrix);
        Assert.Equal(6, numatrix.Assets.All().Count());
        Assert.All(numatrix.Assets.All().Where(a => a != numatrix.Assets.CompanyLogo), asset => Assert.StartsWith("numatrix/", asset));
        Assert.Equal("numanovic/NUMANOVIC-wide.png", numatrix.Assets.CompanyLogo);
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

    /// <summary>Another company must be able to replace the whole look, so shared code may not know any brand.</summary>
    [Fact]
    public void Shared_code_names_no_edition_and_contains_no_brand_color()
    {
        var folder = Path.Combine(Repo.Root, "prototypes/white-label");
        var files = Directory.EnumerateFiles(folder, "*", SearchOption.AllDirectories)
            .Where(f => Path.GetExtension(f) is ".cs" or ".xaml" or ".json" or ".csproj").Where(f => !f.Contains("/bin/") && !f.Contains("/obj/") && !f.Contains(".Tests/")).ToList();
        foreach (var project in new[] { "Core", "Branding", "Configuration", "Desktop" })
            Assert.Contains(files, f => f.Contains($"/NexORIS.{project}/"));
        foreach (var file in files)
        {
            var text = File.ReadAllText(file);
            Assert.DoesNotMatch("(?i)numatrix|numanovi", text);
            if (file.EndsWith(".xaml"))
                Assert.All(System.Text.RegularExpressions.Regex.Matches(text, "#[0-9A-Fa-f]{6,8}"), m => Assert.Equal(PaperInk, m.Value));
        }
    }

    [Fact]
    public void Another_company_may_have_a_name_that_differs_only_in_capitals() =>
        Assert.DoesNotContain(Check("""{"identity":{"companyName":"NUMATRIX Bau GmbH","productName":"BauWerk"}}"""), f => f.Severity == Severity.Error);

    private const string PaperInk = "#1C1A20";

    [Fact]
    public void Unlicensed_font_is_not_used()
    {
        var typography = BrandProfile.Compose(Repo.BrandDefaults, Repo.Numatrix).Typography;
        Assert.Equal("Gotham Rounded", typography.Family);
        Assert.DoesNotContain("Gotham Rounded", typography.Usable());
    }

    [Theory]
    [InlineData("""{"themes":{"light":{"text":"#CCCCCC"}}}""", "contrast text, background")]
    [InlineData("""{"themes":{"light":{"series2":"#C7A96B"}}}""", "contrast series2, surface")]
    [InlineData("""{"palette":{"primary":"#FFFFFF"}}""", "contrast primary, paper")]
    [InlineData("""{"themes":{"dark":{"action":"red"}}}""", "themes.dark.action: schema format")]
    [InlineData("""{"palette":{"accent":"#12"}}""", "palette.accent: schema format")]
    [InlineData("""{"windowTitle":"{password}"}""", "windowTitle: placeholder")]
    [InlineData("""{"identity":{"attribution":"Powered by Nexoris"}}""", "identity.attribution: name NexORIS")]
    [InlineData("""{"documents":{"reportFooter":"Powered by Nexoris {pasword} a@b.rs"}}""", "documents.reportFooter: name NexORIS")]
    [InlineData("""{"documents":{"reportFooter":"Powered by Nexoris {pasword} a@b.rs"}}""", "documents.reportFooter: placeholder {pasword}")]
    [InlineData("""{"identity":{"exactNames":["NUMANOVIĆ"],"companyName":"Numanović"}}""", "identity.companyName: name NUMANOVIĆ")]
    [InlineData("""{"identity":{"productName":""}}""", "identity.productName: schema minimum length")]
    [InlineData("""{"identity":{"productName":null}}""", "missing")]
    [InlineData("""{"assets":{"icon":"../../SECURITY.svg"}}""", "assets.icon: schema format")]
    [InlineData("""{"assets":{"logoLight":"numatrix/Numatrix-light.png"}}""", "assets.logoLight: schema format")]
    [InlineData("""{"assets":{"companyLogo":"numanovic/logo.jpg"}}""", "assets.companyLogo: schema format")]
    [InlineData("""{"documents":{"letterhead":"sideways"}}""", "documents.letterhead: schema")]
    [InlineData("""{"assets":{"windowsIcon":"nexoris/NexORIS-icon.svg"}}""", "assets.windowsIcon: schema format")]
    [InlineData("""{"assets":{"icon":"nexoris/missing.svg"}}""", "assetMissing nexoris/missing.svg")]
    [InlineData("""{"corners":{"card":33}}""", "corners.card: schema maximum 32")]
    [InlineData("""{"motion":{"normal":5000}}""", "motion.normal: schema maximum")]
    [InlineData("""{"typography":{"weights":{"bold":750}}}""", "typography.weights.bold: schema one of")]
    [InlineData("""{"typography":{"family":"\\\\host\\share"}}""", "typography.family: schema format")]
    [InlineData("""{"typography":{"fallbacks":["../../x/#y"]}}""", "typography.fallbacks[0]: schema format")]
    [InlineData("""{"typography":{"family":"Paid Font","licenseConfirmed":false,"fallbacks":["Paid Font"]}}""", "fontFallback Paid Font")]
    [InlineData("""{"schemaVersion":2}""", "schemaVersion: schema must be 1")]
    [InlineData("""{"website":"javascript:alert(1)"}""", "website: schema format")]
    [InlineData("""{"vatRate":20}""", "vatRate: schema unknown setting")]
    public void Bad_profile_is_refused(string changes, string expected) => AssertError(expected, Check(changes));

    [Theory]
    [InlineData("<script/>")]
    [InlineData("<g onload='x()'/>")]
    [InlineData("<g style='fill:red'/>")]
    [InlineData("<svg viewBox='0 0 1 1'/>")]
    [InlineData("<path d='M0 0' fill='url(http://x)'/>")]
    [InlineData("<path d='M0 0' fill='banana'/>")]
    [InlineData(@"<path d='M0 0' fill='ContextColor \\host\s\p.icc 1.0,0,0,0'/>")]
    [InlineData("<path fill='none'/>")]
    [InlineData("<path d='M0 0' transform='rotate(45)'/>")]
    [InlineData("<rect width='1' height='NaN'/>")]
    [InlineData("<rect width='-1' height='5'/>")]
    [InlineData("<path d='M0 0L1e999 1e999'/>")]
    [InlineData("<path d='M0 0L99999999999999999999 1'/>")]
    [InlineData("<?xml-stylesheet href='http://x'?>")]
    public void Unsafe_logo_is_refused(string content) => AssertError("assetUnsafe x/logo.svg", CheckLogo($"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 10 10'>{content}</svg>"));

    [Theory]
    [InlineData("<svg xmlns='http://www.w3.org/2000/svg'/>")]
    [InlineData("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 0 10'/>")]
    [InlineData("<!DOCTYPE svg [<!ENTITY a 'b'>]><svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 1 1'/>")]
    [InlineData("not xml")]
    public void Broken_logo_is_refused(string svg) => AssertError("assetUnsafe x/logo.svg", CheckLogo(svg));

    [Fact]
    public void Deeply_nested_logo_is_refused_quickly()
    {
        var watch = System.Diagnostics.Stopwatch.StartNew();
        AssertError("too complex", CheckLogo("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 1 1'>" + string.Concat(Enumerable.Repeat("<g>", 100_000))));
        Assert.True(watch.Elapsed < TimeSpan.FromSeconds(5));
    }

    private static IReadOnlyList<BrandFinding> CheckLogo(string svg)
    {
        using var folder = new TempFolder();
        Directory.CreateDirectory(folder.File("x"));
        File.WriteAllText(folder.File("x/logo.svg"), svg);
        return Check("""{"assets":{"logoLight":"x/logo.svg","logoDark":null,"logoMono":null,"icon":null,"windowsIcon":null}}""", folder.Path);
    }

    [Theory]
    [InlineData("nexoris", 4)]
    [InlineData("numatrix", 18)]
    [InlineData("numanovic", 1)]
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
        BrandHistory Open() => new(folder.File("history.jsonl"), Validator(), Repo.Numatrix);
        var history = Open();
        history.Publish(Edition("Test"), basedOn: 1, "ana", "Trial");
        history.Rollback(1, basedOn: 2, "ana");

        var reopened = Open();
        Assert.Equal([1, 2, 3], reopened.Versions.Select(v => v.Number));
        Assert.Equal("NUMANOVIĆ Edition", reopened.Profile.Identity.EditionName);
        Assert.Equal("Test", (string?)reopened.Versions[1].Changes["identity"]!["editionName"]);
    }

    [Fact]
    public void Two_editors_cannot_overwrite_each_other()
    {
        using var folder = new TempFolder();
        BrandHistory Open() => new(folder.File("history.jsonl"), Validator(), Repo.Numatrix);
        var (ana, marko) = (Open(), Open());
        ana.Publish(Edition("Ana"), basedOn: 1, "ana", "First");
        Assert.Throws<BrandConflictException>(() => marko.Publish(Edition("Marko"), basedOn: 1, "marko", "Late"));
        Assert.Throws<BrandConflictException>(() => marko.Rollback(1, basedOn: 1, "marko"));
        Assert.Equal("Ana", marko.Profile.Identity.EditionName);
    }

    [Fact]
    public async Task Parallel_start_creates_one_first_version()
    {
        using var folder = new TempFolder();
        await Task.WhenAll(Enumerable.Range(0, 8).Select(_ => Task.Run(() => new BrandHistory(folder.File("history.jsonl"), Validator(), Repo.Numatrix))));
        Assert.Single(File.ReadAllLines(folder.File("history.jsonl")));
    }

    /// <summary>A delivery without the platform name must reach a computer that already ran the program, but not undo a person's work.</summary>
    [Theory]
    [InlineData(false)]
    [InlineData(true)]
    public void New_delivery_replaces_the_old_one_until_a_person_publishes(bool published)
    {
        using var folder = new TempFolder();
        var file = folder.File("history.jsonl");
        var old = (JsonObject)Repo.Numatrix.DeepClone();
        old["identity"]!["attribution"] = "Powered by NexORIS";
        var before = new BrandHistory(file, Validator(), old);
        if (published)
            before.Publish(old, 1, "admin", "Our choice");

        var after = new BrandHistory(file, Validator(), Repo.Numatrix);
        Assert.Equal(published ? "Powered by NexORIS" : null, after.Profile.Identity.Attribution);
        Assert.Equal(2, after.Versions.Count);
        Assert.Equal(2, new BrandHistory(file, Validator(), Repo.Numatrix).Versions.Count);
    }

    [Fact]
    public void Invalid_profile_cannot_be_published()
    {
        using var folder = new TempFolder();
        var history = new BrandHistory(folder.File("history.jsonl"), Validator(), []);
        var bad = (JsonObject)JsonNode.Parse("""{"themes":{"light":{"text":"#FFFFFF"}}}""")!;
        Assert.Throws<BrandRefusedException>(() => history.Publish(bad, 1, "ana", "Bad"));
        Assert.Single(history.Versions);
    }

    [Theory]
    [InlineData("{\"Number\":2,\"At")]
    [InlineData("null\n")]
    [InlineData("""{"Number":2147483647,"At":"2026-01-01T00:00:00+00:00","By":"x","Reason":"x","Changes":{}}""")]
    [InlineData("""{"Number":2,"At":"2026-01-01T00:00:00+00:00","By":"x","Reason":"x","Changes":null}""")]
    [InlineData("""{"Number":2,"At":"2026-01-01T00:00:00+00:00","By":"x","Reason":"x","Changes":{"website":null,"website":null}}""")]
    public void Damaged_line_is_reported_kept_and_does_not_stop_the_program(string line)
    {
        using var folder = new TempFolder();
        var file = folder.File("history.jsonl");
        _ = new BrandHistory(file, Validator(), Repo.Numatrix);
        File.AppendAllText(file, line);
        var history = new BrandHistory(file, Validator(), Repo.Numatrix);
        Assert.Equal((1, "Numatrix"), (history.DamagedLines, history.Profile.Identity.ProductName));

        history.Publish(Edition("Test"), basedOn: 1, "ana", "After the damage");
        var reopened = new BrandHistory(file, Validator(), Repo.Numatrix);
        Assert.Equal([1, 3], reopened.Versions.Select(v => v.Number));
        Assert.Equal(("Test", 1), (reopened.Profile.Identity.EditionName, reopened.DamagedLines));
        Assert.Contains(line.Trim(), File.ReadAllText(file));
    }

    [Theory]
    [InlineData(new byte[] { 0, 0, 1, 0 })]
    [InlineData(new byte[] { 0, 0, 1, 0, 1, 0, 16, 16, 0, 0, 1, 0, 32, 0, 255, 255, 0, 0, 22, 0, 0, 0 })]
    public void Broken_icon_is_refused(byte[] content)
    {
        using var folder = new TempFolder();
        Directory.CreateDirectory(folder.File("x"));
        File.WriteAllBytes(folder.File("x/app.ico"), content);
        AssertError("assetUnsafe x/app.ico", Check("""{"assets":{"logoLight":null,"logoDark":null,"logoMono":null,"icon":null,"windowsIcon":"x/app.ico"}}""", folder.Path));
    }

    /// <summary>The official logo, damaged in one way at a time.</summary>
    [Theory]
    [InlineData(0, 0, "not a PNG picture")]
    [InlineData(16, 1, "pixels")]          // width of 16 million
    [InlineData(22, 0, "pixels")]          // height of 250 becomes 0
    [InlineData(8 + 25, 200, "not a complete PNG picture")] // a chunk longer than the file
    public void Broken_company_logo_is_refused(int position, byte value, string reason)
    {
        var png = File.ReadAllBytes(Path.Combine(Repo.Assets, "numanovic/NUMANOVIC-wide.png"));
        png[position] = value;
        if (position == 22)
            png[23] = value;
        AssertError(reason, CheckPicture(png));
    }

    [Fact]
    public void Half_or_very_large_company_logo_is_refused()
    {
        var png = File.ReadAllBytes(Path.Combine(Repo.Assets, "numanovic/NUMANOVIC-wide.png"));
        AssertError("not a complete PNG picture", CheckPicture(png[..(png.Length / 2)]));
        AssertError("not a PNG picture", CheckPicture(png[..20]));
        AssertError("larger than 1 MB", CheckPicture([.. png, .. new byte[1_000_000]]));
        Assert.DoesNotContain(CheckPicture(png), f => f.Severity == Severity.Error);
    }

    private static IReadOnlyList<BrandFinding> CheckPicture(byte[] content)
    {
        using var folder = new TempFolder();
        Directory.CreateDirectory(folder.File("x"));
        File.WriteAllBytes(folder.File("x/logo.png"), content);
        return Check("""{"assets":{"logoLight":null,"logoDark":null,"logoMono":null,"icon":null,"windowsIcon":null,"companyLogo":"x/logo.png"}}""", folder.Path);
    }

    [Fact]
    public void Stored_version_that_breaks_a_rule_is_skipped()
    {
        using var folder = new TempFolder();
        var file = folder.File("history.jsonl");
        _ = new BrandHistory(file, Validator(), Repo.Numatrix);
        File.AppendAllText(file, """{"Number":2,"At":"2026-01-01T00:00:00+00:00","By":"x","Reason":"by hand","Changes":{"palette":{"primary":"red"}}}""" + "\n");
        Assert.Equal("Numatrix", new BrandHistory(file, Validator(), Repo.Numatrix).Profile.Identity.ProductName);
    }

    private static JsonObject Edition(string name) => JsonMergePatch.Apply(Repo.Numatrix, new JsonObject { ["identity"] = new JsonObject { ["editionName"] = name } });

    [Fact]
    public void Business_code_does_not_depend_on_branding()
    {
        foreach (var assembly in new[] { typeof(TenantId).Assembly, typeof(CompanyConfigurationPolicy).Assembly })
            Assert.DoesNotContain(assembly.GetReferencedAssemblies(), (AssemblyName a) => a.Name == "NexORIS.Branding");
    }
}
