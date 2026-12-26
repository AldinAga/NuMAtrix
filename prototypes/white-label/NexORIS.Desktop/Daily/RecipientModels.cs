using System.Collections.ObjectModel;
using System.Globalization;
using System.IO;
using System.Windows;
using NexORIS.Core;

namespace NexORIS.Desktop.Daily;

/// <summary>One recipient while it is being edited. It keeps what the person typed, also while it is not a time yet.</summary>
public sealed class RecipientEdit : Model
{
    private static readonly DayOfWeek[] Week = [DayOfWeek.Monday, DayOfWeek.Tuesday, DayOfWeek.Wednesday, DayOfWeek.Thursday, DayOfWeek.Friday, DayOfWeek.Saturday, DayOfWeek.Sunday];

    private readonly DailyWork _daily;
    private readonly Action _changed;
    private readonly string _saved, _next = ReportRecipient.NewId();
    private readonly (string? User, string? Email) _person;
    private readonly HashSet<string> _reports, _shops;
    private readonly HashSet<DayOfWeek> _days;
    private bool _active, _everyShop, _typed;

    public RecipientEdit(DailyWork daily, ReportRecipient row, Action changed)
    {
        (_daily, _changed, _saved, _active, _typed) = (daily, changed, row.Id, row.Active, row.UserId is null);
        _person = (row.UserId, row.Email);
        (_reports, _shops, _days, _everyShop) = ([.. row.Reports], [.. row.Shops], [.. row.Days], row.Shops.Count == 0);
        Users = [.. daily.Store.Access.Users.Select(u => new Choice<string>(u.Id, u.Name))];
        Kinds = [new(false, daily["rcp.user"]), new(true, daily["rcp.typed"])];
        (User, NameText, Email, Time, NextDay) = (Users.FirstOrDefault(u => u.Value == row.UserId), row.UserId is null ? row.Name : "", row.Email ?? "", row.Time.ToString("HH:mm", CultureInfo.InvariantCulture), row.PreviousDay);

        SwitchRow Box(string text, Func<bool> on, Action<bool> turn) => new(text, "", text, on, value => { turn(value); Edited(); });
        SwitchRow Member<T>(string text, HashSet<T> set, T value) => Box(text, () => set.Contains(value), on => _ = on ? set.Add(value) : set.Remove(value));
        Active = Box(daily["rcp.active"], () => _active, on => _active = on);
        Reports = [.. ReportRecipients.Reports.Select(r => Member(daily["rcp.report." + r], _reports, r))];
        EveryShop = Box(daily["rcp.everyshop"], () => _everyShop, on => _everyShop = on);
        Shops = [.. daily.Store.Shops.Select(s => Member(s.Name, _shops, s.Code))];
        Days = [.. Week.Select(d => Member(daily["day." + d], _days, d))];
        PreviousDay = Box(daily["rcp.previous"], () => NextDay, on => NextDay = on);
    }

    /// <summary>A saved line belongs to one person. Another person starts a new line, so that nobody gets older reports that were meant for somebody else.</summary>
    public string Id => (_typed ? (null, Email.Trim()) : (User?.Value, (string?)null)) == _person ? _saved : _next;
    public SwitchRow Active { get; }
    public IReadOnlyList<Choice<bool>> Kinds { get; }
    public Choice<bool>? Kind
    {
        get => Kinds[_typed ? 1 : 0];
        set
        {
            // The list reports null whenever it is filled again; that is not a choice of the person.
            if (value is null || value.Value == _typed)
                return;
            _typed = value.Value;
            Edited();
        }
    }
    public Visibility UserVisibility => ShowWhen(!_typed);
    public Visibility TypedVisibility => ShowWhen(_typed);
    public IReadOnlyList<Choice<string>> Users { get; }
    public Choice<string>? User
    {
        get;
        set
        {
            if (value is null || value == field)
                return;
            field = value;
            Edited();
        }
    }
    public string NameText { get; set => Set(ref field, value); } = "";
    public string Email { get; set => Set(ref field, value); } = "";
    public IReadOnlyList<SwitchRow> Reports { get; }
    public SwitchRow EveryShop { get; }
    public IReadOnlyList<SwitchRow> Shops { get; }
    public Visibility ShopsVisibility => ShowWhen(!_everyShop);
    public IReadOnlyList<SwitchRow> Days { get; }
    public string Time { get; set => Set(ref field, value); } = "";
    public SwitchRow PreviousDay { get; }
    private bool NextDay { get; set; }

    private TimeOnly? At => TimeOnly.TryParseExact(Time.Trim(), ["H:mm", "H.mm"], CultureInfo.InvariantCulture, DateTimeStyles.None, out var at) ? at : null;

    internal ReportRecipient Row => new(Id, _typed ? NameText.Trim() : User?.Text ?? "", _active, _typed ? null : User?.Value, _typed ? Email.Trim() : null,
        [.. ReportRecipients.Reports.Where(_reports.Contains)], _everyShop ? [] : [.. _daily.Store.Shops.Select(s => s.Code).Where(_shops.Contains)], [.. Week.Where(_days.Contains)], At ?? default, NextDay);

    /// <summary>What the list cannot see: a time that is not one, and no shop, which in the list would mean every shop.</summary>
    internal IEnumerable<RecipientProblem> OwnProblems
    {
        get
        {
            if (At is null)
                yield return new(Id, "time", "invalid");
            if (!_everyShop && _shops.Count == 0)
                yield return new(Id, "shops", "required");
        }
    }

    // In the list
    public string Title => _typed ? NameText.Trim().Length > 0 ? NameText.Trim() : _daily["rcp.new"] : User?.Text ?? _daily["rcp.new"];
    public string Summary => string.Join(" · ", new[] { string.Join(", ", ReportRecipients.Reports.Where(_reports.Contains).Select(r => _daily["rcp.short." + r])), Time.Trim() }.Where(t => t.Length > 0));
    public string StateKind => Problems.Any(p => !p.Warning) ? "Danger" : !_active ? "Neutral" : "Warning";
    public string State => Problems.Any(p => !p.Warning) ? _daily["rcp.wrong"] : !_active ? _daily["rcp.off"] : _daily["rcp.look"];
    public Visibility StateVisibility => ShowWhen(!_active || Problems.Count > 0);
    public override string ToString() => $"{Title}, {Summary}";

    // Next to the fields
    internal IReadOnlyList<RecipientProblem> Problems { get; private set; } = [];
    public Notice? Whom => Say("name", "email", "userId", "id");
    public Notice? What => Say("reports");
    public Notice? Where => Say("shops");
    public Notice? When => Say("days", "time");

    internal void Show(IReadOnlyList<RecipientProblem> problems)
    {
        Problems = problems;
        Changed();
        foreach (var row in Reports.Concat(Shops).Concat(Days).Append(EveryShop).Append(Active).Append(PreviousDay))
            row.Changed();
    }

    private Notice? Say(params string[] fields)
    {
        // A name that is missing only because no user is chosen would say the same thing twice.
        var found = Problems.Where(p => fields.Contains(p.Field) && (p.Field != "name" || _typed)).ToList();
        return found.Count == 0 ? null : new(found.Any(p => !p.Warning) ? "Danger" : "Warning", string.Join(" ", found.Select(p => _daily[$"rcp.{p.Field}.{p.Code}"]).Distinct()));
    }

    private void Set(ref string field, string value)
    {
        field = value;
        Edited();
    }

    // The constructor fills the fields before anybody listens.
    private void Edited()
    {
        if (PreviousDay is not null)
            _changed();
    }
}

/// <summary>Who gets the daily reports. The list is checked and kept by the same code that the sender reads; the prototype itself sends nothing.</summary>
public sealed class RecipientsModel : Model
{
    private static readonly TenantId Company = new("demo");
    private readonly DailyWork _daily;
    /// <summary>Shows and checks the list. Saving always goes under the name and the permissions of the person.</summary>
    private readonly TenantSession _reader = new(Company, "screen", new HashSet<string> { ReportRecipients.Read, ReportRecipients.Manage });
    private readonly ReportRecipients _list;
    private RecipientList _loaded = RecipientList.Empty;

    public RecipientsModel(DailyWork daily)
    {
        _daily = daily;
        // Like everything else in the demo, the list is forgotten when the program is closed.
        var folder = Directory.CreateTempSubdirectory("demo-recipients-").FullName;
        AppDomain.CurrentDomain.ProcessExit += (_, _) => Directory.Delete(folder, true);
        var file = Path.Combine(folder, "recipients.db");
        TenantDatabases.Create(file, Company);
        _list = new(new(new Dictionary<TenantId, string> { [Company] = file }), _ => [.. daily.Store.Shops.Select(s => s.Code)],
            (_, id) => daily.Store.Access.Users.FirstOrDefault(u => u.Id == id) is { } user ? (user.Email, user.Active) : null);
        DayOfWeek[] working = [DayOfWeek.Monday, DayOfWeek.Tuesday, DayOfWeek.Wednesday, DayOfWeek.Thursday, DayOfWeek.Friday, DayOfWeek.Saturday];
        var first = daily.Store.Access.Users.First(u => u.Permissions.Contains(ReportRecipients.Manage));
        _list.Save(new(Company, first.Id, first.Permissions), 0,
        [
            new("demo-1", "Direktor (demo)", true, "direktor", null, [ReportRecipients.Contracts, ReportRecipients.Summary], [], working, new(20, 30), false),
            new("demo-2", "Računovodstvo (demo)", true, null, "racunovodstvo@primer.test", [ReportRecipients.Takings], [], working, new(7, 0), true),
            new("demo-3", "Šef salona (demo)", true, "sef-salona", null, [ReportRecipients.Contracts], ["P1"], working, new(20, 15), false),
        ], DateTimeOffset.UtcNow);
        Load();
    }

    public ObservableCollection<RecipientEdit> Rows { get; } = [];
    public RecipientEdit? Selected
    {
        get;
        set
        {
            field = value ?? (field is not null && Rows.Contains(field) ? field : null);
            Changed();
        }
    }
    public Visibility EditorVisibility => ShowWhen(Selected is not null);
    public Visibility NothingVisibility => ShowWhen(Rows.Count == 0);
    public bool Unsaved { get; private set; }
    public string Saved => _daily.Format(Unsaved ? "rcp.unsaved" : "rcp.saved", _loaded.Version, _daily.Store.Access[_loaded.SavedBy].Name, _loaded.SavedAt.ToLocalTime().ToString("HH:mm", CultureInfo.InvariantCulture));

    public void Add()
    {
        var row = new RecipientEdit(_daily, new(ReportRecipient.NewId(), "", true, null, "", [], [], [DayOfWeek.Monday, DayOfWeek.Tuesday, DayOfWeek.Wednesday, DayOfWeek.Thursday, DayOfWeek.Friday, DayOfWeek.Saturday], new(20, 30), false), Edited);
        Rows.Add(row);
        Selected = row;
        (Unsaved, _fresh) = (true, row);
        Check();
    }

    /// <summary>Until the first attempt to save, a new line is not covered with complaints about what was not typed yet.</summary>
    private RecipientEdit? _fresh;

    public void Remove()
    {
        if (Selected is not { } row)
            return;
        var place = Rows.IndexOf(row);
        Rows.Remove(row);
        Selected = Rows.Count == 0 ? null : Rows[Math.Min(place, Rows.Count - 1)];
        Edited();
    }

    public void Undo() => Load();

    public void Save()
    {
        _fresh = null;
        Check();
        if (Rows.FirstOrDefault(r => r.Problems.Any(p => !p.Warning)) is { } wrong)
        {
            Selected = wrong;
            _daily.Notify("Danger", _daily["rcp.refused"]);
            return;
        }
        try
        {
            var user = _daily.Store.User;
            _list.Save(new(Company, user.Id, user.Active ? user.Permissions : new HashSet<string>()), _loaded.Version, [.. Rows.Select(r => r.Row)], DateTimeOffset.UtcNow);
        }
        catch (Exception e) when (e is RecipientListRefusedException or RecipientListChangedException or UnauthorizedAccessException)
        {
            _daily.Notify("Danger", _daily[e switch { RecipientListChangedException => "rcp.changed", UnauthorizedAccessException => "e.permission", _ => "rcp.refused" }]);
            return;
        }
        Load();
        _daily.Notify("Success", _daily["rcp.done"]);
    }

    /// <summary>A user can be blocked on the other page, which changes what is worth a warning here.</summary>
    internal void Refresh() => Check();

    private void Load()
    {
        _loaded = _list.History(_reader).Current;
        var id = Selected?.Id;
        Rows.Clear();
        foreach (var row in _loaded.Rows)
            Rows.Add(new(_daily, row, Edited));
        (Unsaved, _fresh) = (false, null);
        Selected = Rows.FirstOrDefault(r => r.Id == id) ?? Rows.FirstOrDefault();
        Check();
    }

    private void Edited()
    {
        Unsaved = true;
        Check();
    }

    private void Check()
    {
        var problems = _list.Check(_reader, [.. Rows.Select(r => r.Row)]);
        foreach (var row in Rows)
            row.Show(row == _fresh ? [] : [.. problems.Where(p => p.Row == row.Id), .. row.OwnProblems]);
        Changed();
    }
}
