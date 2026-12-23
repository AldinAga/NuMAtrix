using System.ComponentModel;
using System.IO;
using System.Text.Json;
using System.Text.Json.Nodes;
using System.Windows;
using System.Windows.Media;
using NexORIS.Branding;
using NexORIS.Core;

namespace NexORIS.Desktop;

public sealed record Kpi(string Label, string Value, string Note);

public sealed record Payment(string Due, string Partner, string Document, string Amount, string Status);

public sealed class ModuleRow(ModuleDefinition module, string name, Action changed)
{
    private bool _active = true;
    public string Id => module.Id;
    public string Name => name;
    public string Requires => string.Join(", ", module.Requires);
    public bool CanChange => !module.AlwaysOn;
    public bool Active
    {
        get => _active;
        set
        {
            _active = value;
            changed();
        }
    }
}

/// <summary>
/// State of the window. It knows profiles only as data: there is no "if Numatrix" anywhere in this program.
/// </summary>
public sealed class Shell : INotifyPropertyChanged
{
    private static readonly string Home = AppContext.BaseDirectory;
    private static readonly string Assets = Path.Combine(Home, "assets", "branding");
    private readonly JsonObject _defaults = Read("config/defaults/branding.json");
    private readonly ModuleCatalog _catalog = ModuleCatalog.Load(Path.Combine(Home, "config/defaults/modules.json"));
    private readonly Dictionary<string, string> _texts;
    private readonly string _language;
    private BrandHistory _history = null!;
    private string _profileId = "", _page;
    private bool _dark;

    public Shell(string language, string profile, bool dark, string page)
    {
        (_language, _dark, _page) = (language, dark, page);
        _texts = JsonSerializer.Deserialize<Dictionary<string, string>>(File.ReadAllText(Path.Combine(Home, "lang", language + ".json")))!;
        Profiles = ["nexoris", .. Directory.GetDirectories(Path.Combine(Home, "config/company-profiles")).Select(d => Path.GetFileName(d)!).Order()];
        ProfileId = profile;
    }

    public event PropertyChangedEventHandler? PropertyChanged;

    public string this[string key] => _texts[key];
    public IReadOnlyList<string> Profiles { get; }
    public BrandProfile Brand { get; private set; } = null!;

    public string ProfileId
    {
        get => _profileId;
        set
        {
            _profileId = value;
            var folder = Directory.CreateDirectory(Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "NexORIS.Prototype"));
            var changes = value == "nexoris" ? new JsonObject() : Read($"config/company-profiles/{value}/branding.json");
            _history = new BrandHistory(Path.Combine(folder.FullName, value + ".jsonl"), _defaults, changes, Assets);
            Modules = [];
            LoadEditor();
            Show(_history.Profile);
        }
    }

    public bool Dark
    {
        get => _dark;
        set
        {
            _dark = value;
            Show(Brand);
        }
    }

    public string Page
    {
        get => _page;
        set
        {
            _page = value;
            Refresh();
        }
    }

    // What the active profile gives to the window
    public ImageSource? Logo => Image(_dark ? Brand.Assets.LogoDark : Brand.Assets.LogoLight);
    /// <summary>The navigation is dark in every theme, so it takes the logo for dark surfaces.</summary>
    public ImageSource? NavigationLogo => Image(Brand.Assets.LogoDark);
    /// <summary>Paper is always light, whatever theme the screen uses.</summary>
    public ImageSource? PaperLogo => Image(Brand.Assets.LogoLight);
    /// <summary>A document is issued by the company, not by the program.</summary>
    public string PaperName => Brand.Identity.CompanyName ?? ProductName;
    public Brush PaperBrush => new SolidColorBrush((Color)ColorConverter.ConvertFromString(Brand.Palette.Primary));
    public string ProductName => Brand.Identity.ProductName;
    public Visibility NameVisibility => NavigationLogo is null ? Visibility.Visible : Visibility.Collapsed;
    public Visibility LogoVisibility => NavigationLogo is null ? Visibility.Collapsed : Visibility.Visible;
    public string Edition => Brand.Identity.EditionName ?? "";
    public string Attribution => Brand.Identity.Attribution ?? "";
    public string PageTitle => _page == "executive" ? Text(Brand.Dashboard.Title) : this["nav." + _page];
    public string WindowTitle => Text(Brand.WindowTitle);
    public string LoginTitle => Text(Brand.Login.Title);
    public string LoginMessage => Text(Brand.Login.Message);
    public string DocumentHeader => Text(Brand.Documents.ReportHeader);
    public string DocumentFooter => Text(Brand.Documents.ReportFooter);
    public string Website => Brand.Website ?? "";

    public IReadOnlyList<Kpi> Kpis =>
    [
        new(this["kpi.liquidity"], "8.420.000", this["kpi.liquidity.n"]), new(this["kpi.in"], "5.310.000", this["kpi.in.n"]),
        new(this["kpi.out"], "6.875.000", this["kpi.out.n"]), new(this["kpi.overdue"], "940.000", this["kpi.overdue.n"]),
        new(this["kpi.receivables"], "3.260.000", this["kpi.receivables.n"]), new(this["kpi.claims"], "7", this["kpi.claims.n"]),
    ];

    public IReadOnlyList<Payment> Payments =>
    [
        new("18.12.2026.", "Dobavljač A (demo)", "UF-0001", "540.000,00", this["st.overdue"]),
        new("21.12.2026.", "Dobavljač B (demo)", "UF-0002", "400.000,00", this["st.overdue"]),
        new("28.12.2026.", "Dobavljač C (demo)", "UF-0003", "1.250.000,00", this["st.approved"]),
        new("05.01.2027.", "Dobavljač D (demo)", "UF-0004", "685.000,00", this["st.planned"]),
        new("15.01.2027.", "Dobavljač A (demo)", "UF-0005", "2.100.000,00", this["st.planned"]),
        new("20.01.2027.", "Dobavljač E (demo)", "UF-0006", "1.900.000,00", this["st.planned"]),
    ];

    // Branding page
    public string EditProduct { get; set; } = "";
    public string EditEdition { get; set; } = "";
    public string EditCompany { get; set; } = "";
    public string EditAction { get; set; } = "";
    public string EditOnAction { get; set; } = "";
    public string EditNavigation { get; set; } = "";
    public string EditAccent { get; set; } = "";
    public string EditReason { get; set; } = "";
    public IReadOnlyList<string> Findings { get; private set; } = [];
    public IReadOnlyList<BrandVersion> Versions => [.. _history.Versions.Reverse()];
    public BrandVersion? SelectedVersion { get; set; }

    public void Preview()
    {
        var (profile, findings) = BrandValidator.Check(_defaults, Draft(), Assets);
        Findings = Describe(findings);
        if (profile is not null && findings.All(f => f.Severity != Severity.Error))
            Show(profile);
        else
            Refresh();
    }

    public void Publish()
    {
        try
        {
            _history.Publish(Draft(), _history.Current.Number, this["user"], EditReason);
            EditReason = "";
            Show(_history.Profile);
            Findings = Describe(_history.Validate(_history.Current.Changes));
            Refresh();
        }
        catch (Exception e) when (e is InvalidOperationException or ArgumentException or BrandConflictException)
        {
            Findings = [e.Message];
            Refresh();
        }
    }

    public void Restore()
    {
        if (SelectedVersion is null)
            return;
        _history.Rollback(SelectedVersion.Number, this["user"]);
        LoadEditor();
        Show(_history.Profile);
    }

    // Modules page
    public IReadOnlyList<ModuleRow> Modules { get; private set; } = [];
    public string ModuleCheck
    {
        get
        {
            var problems = _catalog.Check(Modules.Where(m => m.Active).Select(m => m.Id).ToHashSet());
            return problems.Count == 0 ? this["mod.ok"] : "⚠ " + string.Join("; ", problems);
        }
    }

    private static JsonObject Read(string file) => (JsonObject)JsonNode.Parse(File.ReadAllText(Path.Combine(Home, file)))!;

    private static DrawingImage? Image(string? asset) => asset is null ? null : SvgLogo.Load(Path.Combine(Assets, asset));

    private string Text(string? template) => Brand.Expand(template, _language, PageName()) ?? "";

    private string PageName() => _page == "executive" ? Brand.ModuleName("executive", _catalog["executive"].Name) : this["nav." + _page];

    private void Refresh() => PropertyChanged?.Invoke(this, new(null));

    private IReadOnlyList<string> Describe(IEnumerable<BrandFinding> findings)
    {
        var lines = findings.Select(f => $"{(f.Severity == Severity.Error ? "⛔ " + this["br.error"] : "⚠ " + this["br.warning"])}: {f.Path}. {f.Message}").ToList();
        return findings.Any(f => f.Severity == Severity.Error) ? lines : [this["br.ok"], .. lines];
    }

    private void LoadEditor()
    {
        var p = _history.Profile;
        (EditProduct, EditEdition, EditCompany) = (p.Identity.ProductName, p.Identity.EditionName ?? "", p.Identity.CompanyName ?? "");
        (EditAction, EditOnAction, EditNavigation, EditAccent) = (p.Themes.Light.Action, p.Themes.Light.OnAction, p.Themes.Light.Navigation, p.Themes.Light.NavigationAccent);
        Findings = Describe(_history.Validate(_history.Current.Changes));
    }

    private JsonObject Draft()
    {
        static string? Optional(string text) => string.IsNullOrWhiteSpace(text) ? null : text.Trim();
        var edits = new JsonObject
        {
            ["identity"] = new JsonObject { ["productName"] = EditProduct.Trim(), ["editionName"] = Optional(EditEdition), ["companyName"] = Optional(EditCompany) },
            ["themes"] = new JsonObject
            {
                ["light"] = new JsonObject { ["action"] = EditAction.Trim(), ["onAction"] = EditOnAction.Trim(), ["navigation"] = EditNavigation.Trim(), ["navigationAccent"] = EditAccent.Trim() },
            },
        };
        return JsonMergePatch.Apply(_history.Current.Changes, edits);
    }

    private void Show(BrandProfile profile)
    {
        Brand = profile;
        var theme = _dark ? profile.Themes.Dark : profile.Themes.Light;
        var resources = Application.Current.Resources;
        foreach (var token in typeof(BrandTheme).GetProperties().Where(p => p.PropertyType == typeof(string)))
            resources[token.Name + "Brush"] = new SolidColorBrush((Color)ColorConverter.ConvertFromString((string)token.GetValue(theme)!));
        var hover = (Color)ColorConverter.ConvertFromString(theme.OnNavigation);
        hover.A = 32;
        resources["NavigationHoverBrush"] = new SolidColorBrush(hover);
        resources["BrandFont"] = new FontFamily(string.Join(", ", profile.Typography.Usable()));
        var inactive = Modules.Where(m => !m.Active).Select(m => m.Id).ToHashSet();
        Modules = [.. _catalog.Modules.Select(m => new ModuleRow(m, profile.ModuleName(m.Id, m.Name), Refresh) { Active = !inactive.Contains(m.Id) })];
        Refresh();
    }
}
