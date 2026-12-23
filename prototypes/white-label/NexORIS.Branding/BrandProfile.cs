using System.Text.Json;
using System.Text.Json.Nodes;
using System.Text.Json.Serialization;
using NexORIS.Core;

namespace NexORIS.Branding;

public sealed record BrandIdentity(string ProductName, string? EditionName = null, string? CompanyName = null,
    string? Attribution = null, IReadOnlyDictionary<string, string>? Taglines = null);

public sealed record BrandAssets(string? LogoLight = null, string? LogoDark = null, string? LogoMono = null, string? Icon = null,
    string? WindowsIcon = null, string? SplashImage = null, string? LoginImage = null)
{
    public IEnumerable<string> All() =>
        new[] { LogoLight, LogoDark, LogoMono, Icon, WindowsIcon, SplashImage, LoginImage }.OfType<string>();
}

public sealed record BrandPalette(string Primary, string Secondary, string Accent);

public sealed record BrandTheme(string Background, string Surface, string SurfaceAlt, string Text, string TextMuted, string Border,
    string Action, string OnAction, string Navigation, string OnNavigation, string NavigationAccent, string Focus);

public sealed record BrandThemes(BrandTheme Light, BrandTheme Dark);

public sealed record BrandTypography(string Family, bool LicenseConfirmed, IReadOnlyList<string> Fallbacks)
{
    /// <summary>A font without a confirmed licence is never used, even when it is installed.</summary>
    public IReadOnlyList<string> Usable() => LicenseConfirmed ? [Family, .. Fallbacks] : Fallbacks;
}

public sealed record BrandHeading(string Title, string? Subtitle = null);

public sealed record BrandLogin(string Title, string? Message = null);

public sealed record BrandDocuments(string InvoiceTemplate, string ContractTemplate, string EmailTemplate, bool PdfShowLogo,
    string? ReportHeader = null, string? ReportFooter = null, string? EmailSignature = null);

public sealed record BrandDashboard(string Title);

public sealed record BrandSupport(string? Email = null, string? Phone = null, string? Hours = null);

public sealed record BrandProfile(int SchemaVersion, string ProfileId, BrandIdentity Identity, BrandAssets Assets, BrandPalette Palette,
    BrandThemes Themes, BrandTypography Typography, BrandHeading Splash, BrandLogin Login, string WindowTitle, BrandDocuments Documents,
    BrandDashboard Dashboard, IReadOnlyDictionary<string, string> ModuleNames, BrandSupport Support, string? Website = null, string? Copyright = null)
{
    private static readonly JsonSerializerOptions Options = new(JsonSerializerDefaults.Web)
    {
        UnmappedMemberHandling = JsonUnmappedMemberHandling.Disallow,
        RespectNullableAnnotations = true,
        RespectRequiredConstructorParameters = true,
        NumberHandling = JsonNumberHandling.Strict,
        PropertyNameCaseInsensitive = false,
    };

    /// <summary>Product defaults plus the changes of one company.</summary>
    public static BrandProfile Compose(JsonObject defaults, JsonObject? changes) =>
        JsonMergePatch.Apply(defaults, changes).Deserialize<BrandProfile>(Options)!;

    /// <summary>Same module, different name: the brand supplies the prefix and may override a single name.</summary>
    public string ModuleName(string id, string name) => ModuleNames.GetValueOrDefault(id) ?? $"{Identity.ProductName} {name}";

    public string? Tagline(string language) => Identity.Taglines?.GetValueOrDefault(language) ?? Identity.Taglines?.GetValueOrDefault("en");

    public string? Expand(string? template, string language, string? module = null, int page = 1, int pages = 1) => template?
        .Replace("{product}", Identity.ProductName).Replace("{edition}", Identity.EditionName).Replace("{company}", Identity.CompanyName)
        .Replace("{attribution}", Identity.Attribution).Replace("{tagline}", Tagline(language)).Replace("{module}", module)
        .Replace("{page}", page.ToString()).Replace("{pages}", pages.ToString());
}
