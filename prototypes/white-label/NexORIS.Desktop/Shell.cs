using System.ComponentModel;
using System.Globalization;
using System.IO;
using System.Text.Json;
using System.Text.Json.Nodes;
using System.Windows;
using System.Windows.Data;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using NexORIS.Branding;
using NexORIS.Core;
using NexORIS.Demo;
using NexORIS.Desktop.Daily;
using NexORIS.Desktop.Theme;

namespace NexORIS.Desktop;

public sealed record Kpi(string Label, string Value, string Note);

public sealed record Payment(string Due, string Partner, string Document, string Amount, string Kind, string Status);

/// <param name="Kind">Success, Warning, Danger or Neutral: picks the icon and its color.</param>
public sealed record Notice(string Kind, string Text);

/// <summary>One week of the cash flow, in RSD.</summary>
public sealed record FlowWeek(string Week, decimal Receipts, decimal Obligations, string Detail)
{
    private const decimal PixelsPerMillion = 45;
    public double InHeight => (double)(Receipts / 1_000_000 * PixelsPerMillion);
    public double OutHeight => (double)(Obligations / 1_000_000 * PixelsPerMillion);
    public Visibility NoReceipts => Receipts == 0 ? Visibility.Visible : Visibility.Collapsed;
    public Visibility NoObligations => Obligations == 0 ? Visibility.Visible : Visibility.Collapsed;
    public string In => Amount(Receipts);
    public string Out => Amount(Obligations);
    internal static string Amount(decimal value) => (value / 1_000_000).ToString("0.00", CultureInfo.GetCultureInfo("sr-Latn-RS"));
}

public sealed record VersionRow(BrandVersion Version, string Reason);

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
/// State of the window. It knows profiles only as data: no company or edition is named anywhere in this program.
/// </summary>
public sealed class Shell : INotifyPropertyChanged
{
    private static readonly string Home = AppContext.BaseDirectory;
    private static readonly string Assets = Path.Combine(Home, "assets", "branding");
    private readonly BrandValidator _validator = new(Read("config/defaults/branding.json"), Read("config/schemas/branding.schema.json"), Assets);
    private readonly ModuleCatalog _catalog = ModuleCatalog.Load(Path.Combine(Home, "config/defaults/modules.json"));
    private readonly Dictionary<string, string> _texts;
    private readonly string _language, _data;
    private BrandHistory _history = null!;
    private string _profileId = "", _page, _moduleSearch = "";
    private bool _dark;
    /// <summary>The version the editor started from; publishing is refused when someone published after it.</summary>
    private int _basedOn;

    /// <param name="profile">Empty means the installed company, or the plain product when there is not exactly one.</param>
    /// <param name="data">Folder for the brand versions; tests pass their own.</param>
    public Shell(string language, string profile, bool dark, string page, string? data = null)
    {
        _data = data ?? Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "NexORIS.Prototype");
        (_language, _dark, _page) = (language, dark, page);
        _texts = JsonSerializer.Deserialize<Dictionary<string, string>>(File.ReadAllText(Path.Combine(Home, "lang", language + ".json")))!;
        Daily = new(DemoCompany.Create(PermissionCatalog.Load(Path.Combine(Home, "config/defaults/permissions.json"))), key => this[key], Notify, opened => Page = opened);
        var papers = new SampleDocuments(key => this[key], Daily.Store.Travel);
        Documents = papers.All();
        Daily.Print = paper =>
        {
            Document = papers.Of(paper);
            Page = "document";
        };
        DocumentList = new ListCollectionView(Documents.ToList()) { GroupDescriptions = { new PropertyGroupDescription(nameof(SampleDocument.Group)) }, Filter = d => Allows((SampleDocument)d) };
        Document = Documents[0];
        OpenAs(page);
        Profiles = ["nexoris", .. Directory.GetDirectories(Path.Combine(Home, "config/company-profiles")).Select(d => Path.GetFileName(d)!).Order()];
        ProfileId = profile.Length > 0 ? profile : Profiles.Count == 2 ? Profiles[1] : Profiles[0];
    }

    public event PropertyChangedEventHandler? PropertyChanged;

    public string this[string key] => _texts[key];
    public IReadOnlyList<string> Profiles { get; }
    /// <summary>Sale, orders, stock and item card.</summary>
    public DailyWork Daily { get; }
    public BrandProfile Brand { get; private set; } = null!;

    public string ProfileId
    {
        get => _profileId;
        set
        {
            _profileId = value;
            Directory.CreateDirectory(_data);
            var changes = value == "nexoris" ? new JsonObject() : Read($"config/company-profiles/{value}/branding.json");
            _history = new BrandHistory(Path.Combine(_data, value + ".jsonl"), _validator, changes);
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

    /// <summary>Reads the tokens again, for example after Windows switched high contrast on.</summary>
    public void Reload() => Show(Brand);

    public string Page
    {
        get => _page;
        set
        {
            if (!Allows(value))
            {
                Notify("Warning", this["e.permission"]);
                return;
            }
            _page = value;
            // The person or the permissions may have changed since the list was shown.
            if (!Allows(Document))
                Document = Documents[0];
            DocumentList.Refresh();
            Refresh();
        }
    }

    /// <summary>A person needs one of these to see the page; the other pages are open to everybody.</summary>
    private static readonly Dictionary<string, string[]> Needs = new()
    {
        ["sale"] = ["sale.create"], ["orders"] = ["order.manage", "order.deliver"], ["requests"] = ["discount.approve"], ["users"] = [AccessBook.Manage], ["recipients"] = [ReportRecipients.Manage],
    };

    public bool Allows(string page) => !Needs.TryGetValue(page, out var permissions) || permissions.Any(Daily.Store.May);

    /// <summary>Documents that show purchase prices or salaries, with the permission that opens them.</summary>
    private static readonly Dictionary<string, string> Confidential = new()
    {
        ["purchase"] = "price.purchase.read", ["return"] = "price.purchase.read", ["costing"] = "price.purchase.read", ["finished"] = "price.purchase.read", ["kpr"] = "price.purchase.read",
        ["assetinuse"] = "price.purchase.read", ["assetcard"] = "price.purchase.read", ["depreciation"] = "price.purchase.read", ["assetwriteoff"] = "price.purchase.read",
        ["payslip"] = "payroll.read", ["payroll"] = "payroll.read",
    };

    public bool Allows(SampleDocument document) => !Confidential.TryGetValue(document.Id, out var permission) || Daily.Store.May(permission);

    public string UserName => Daily.Store.User.Name;
    public string UserButton => $"{this["user.now"]}: {UserName}";
    public string DeskOf(UserAccount user) => user.Title == user.Name.Replace(" (demo)", "") ? user.Name : $"{user.Name}, {user.Title}";

    /// <summary>Only the demo changes the person without a password.</summary>
    public void SignIn(string user)
    {
        Daily.SignIn(user);
        Page = Allows(_page) ? _page : new[] { "sale", "orders", "requests", "users", "recipients" }.FirstOrDefault(Allows) ?? "stock";
    }

    /// <summary>Opens the page as the first person who may see it.</summary>
    public void OpenAs(string page)
    {
        if (!Allows(page))
            Daily.SignIn(Daily.Store.Access.Users.First(u => Needs[page].Any(p => Daily.Store.Access.May(u.Id, p))).Id);
        Page = page;
    }

    // What the active profile gives to the window
    public ImageSource? Logo => Image(_dark ? Brand.Assets.LogoDark : Brand.Assets.LogoLight);
    public ImageSource? LoginLogo => Brand.Assets.LoginImage is null ? Logo : Image(Brand.Assets.LoginImage);
    /// <summary>The splash screen uses the navigation color as its background.</summary>
    public ImageSource? SplashLogo => Image(Brand.Assets.SplashImage ?? Brand.Assets.LogoDark);
    public string SplashTitle => Text(Brand.Splash.Title);
    public string SplashSubtitle => Text(Brand.Splash.Subtitle);
    public string Tagline => Brand.Tagline(_language) ?? "";
    public ImageSource? WindowIcon => Load(Brand.Assets.WindowsIcon, Picture);
    /// <summary>The navigation is dark in every theme, so it takes the logo for dark surfaces.</summary>
    public ImageSource? NavigationLogo => Image(Brand.Assets.LogoDark);
    /// <summary>Paper is always light, whatever theme the screen uses.</summary>
    public ImageSource? PaperLogo => Image(Brand.Assets.CompanyLogo ?? (Brand.Identity.CompanyName is null ? Brand.Assets.LogoLight : null));
    public Visibility PaperLogoVisibility => PaperLogo is null ? Visibility.Collapsed : Visibility.Visible;
    public Visibility PaperNameVisibility => PaperLogo is null ? Visibility.Visible : Visibility.Collapsed;
    public Visibility SplitLetterhead => Brand.Documents.Letterhead == "split" ? Visibility.Visible : Visibility.Collapsed;
    public Visibility CenteredLetterhead => Brand.Documents.Letterhead == "centered" ? Visibility.Visible : Visibility.Collapsed;
    /// <summary>A document is issued by the company, not by the program, so a program logo never stands for the company.</summary>
    public string PaperName => Brand.Identity.CompanyName ?? ProductName;
    public Brush PaperBrush => new SolidColorBrush((Color)ColorConverter.ConvertFromString(Brand.Palette.Primary));
    public string ProductName => Brand.Identity.ProductName;
    public Visibility NameVisibility => NavigationLogo is null ? Visibility.Visible : Visibility.Collapsed;
    public Visibility LogoVisibility => NavigationLogo is null ? Visibility.Collapsed : Visibility.Visible;
    public string Edition => Brand.Identity.EditionName ?? "";
    public string Attribution => Brand.Identity.Attribution ?? "";
    /// <summary>A company that does not name the platform shows its own edition instead.</summary>
    public string NavigationFooter => Brand.Identity.Attribution ?? Edition;
    /// <summary>Comparing brands is for demonstrations. A company sees only its own, so the switch is asked for at the start.</summary>
    public bool CanSwitchBrand { get; init; }
    public Visibility BrandSwitchVisibility => CanSwitchBrand ? Visibility.Visible : Visibility.Collapsed;
    public string PageTitle => _page == "executive" ? Text(Brand.Dashboard.Title) : this["nav." + _page];
    public string WindowTitle => Text(Brand.WindowTitle);
    public string LoginTitle => Text(Brand.Login.Title);
    public string LoginMessage => Text(Brand.Login.Message);
    public string DocumentHeader => Text(Brand.Documents.ReportHeader);
    public Visibility DocumentHeaderVisibility => DocumentHeader.Length == 0 ? Visibility.Collapsed : Visibility.Visible;
    public string DocumentFooter => Text(Brand.Documents.ReportFooter);
    public string Website => Brand.Website ?? "";

    // Documents page
    public IReadOnlyList<SampleDocument> Documents { get; }
    public ListCollectionView DocumentList { get; }
    public SampleDocument Document
    {
        get;
        set
        {
            // The list reports null whenever it is filled again or the document was filled in from an order; that is not a choice of the person.
            if (value is null || !Allows(value))
                return;
            field = value;
            Refresh();
        }
    }
    public Visibility OutgoingVisibility => Document.Internal ? Visibility.Collapsed : Visibility.Visible;
    public Visibility InternalVisibility => Document.Internal ? Visibility.Visible : Visibility.Collapsed;
    public Visibility ReportVisibility => Document.Id == "report" ? Visibility.Visible : Visibility.Collapsed;
    public Visibility DocumentVisibility => Document.Id == "report" ? Visibility.Collapsed : Visibility.Visible;
    /// <summary>A light tone of the company color. The text on it keeps the ink color, so any company color stays readable.</summary>
    public Brush PaperTint
    {
        get
        {
            var c = (Color)ColorConverter.ConvertFromString(Brand.Palette.Primary);
            static byte Mix(byte value) => (byte)(255 - (255 - value) * 0.08);
            return new SolidColorBrush(Color.FromRgb(Mix(c.R), Mix(c.G), Mix(c.B)));
        }
    }
    public SampleReport Report { get; } = SampleReport.Demo;

    public IReadOnlyList<Kpi> Kpis =>
    [
        new(this["kpi.liquidity"], "8.420.000", this["kpi.liquidity.n"]), new(this["kpi.in"], "5.310.000", this["kpi.in.n"]),
        new(this["kpi.out"], "6.875.000", this["kpi.out.n"]), new(this["kpi.overdue"], "940.000", this["kpi.overdue.n"]),
        new(this["kpi.receivables"], "3.260.000", this["kpi.receivables.n"]), new(this["kpi.claims"], "7", this["kpi.claims.n"]),
    ];

    public IReadOnlyList<Payment> Payments =>
    [
        new("18.12.2026.", "Dobavljač A (demo)", "UF-0001", "540.000,00", "Danger", this["st.overdue"]),
        new("21.12.2026.", "Dobavljač B (demo)", "UF-0002", "400.000,00", "Danger", this["st.overdue"]),
        new("28.12.2026.", "Dobavljač C (demo)", "UF-0003", "1.250.000,00", "Success", this["st.approved"]),
        new("05.01.2027.", "Dobavljač D (demo)", "UF-0004", "685.000,00", "Neutral", this["st.planned"]),
        new("15.01.2027.", "Dobavljač A (demo)", "UF-0005", "2.100.000,00", "Neutral", this["st.planned"]),
        new("20.01.2027.", "Dobavljač E (demo)", "UF-0006", "1.900.000,00", "Neutral", this["st.planned"]),
    ];

    /// <summary>Overdue items are not here: they are in the table and in their own figure.</summary>
    public IReadOnlyList<FlowWeek> Flow => [Week("23.12.", 1.42m, 1.25m), Week("30.12.", 0.98m, 0.685m), Week("06.01.", 1.13m, 0), Week("13.01.", 1.24m, 2.1m), Week("20.01.", 0.54m, 1.9m, "22.01.")];

    /// <summary>What a screen reader says instead of the picture.</summary>
    public string FlowSummary => $"{this["flow.title"]}. {this["flow.unit"]}. " + string.Join("; ", Flow.Select(f => f.Detail.Replace("\n", ", ")));

    /// <param name="until">Last day, when the 30 days end before the week does.</param>
    private FlowWeek Week(string from, decimal receipts, decimal obligations, string? until = null) => new(from, receipts * 1_000_000, obligations * 1_000_000,
        $"{this["flow.week"]} {from}{(until is null ? "" : $" ({this["flow.until"]} {until})")}\n{this["flow.in"]}: {FlowWeek.Amount(receipts * 1_000_000)}\n{this["flow.out"]}: {FlowWeek.Amount(obligations * 1_000_000)}");

    // Components page
    public double Progress { get; private set; } = 40;
    public string ProgressText => $"{this["cmp.progress"]}: {Progress:0}%";

    public void Advance()
    {
        Progress = Progress >= 100 ? 0 : Progress + 20;
        Refresh();
    }

    // Notification
    public Notice? Notice { get; private set; }
    public Visibility NoticeVisibility => Notice is null ? Visibility.Collapsed : Visibility.Visible;

    public void Notify(string kind, string text)
    {
        Notice = null;
        Refresh();
        Notice = new(kind, text);
        Refresh();
    }

    public void CloseNotice()
    {
        Notice = null;
        Refresh();
    }

    // Branding page
    public string EditProduct { get; set; } = "";
    public string EditEdition { get; set; } = "";
    public string EditCompany { get; set; } = "";
    public string EditAction { get; set; } = "";
    public string EditOnAction { get; set; } = "";
    public string EditNavigation { get; set; } = "";
    public string EditAccent { get; set; } = "";
    public string EditReason { get; set; } = "";
    public IReadOnlyList<Notice> Findings { get; private set; } = [];
    public IReadOnlyList<BrandVersion> Versions => [.. _history.Versions.Reverse()];
    public IReadOnlyList<VersionRow> VersionRows => [.. Versions.Select(v => new VersionRow(v, Reason(v)))];
    public VersionRow? SelectedRow
    {
        get => VersionRows.FirstOrDefault(r => r.Version.Number == SelectedVersion?.Number);
        set => SelectedVersion = value?.Version;
    }
    public BrandVersion? SelectedVersion { get; set; }

    public void Preview()
    {
        var (profile, findings) = _validator.Check(Draft());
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
            _history.Publish(Draft(), _basedOn, this["user"], EditReason);
            LoadEditor();
            Show(_history.Profile);
            Notify("Success", $"{this["br.published"]} {_history.Current.Number}.");
        }
        catch (Exception e) when (e is BrandRefusedException or ArgumentException or BrandConflictException or IOException)
        {
            Refuse(e);
        }
    }

    private void Refuse(Exception e)
    {
        Findings = e switch
        {
            BrandRefusedException refused => Describe(refused.Findings),
            BrandConflictException conflict => [new("Danger", string.Format(this["br.conflict"], conflict.Newest))],
            IOException => [new("Danger", this["br.busy"])],
            _ => [new("Danger", this["br.noreason"])],
        };
        Notify("Danger", this["br.refused"]);
    }

    public DialogText RestoreQuestion => new(this["br.confirm"], this["br.confirm.t"], this["br.back"], this["cancel"]);

    public void Restore()
    {
        if (SelectedVersion is null)
            return;
        try
        {
            _history.Rollback(SelectedVersion.Number, _basedOn, this["user"]);
        }
        catch (Exception e) when (e is BrandRefusedException or BrandConflictException or IOException)
        {
            // Today's rules may refuse a version that was fine when it was published.
            Refuse(e);
            return;
        }
        LoadEditor();
        Show(_history.Profile);
        Notify("Success", $"{this["br.restored"]} {_history.Current.Number}.");
    }

    // Modules page
    public string ModuleSearch
    {
        get => _moduleSearch;
        set
        {
            _moduleSearch = value;
            Refresh();
        }
    }
    public IReadOnlyList<ModuleRow> VisibleModules =>
        [.. Modules.Where(m => m.Name.Contains(_moduleSearch, StringComparison.CurrentCultureIgnoreCase) || m.Id.Contains(_moduleSearch, StringComparison.OrdinalIgnoreCase))];

    public IReadOnlyList<ModuleRow> Modules { get; private set; } = [];
    public Notice ModuleCheck
    {
        get
        {
            var problems = _catalog.Check(Modules.Where(m => m.Active).Select(m => m.Id).ToHashSet());
            return problems.Count == 0 ? new("Success", this["mod.ok"]) : new("Warning", string.Join("; ", problems));
        }
    }

    private static JsonObject Read(string file) => (JsonObject)JsonNode.Parse(File.ReadAllText(Path.Combine(Home, file)))!;

    private static ImageSource? Image(string? asset) =>
        Load(asset, file => file.EndsWith(".png", StringComparison.Ordinal) ? Picture(file) : SvgLogo.Load(file));

    /// <summary>Reads the file first: given a path, Windows keeps a damaged picture locked, so nobody could replace it.</summary>
    internal static BitmapFrame Picture(string file) =>
        BitmapFrame.Create(new MemoryStream(File.ReadAllBytes(file)), BitmapCreateOptions.None, BitmapCacheOption.OnLoad);

    /// <summary>A logo that cannot be drawn becomes the name in letters; it must never stop the program.</summary>
    internal static ImageSource? Load(string? asset, Func<string, ImageSource> read)
    {
        if (asset is null)
            return null;
        try
        {
            return read(Path.Combine(Assets, asset));
        }
        catch (Exception e) when (e is IOException or FormatException or System.Xml.XmlException or NotSupportedException or ArgumentException or OverflowException
            or InvalidOperationException or UnauthorizedAccessException or System.Runtime.InteropServices.COMException)
        {
            return null;
        }
    }

    private string Text(string? template) => Brand.Expand(template, _language, PageName()) ?? "";

    private string PageName() => _page == "executive" ? Brand.ModuleName("executive", _catalog["executive"].Name) : this["nav." + _page];

    private void Refresh() => PropertyChanged?.Invoke(this, new(null));

    private IReadOnlyList<Notice> Describe(IReadOnlyList<BrandFinding> findings)
    {
        var lines = findings.Select(f => f.Severity == Severity.Error
            ? new Notice("Danger", Words(f)) : new Notice("Warning", Words(f))).ToList();
        return findings.Any(f => f.Severity == Severity.Error) ? lines : [new("Success", this["br.ok"]), .. lines];
    }

    private string Words(BrandFinding f) => string.Format(this["f." + f.Code], [f.Path, .. f.Values]);

    /// <summary>Texts that the program itself writes into the history are translated; a person's reason is shown as written.</summary>
    public string Reason(BrandVersion version) => version.By != "system" ? version.Reason : this[version.Number == 1 ? "br.initial" : "br.updated"];

    private void LoadEditor()
    {
        _basedOn = _history.Current.Number;
        EditReason = "";
        var p = _history.Profile;
        (EditProduct, EditEdition, EditCompany) = (p.Identity.ProductName, p.Identity.EditionName ?? "", p.Identity.CompanyName ?? "");
        (EditAction, EditOnAction, EditNavigation, EditAccent) = (p.Themes.Light.Action, p.Themes.Light.OnAction, p.Themes.Light.Navigation, p.Themes.Light.NavigationAccent);
        Findings = Describe(_validator.Check(_history.Current.Changes).Findings);
        if (_history.DamagedLines > 0)
            Findings = [new("Danger", string.Format(this["br.damaged"], _history.DamagedLines)), .. Findings];
    }

    /// <summary>Only the fields that the person changed; the rest keeps following the product defaults.</summary>
    private JsonObject Draft()
    {
        var p = _history.Profile;
        var (identity, light) = (new JsonObject(), new JsonObject());
        void Edit(JsonObject target, string name, string edited, string? stored)
        {
            if (edited.Trim() != (stored ?? ""))
                target[name] = string.IsNullOrWhiteSpace(edited) ? null : edited.Trim();
        }
        Edit(identity, "productName", EditProduct, p.Identity.ProductName);
        Edit(identity, "editionName", EditEdition, p.Identity.EditionName);
        Edit(identity, "companyName", EditCompany, p.Identity.CompanyName);
        Edit(light, "action", EditAction, p.Themes.Light.Action);
        Edit(light, "onAction", EditOnAction, p.Themes.Light.OnAction);
        Edit(light, "navigation", EditNavigation, p.Themes.Light.Navigation);
        Edit(light, "navigationAccent", EditAccent, p.Themes.Light.NavigationAccent);

        // Assigned by hand: a merge patch would drop the null that means "the company has no such value".
        var draft = (JsonObject)_history.UsableChanges.DeepClone();
        Assign(Child(draft, "identity"), identity);
        Assign(Child(Child(draft, "themes"), "light"), light);
        return draft;
    }

    private static JsonObject Child(JsonObject parent, string name)
    {
        if (parent[name] is not JsonObject child)
            parent[name] = child = [];
        return child;
    }

    private static void Assign(JsonObject target, JsonObject values)
    {
        foreach (var (name, value) in values)
            target[name] = value?.DeepClone();
    }

    private void Show(BrandProfile profile)
    {
        Brand = profile;
        ThemeResources.Apply(Application.Current.Resources, profile, _dark, SystemParameters.HighContrast, Path.Combine(Home, "assets", "fonts"));
        var inactive = Modules.Where(m => !m.Active).Select(m => m.Id).ToHashSet();
        Modules = [.. _catalog.Modules.Select(m => new ModuleRow(m, profile.ModuleName(m.Id, m.Name), Refresh) { Active = !inactive.Contains(m.Id) })];
        Refresh();
    }
}
