using System.Windows;
using NexORIS.Core;
using NexORIS.Demo;

namespace NexORIS.Desktop.Daily;

/// <summary>Stands under the total of a basket or an order whose discount somebody else has to approve.</summary>
public sealed class DiscountGate(DailyWork daily, Func<IReadOnlyList<Line>> lines) : Model
{
    private bool Needed => daily.Store.NeedsApproval(lines());
    private DiscountRequest? Request => Needed ? daily.Store.Request(lines()) : null;

    public Visibility NoticeVisibility => ShowWhen(Needed);
    public Visibility AskVisibility => ShowWhen(Needed && Request is null or { State: RequestState.Refused });
    public string AskName => daily["gate.ask"];
    private string Names => string.Join(", ", daily.Store.Approvers.Select(u => u.Name));
    private string Need => Names.Length == 0 ? daily["e.nobody"] : daily.Format("gate.need", Names);
    public Notice? Notice => !Needed ? null : Request is not { } request ? new("Warning", daily.Store.OwnDiscount > 0 ? $"{daily.Format("gate.over", Numbers.Quantity(daily.Store.OwnDiscount))} {Need}" : Need)
        : new(request.State switch { RequestState.Approved => "Success", RequestState.Refused => "Danger", _ => "Neutral" },
            daily.Format("gate." + request.State, request.Number, request.DecidedBy is { } by ? daily.Store.Access[by].Name : ""));

    public void Ask()
    {
        try
        {
            var request = daily.Store.AskForDiscount(lines());
            daily.Notify("Success", daily.Format("gate.sent", request.Number, Names));
        }
        catch (RefusedException e)
        {
            daily.Notify("Danger", daily.Refusal(e).Text);
        }
        daily.Refresh();
    }
}

public sealed record RequestRow(DiscountRequest Request, string Title, IReadOnlyList<string> Lines, string Before, string After, string Less, string Kind, string Status, string YesName, string NoName)
{
    public override string ToString() => Title;
}

/// <summary>What sellers ask of the director and the deputies.</summary>
public sealed class RequestsModel(DailyWork daily) : Model
{
    public IReadOnlyList<RequestRow> Waiting => [.. daily.Store.Requests.Where(r => r.State == RequestState.Waiting).Reverse().Select(Row)];
    public IReadOnlyList<RequestRow> Answered => [.. daily.Store.Requests.Where(r => r.State != RequestState.Waiting).Select(Row)];
    public Visibility NothingVisibility => ShowWhen(Waiting.Count == 0);
    public Visibility AnsweredVisibility => ShowWhen(Answered.Count > 0);

    public void Answer(RequestRow row, bool approve)
    {
        try
        {
            daily.Store.Answer(row.Request, approve);
            daily.Notify("Success", daily.Format(approve ? "req.approved" : "req.refused", row.Request.Number));
        }
        catch (RefusedException e)
        {
            daily.Notify("Danger", daily.Refusal(e).Text);
        }
        daily.Refresh();
    }

    private RequestRow Row(DiscountRequest r)
    {
        var (before, after) = (r.Basket.Sum(l => (l with { Discount = 0 }).Total), r.Basket.Sum(l => l.Total));
        var title = $"{daily.Store.Access[r.By].Name} · {r.Number} · {Numbers.Date(r.Date)}";
        IEnumerable<string> lines = r.Basket.Select(l => daily.Format(l.Discount > 0 ? "req.line" : "req.line.full", Numbers.Quantity(l.Quantity), l.Item.Name, Numbers.Quantity(l.Discount)));
        if (daily.Quantitative(r.QuantityPercent) is { Length: > 0 } quantity)
            lines = lines.Append(quantity);
        var kind = r.State switch { RequestState.Refused => "Danger", RequestState.Used => "Neutral", _ => "Success" };
        return new(r, title, [.. lines],
            Numbers.Money(before), Numbers.Money(after), Numbers.Money(before - after), kind, r.State == RequestState.Waiting ? "" : daily["rs." + r.State], $"{daily["req.yes"]}, {r.Number}", $"{daily["req.no"]}, {r.Number}");
    }
}

public sealed record UserRow(UserAccount User, string Name, string Title, Visibility BlockedVisibility)
{
    public override string ToString() => $"{Name}, {Title}";
}

/// <summary>A switch asks the rules first; when they refuse, it goes back to where it was.</summary>
/// <param name="spoken">For a screen reader, which does not see what the switch stands next to.</param>
public sealed class SwitchRow(string name, string text, string spoken, Func<bool> on, Action<bool> turn) : Model
{
    public string Name => name;
    public string Text => text;
    public string Spoken => spoken;
    public bool On
    {
        get => on();
        set => turn(value);
    }
}

public sealed class PackageCard(string name, Func<string> count, SwitchRow all, IReadOnlyList<SwitchRow> permissions) : Model
{
    public string Name => name;
    public string Count => count();
    public SwitchRow All => all;
    /// <summary>For a package of one, it would be the same switch twice.</summary>
    public Visibility AllVisibility => ShowWhen(permissions.Count > 1);
    public IReadOnlyList<SwitchRow> Permissions => permissions;

    internal void Refresh()
    {
        Changed();
        foreach (var row in permissions.Append(all))
            row.Changed();
    }
}

/// <summary>The SuperAdministrator decides here who may do what.</summary>
public sealed class UsersModel : Model
{
    private const int Latest = 6;
    private readonly DailyWork _daily;
    private string _selected;

    public UsersModel(DailyWork daily)
    {
        (_daily, _selected) = (daily, daily.Store.Access.Users[0].Id);
        (Active, Packages) = Switches();
    }

    private AccessBook Access => _daily.Store.Access;
    private UserAccount Chosen => Access[_selected];

    public IReadOnlyList<UserRow> Users => [.. Access.Users.Select(Row)];
    public UserRow? SelectedUser
    {
        get => Row(Chosen);
        set
        {
            // The list reports null whenever it is filled again; that is not a choice of the person.
            if (value is null || value.User.Id == _selected)
                return;
            _selected = value.User.Id;
            (Active, Packages) = Switches();
            Changed();
        }
    }
    public string Name => Chosen.Name;
    public string Facts => $"{Chosen.Title} · {Chosen.Email}";
    /// <summary>The same objects stay while a person is shown, so that the keyboard stays on the switch that was pressed.</summary>
    public SwitchRow Active { get; private set; }
    public IReadOnlyList<PackageCard> Packages { get; private set; }

    public IReadOnlyList<string> History => [.. Access.Changes.Reverse().Take(Latest).Select(c =>
        $"{c.At.ToLocalTime():HH:mm} · {Access[c.By].Name} · {Access[c.User].Name}: {_daily[c.Subject == AccessBook.ActiveSubject ? "usr.activeword" : "perm." + c.Subject]}, {_daily[c.On ? "usr.on" : "usr.off"]}")];
    public Visibility NoHistoryVisibility => ShowWhen(Access.Changes.Count == 0);

    internal void Refresh()
    {
        Active.Changed();
        foreach (var package in Packages)
            package.Refresh();
        Changed();
    }

    private (SwitchRow, IReadOnlyList<PackageCard>) Switches()
    {
        var user = _selected;
        PackageCard Card(PermissionPackage package)
        {
            int On() => package.Permissions.Count(Access[user].Permissions.Contains);
            var name = _daily["pkg." + package.Id];
            return new(name, () => _daily.Format("usr.count", On(), package.Permissions.Count),
                new(_daily["usr.package"], "", $"{_daily["usr.package"]}, {name}, {Name}", () => On() == package.Permissions.Count, on => Turn(() => Access.SwitchPackage(_daily.Store.UserId, user, package.Id, on))),
                [.. package.Permissions.Select(p => new SwitchRow(_daily["perm." + p], _daily.Format($"perm.{p}.t", Numbers.Quantity(_daily.Store.DiscountLimit)), $"{_daily["perm." + p]}, {Name}", () => Access[user].Permissions.Contains(p),
                    on => Turn(() => Access.Switch(_daily.Store.UserId, user, p, on))))]);
        }
        return (new(_daily["usr.active"], "", $"{_daily["usr.active"]}, {Name}", () => Access[user].Active, on => Turn(() => Access.SetActive(_daily.Store.UserId, user, on))), [.. Access.Catalog.Packages.Select(Card)]);
    }

    private static UserRow Row(UserAccount user) => new(user, user.Name, user.Title, ShowWhen(!user.Active));

    private void Turn(Action change)
    {
        try
        {
            change();
        }
        catch (AccessRefusedException e)
        {
            _daily.Notify("Danger", _daily["e." + e.Code]);
        }
        _daily.Refresh();
    }
}
