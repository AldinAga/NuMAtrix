using NexORIS.Demo;

namespace NexORIS.Prototype.Tests;

/// <summary>The screens show what this store says, so quantities and amounts are checked here, without a window.</summary>
public class StoreTests
{
    private readonly Store _store = DemoCompany.Create(Repo.Permissions);

    private Item Item(string code) => _store.Items.Single(i => i.Code == code);
    private Location Place(string code) => _store.Locations.Single(l => l.Code == code);
    private static Dictionary<PaymentMethod, decimal> Cash(decimal amount) => new() { [PaymentMethod.Cash] = amount };
    private static string Refusal(Action action) => Assert.Throws<RefusedException>(action).Code;

    [Fact]
    public void Demo_company_has_no_negative_or_overbooked_stock()
    {
        foreach (var item in _store.Items)
            foreach (var place in _store.Locations)
            {
                Assert.All(_store.Ledger(item, place), r => Assert.True(r.Balance >= 0, $"{item.Name} {place.Code}"));
                Assert.True(_store.Stock(item, place).Available >= 0, $"{item.Name} {place.Code}");
            }
        Assert.All(_store.Orders, o => Assert.True(o.Remaining >= 0));
        Assert.Equal(Enum.GetValues<OrderState>(), _store.Orders.Select(o => o.State).Distinct().Order());
        Assert.Contains(_store.Orders, o => o.Late(_store.Today));
    }

    [Fact]
    public void Item_card_ends_with_the_quantity_on_hand()
    {
        foreach (var item in _store.Items.Where(i => !i.Service))
        {
            Assert.Equal(_store.Stock(item).OnHand, _store.Ledger(item, null)[^1].Balance);
            foreach (var place in _store.Locations)
                Assert.Equal(_store.Stock(item, place).OnHand, _store.Ledger(item, place).LastOrDefault()?.Balance ?? 0);
        }
    }

    [Fact]
    public void Sale_takes_goods_from_the_shop_and_returns_change()
    {
        var (item, before) = (Item("300303"), _store.Stock(Item("300303"), _store.Shop));
        var receipt = _store.Sell([new(item, 1), new(Item("900001"), 1)], Cash(24_000));
        Assert.Equal((23_300m, 700m), (receipt.Total, receipt.Change));
        Assert.Equal(before.OnHand - 1, _store.Stock(item, _store.Shop).OnHand);
        Assert.Equal((receipt.Number, -1m), (_store.Ledger(item, _store.Shop)[^1].Movement.Document, _store.Ledger(item, _store.Shop)[^1].Movement.Quantity));
        Assert.Empty(_store.Ledger(Item("900001"), null));
    }

    [Fact]
    public void Sale_that_cannot_be_right_is_refused_and_changes_nothing()
    {
        var line = new Line(Item("300303"), 1);
        var before = _store.Stock(line.Item);
        Assert.Equal("empty", Refusal(() => _store.Sell([], Cash(0))));
        Assert.Equal("unpaid", Refusal(() => _store.Sell([line], Cash(19_799.99m))));
        Assert.Equal("change", Refusal(() => _store.Sell([line], new Dictionary<PaymentMethod, decimal> { [PaymentMethod.Card] = 20_000 })));
        Assert.Equal("line", Refusal(() => _store.Sell([line with { Quantity = 0 }], Cash(1))));
        Assert.Equal("line", Refusal(() => _store.Sell([line with { Discount = 101 }], Cash(1))));
        Assert.Equal(before, _store.Stock(line.Item));
    }

    [Fact]
    public void Shortage_counts_reserved_goods_and_repeated_lines()
    {
        var item = Item("300303");
        var free = _store.Stock(item, _store.Shop).Available;
        Assert.True(_store.Stock(item, _store.Shop).Reserved > 0);
        Assert.Empty(_store.Shortages([new(item, free)]));
        Assert.Equal([item], _store.Shortages([new(item, free), new(item, 1)]));
        Assert.Empty(_store.Shortages([new(Item("900001"), 50)]));
    }

    [Fact]
    public void Order_from_stock_reserves_then_leaves_the_stock()
    {
        var (item, warehouse) = (Item("300302"), Place("MAG"));
        var before = _store.Stock(item, warehouse);
        var order = _store.PlaceOrder("Kupac", "", "", 3, [new(new(item, 4), "", warehouse)], new(_store.Today, PaymentMethod.Cash, 11_000));
        Assert.Equal((OrderState.Ready, 24_800m), (order.State, order.Remaining));
        Assert.Equal((before.OnHand, before.Available - 4), (_store.Stock(item, warehouse).OnHand, _store.Stock(item, warehouse).Available));
        Assert.Equal("state", Refusal(() => _store.Deliver(order)));
        _store.Dispatch(order);
        Assert.Equal(new Stock(before.OnHand - 4, before.Reserved), _store.Stock(item, warehouse));
        Assert.Equal("state", Refusal(() => _store.Dispatch(order)));
    }

    [Fact]
    public void Order_that_is_made_enters_the_warehouse_only_when_it_is_ready()
    {
        var item = Item("100102");
        var before = _store.Stock(item);
        var order = _store.PlaceOrder("Kupac", "", "", 21, [new(new(item, 1), "Štof siva 05", null), new(new(Item("900001"), 1), "", null)], new(_store.Today, PaymentMethod.Cash, 21_000));
        Assert.Equal((OrderState.InProgress, before), (order.State, _store.Stock(item)));
        Assert.Equal("state", Refusal(() => _store.Dispatch(order)));
        _store.Complete(order);
        Assert.Equal(new Stock(before.OnHand + 1, before.Reserved + 1), _store.Stock(item));
        Assert.Equal(MovementKind.Production, _store.Ledger(item, Place("MAG"))[^1].Movement.Kind);
        _store.Dispatch(order);
        Assert.Equal(before, _store.Stock(item));
    }

    [Fact]
    public void Order_that_cannot_be_right_is_refused()
    {
        var item = Item("300302");
        OrderLine[] lines = [new(new(item, 1), "", null)];
        var free = _store.Stock(item, _store.Shop).Available;
        var count = _store.Orders.Count;
        Assert.Equal("customer", Refusal(() => _store.PlaceOrder(" ", "", "", 1, lines)));
        Assert.Equal("days", Refusal(() => _store.PlaceOrder("Kupac", "", "", -1, lines)));
        Assert.Equal("payment", Refusal(() => _store.PlaceOrder("Kupac", "", "", 1, lines, new(_store.Today, PaymentMethod.Cash, 8_950.01m))));
        Assert.Equal("reserve", Refusal(() => _store.PlaceOrder("Kupac", "", "", 1, [new(new(item, free), "", _store.Shop), new(new(item, 1), "", _store.Shop)])));
        Assert.Equal(count, _store.Orders.Count);
        var order = _store.PlaceOrder("Kupac", "", "", 1, lines);
        Assert.Equal("payment", Refusal(() => _store.Pay(order, PaymentMethod.Card, 9_000)));
        Assert.Equal("payment", Refusal(() => _store.Pay(order, PaymentMethod.Card, 0)));
    }

    [Theory]
    [InlineData("civiluk", "400403")]
    [InlineData("KREVET 160", "200201")]
    [InlineData("4004 cip", "400402")]
    [InlineData("nocni", "200203")]
    public void Search_forgives_case_and_diacritics(string query, string code) => Assert.Equal(code, _store.Find(query).Single().Code);

    [Fact]
    public void Empty_search_finds_nothing() => Assert.Empty(_store.Find("  "));

    [Theory]
    [InlineData("1250", 1250)]
    [InlineData("1.250,50", 1250.5)]
    [InlineData(" 12,5 ", 12.5)]
    public void Number_is_read_as_written_in_Serbia(string text, double value) => Assert.Equal((decimal)value, Numbers.Parse(text, 2));

    [Theory]
    [InlineData("1.5")] // .NET would read 15.
    [InlineData("1,250.50")]
    [InlineData("1,255")]
    [InlineData("-1")]
    [InlineData("")]
    [InlineData("abc")]
    [InlineData("99999999999999999999999999999999")]
    public void Unclear_number_is_refused(string text) => Assert.Null(Numbers.Parse(text, 2));

    [Fact]
    public void Tax_is_taken_out_of_the_price() => Assert.Equal(3_300m, _store.VatIn(19_800));

    [Fact]
    public void Sold_reservation_endangers_the_order()
    {
        var (item, shop) = (Item("400401"), _store.Shop);
        var order = _store.PlaceOrder("K", "", "", 7, [new(new(item, 1), "", shop)], new(_store.Today, PaymentMethod.Cash, 10_000));
        Assert.False(_store.Endangered(order));
        Assert.Empty(_store.Missing(order));
        var all = _store.Stock(item, shop).OnHand;
        _store.Sell([new(item, all)], Cash(item.Price * all));
        Assert.True(_store.Endangered(order));
        Assert.Equal([item], _store.Missing(order));
        _store.Dispatch(order);
        Assert.Equal(-1, _store.Stock(item, shop).OnHand);
        Assert.False(_store.Endangered(order));
    }
}
