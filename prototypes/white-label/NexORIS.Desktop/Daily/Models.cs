using System.ComponentModel;
using System.Windows;
using NexORIS.Demo;

namespace NexORIS.Desktop.Daily;

/// <summary>Like Shell, a model reports every property at once: the screens are small, and nothing can be forgotten.</summary>
public abstract class Model : INotifyPropertyChanged
{
    public event PropertyChangedEventHandler? PropertyChanged;
    internal void Changed() => PropertyChanged?.Invoke(this, new(null));
    protected static Visibility ShowWhen(bool condition) => condition ? Visibility.Visible : Visibility.Collapsed;
}

/// <summary>One of a few options. The text is also what a screen reader says.</summary>
public sealed record Choice<T>(T Value, string Text)
{
    public override string ToString() => Text;
}

/// <summary>The screens for daily work. They share one invented company, so a sale is at once visible in the stock and on the item card.</summary>
public sealed class DailyWork : Model
{
    /// <summary>Every person has their own basket and their own unfinished order, as on their own computer.</summary>
    private readonly Dictionary<string, (SaleModel Sale, OrdersModel Orders)> _desks = [];
    private readonly Func<string, string> _text;
    private readonly Action<string, string> _notify;
    private readonly Action<string> _open;

    /// <param name="notify">Kind and text of a notification.</param>
    /// <param name="open">Opens a page by its name.</param>
    public DailyWork(Store store, Func<string, string> text, Action<string, string> notify, Action<string> open)
    {
        (Store, _text, _notify, _open) = (store, text, notify, open);
        Stock = new(this);
        Card = new(this);
        Travel = new(this);
        Requests = new(this);
        Users = new(this);
        Recipients = new(this);
    }

    public Store Store { get; }
    public SaleModel Sale => Desk.Sale;
    public OrdersModel Orders => Desk.Orders;
    public StockModel Stock { get; }
    public CardModel Card { get; }
    public TravelModel Travel { get; }
    /// <summary>Shows the paper of a travel order. The shell sets it, because it owns the documents.</summary>
    public Action<TravelPaper> Print { get; set; } = _ => { };
    public RequestsModel Requests { get; }
    public UsersModel Users { get; }
    public RecipientsModel Recipients { get; }
    /// <summary>Asks a yes or no question. The window sets it; tests answer by themselves.</summary>
    public Func<DialogText, bool> Ask { get; set; } = _ => false;

    internal string this[string key] => _text(key);
    internal string Format(string key, params object[] values) => string.Format(_text(key), values);
    internal void Notify(string kind, string text) => _notify(kind, text);
    internal void Open(string page) => _open(page);
    internal IReadOnlyList<Choice<PaymentMethod>> PaymentMethods => [.. Enum.GetValues<PaymentMethod>().Select(m => new Choice<PaymentMethod>(m, _text("pm." + m)))];
    internal Notice Refusal(RefusedException e) => new("Danger", string.Format(_text("e." + e.Code), e.About));

    private (SaleModel Sale, OrdersModel Orders) Desk
    {
        get
        {
            if (!_desks.TryGetValue(Store.UserId, out var desk))
                _desks[Store.UserId] = desk = (new(this), new(this));
            return desk;
        }
    }

    /// <summary>Another person sits down. Only the demo lets anybody do this without a password.</summary>
    internal void SignIn(string user)
    {
        // A list that one person was changing must not be saved under the name of another.
        if (user != Store.UserId && Recipients.Unsaved)
        {
            Recipients.Undo();
            Notify("Warning", _text("rcp.dropped"));
        }
        Store.UserId = user;
        Refresh();
        Changed();
    }

    /// <summary>Says that the discount for quantity is in the prices; empty when there is none.</summary>
    internal string Quantitative(IReadOnlyList<Line> lines) => Quantitative(Store.QuantityPercent(lines));
    internal string Quantitative(decimal percent) => percent > 0 ? Format("disc.quantity", Numbers.Quantity(percent)) : "";

    internal void OpenCard(Item item)
    {
        Card.Show(item);
        _open("card");
    }

    /// <summary>After a sale, an order, a payment, a delivery, an answer or a switched permission.</summary>
    internal void Refresh()
    {
        foreach (var (sale, orders) in _desks.Values)
        {
            sale.Refresh();
            orders.Draft?.Refresh();
            orders.Changed();
        }
        Stock.Changed();
        Card.Changed();
        Requests.Changed();
        Users.Refresh();
        Recipients.Refresh();
    }
}

public sealed record FoundItem(Item Item, string Price, string Available)
{
    public string Code => Item.Code;
    public string Name => Item.Name;
    public override string ToString() => $"{Code} {Name}, {Price}, {Available}";
}

/// <summary>Search field with a short list under it. Enter takes the marked item.</summary>
public sealed class ItemSearch(DailyWork daily, Action<Item> picked) : Model
{
    private const int Longest = 6;
    private int _marked;

    public string Hint => daily["find.hint"];
    public string Nothing => daily["find.none"];
    public string Query
    {
        get;
        set
        {
            (field, _marked) = (value, 0);
            Results = [.. daily.Store.Find(value).Take(Longest).Select(i => new FoundItem(i, Numbers.Money(i.Price), Available(i)))];
            Changed();
        }
    } = "";
    public IReadOnlyList<FoundItem> Results { get; private set; } = [];
    public int Marked
    {
        get => _marked;
        set => _marked = Math.Clamp(value, 0, Math.Max(0, Results.Count - 1));
    }
    public Visibility ListVisibility => ShowWhen(!string.IsNullOrWhiteSpace(Query));
    public Visibility NothingVisibility => ShowWhen(Results.Count == 0);

    public void Mark(int step)
    {
        Marked += step;
        Changed();
    }

    public void Pick()
    {
        if (Results.Count > 0)
            Pick(Results[Marked].Item);
    }

    public void Pick(Item item)
    {
        Query = "";
        picked(item);
    }

    private string Available(Item item) => item.Service ? daily["find.service"]
        : daily.Format("find.free", daily.Store.Shop.Code, Numbers.Quantity(daily.Store.Stock(item, daily.Store.Shop).Available), Numbers.Quantity(daily.Store.Stock(item).Available));
}
