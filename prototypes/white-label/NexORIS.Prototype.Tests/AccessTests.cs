using NexORIS.Core;
using NexORIS.Demo;

namespace NexORIS.Prototype.Tests;

/// <summary>Permissions, requests for a discount and the share that is paid before delivery, by the owner's answers of 2026-12-26.</summary>
public class AccessTests
{
    private readonly Store _store = DemoCompany.Create(Repo.Permissions);
    private AccessBook Access => _store.Access;

    private Item Item(string code) => _store.Items.Single(i => i.Code == code);
    private static Dictionary<PaymentMethod, decimal> Card(decimal amount) => new() { [PaymentMethod.Card] = amount };
    private static string Refusal(Action action) => Assert.Throws<RefusedException>(action).Code;
    private static string AccessRefusal(Action action) => Assert.Throws<AccessRefusedException>(action).Code;
    private void As(string user) => _store.UserId = user;

    [Fact]
    public void Start_follows_the_answers_of_the_owner()
    {
        string[] Who(string permission) => [.. Access.Users.Where(u => Access.May(u.Id, permission)).Select(u => u.Id)];
        Assert.Equal(["sef-salona", "menadzer", "direktor", "zamenik"], Who("discount.give"));
        Assert.Equal(["direktor", "zamenik"], Who("discount.approve"));
        Assert.Equal(["direktor", "zamenik"], Who("refund.approve"));
        Assert.Equal(["direktor", "zamenik", "obracun"], Who("payroll.read"));
        Assert.Equal(["superadmin"], Who("user.manage"));
        Assert.DoesNotContain("prodavac-1", Who("price.purchase.read"));
    }

    [Fact]
    public void Switches_work_at_once_alone_and_as_a_package()
    {
        Access.Switch("superadmin", "prodavac-1", "discount.give", true);
        Assert.True(Access.May("prodavac-1", "discount.give"));
        Access.SwitchPackage("superadmin", "prodavac-1", "sales", false);
        Assert.Equal(["discount.give"], Access["prodavac-1"].Permissions);
        Assert.Equal("permission", Refusal(() => _store.Sell([new(Item("300303"), 1)], Card(19_800))));
        Access.SwitchPackage("superadmin", "prodavac-1", "sales", true);
        _store.Sell([new(Item("300303"), 1, 5)], Card(18_810));
        // Each switch is remembered once, with the person who turned it; a repeated one changes nothing.
        Assert.Equal(7, Access.Changes.Count);
        Access.SwitchPackage("superadmin", "prodavac-1", "sales", true);
        Assert.Equal(7, Access.Changes.Count);
        Assert.All(Access.Changes, c => Assert.Equal(("superadmin", "prodavac-1"), (c.By, c.User)));
    }

    [Fact]
    public void Only_the_administrator_switches_and_cannot_lock_themselves_out()
    {
        Assert.Equal("permission", AccessRefusal(() => Access.Switch("direktor", "direktor", "user.manage", true)));
        Assert.Equal("self", AccessRefusal(() => Access.SwitchPackage("superadmin", "superadmin", "administration", false)));
        Assert.Equal("self", AccessRefusal(() => Access.SetActive("superadmin", "superadmin", false)));
        Assert.Empty(Access.Changes);
        Assert.Throws<ArgumentException>(() => Access.May("direktor", "discount.giv"));
        Assert.Throws<ArgumentException>(() => Access.Switch("superadmin", "direktor", "discount.giv", true));
    }

    [Fact]
    public void Blocked_person_may_do_nothing()
    {
        Access.SetActive("superadmin", "prodavac-1", false);
        Assert.Equal("permission", Refusal(() => _store.Sell([new(Item("300303"), 1)], Card(19_800))));
        Access.SetActive("superadmin", "prodavac-1", true);
        _store.Sell([new(Item("300303"), 1)], Card(19_800));
    }

    [Fact]
    public void Discount_of_a_seller_waits_for_the_director()
    {
        Line[] lines = [new(Item("300303"), 1, 10), new(Item("500501"), 1)];
        Assert.Equal("discount", Refusal(() => _store.Sell(lines, Card(19_070))));
        var request = _store.AskForDiscount(lines);
        Assert.Equal("discount", Refusal(() => _store.Sell(lines, Card(19_070))));
        Assert.Equal("state", Refusal(() => _store.AskForDiscount(lines)));
        foreach (var other in new[] { "prodavac-1", "sef-salona", "menadzer" })
        {
            As(other);
            Assert.Equal("permission", Refusal(() => _store.Answer(request, true)));
        }
        As("direktor");
        _store.Answer(request, true);
        Assert.Equal("state", Refusal(() => _store.Answer(request, false)));

        As("prodavac-2");
        Assert.Equal("discount", Refusal(() => _store.Sell(lines, Card(19_070))));
        As("prodavac-1");
        Assert.Equal("discount", Refusal(() => _store.Sell([lines[0] with { Discount = 11 }], Card(20_000))));
        Assert.Equal("discount", Refusal(() => _store.Sell([lines[0] with { Quantity = 2 }], Card(40_000))));
        Assert.Equal("unpaid", Refusal(() => _store.Sell(lines, Card(1)))); // A refused sale does not use the approval up.
        _store.Sell(lines, Card(19_070));
        Assert.Equal(RequestState.Used, request.State);
        Assert.Equal("discount", Refusal(() => _store.Sell(lines, Card(19_070))));
    }

    [Fact]
    public void Refused_discount_can_be_asked_for_again_and_holds_for_orders_too()
    {
        Line line = new(Item("300302"), 4, 5);
        OrderLine[] lines = [new(line, "", null)];
        Assert.Equal("discount", Refusal(() => _store.PlaceOrder("Kupac", "", "", 7, lines)));
        var first = _store.AskForDiscount([line]);
        As("zamenik");
        _store.Answer(first, false);
        As("prodavac-1");
        Assert.Equal("discount", Refusal(() => _store.PlaceOrder("Kupac", "", "", 7, lines)));
        var second = _store.AskForDiscount([line]);
        As("zamenik");
        _store.Answer(second, true);
        As("prodavac-1");
        Assert.Equal(34_010, _store.PlaceOrder("Kupac", "", "", 7, lines).Total);
        Assert.Equal((RequestState.Refused, RequestState.Used), (first.State, second.State));
    }

    [Fact]
    public void Nobody_answers_their_own_request()
    {
        var request = _store.AskForDiscount([new(Item("300303"), 1, 10)]);
        Access.Switch("superadmin", "prodavac-1", "discount.approve", true);
        Assert.Equal("own", Refusal(() => _store.Answer(request, true)));
    }

    [Theory]
    [InlineData(2_684.99, "0,01")] // 30 % of 8.950 is 2.685.
    [InlineData(1_000, "1.685,00")]
    [InlineData(2_685, null)]
    public void Goods_leave_when_thirty_percent_is_paid(double paid, string? missing)
    {
        var item = Item("300302");
        var order = _store.PlaceOrder("Kupac", "", "", 1, [new(new(item, 1), "", _store.Shop)], new(_store.Today, PaymentMethod.Cash, (decimal)paid));
        var before = _store.Stock(item, _store.Shop).OnHand;
        if (missing is null)
        {
            _store.Dispatch(order);
            Assert.Equal(before - 1, _store.Stock(item, _store.Shop).OnHand);
            return;
        }
        var refused = Assert.Throws<RefusedException>(() => _store.Dispatch(order));
        Assert.Equal(("advance", missing), (refused.Code, refused.About));
        Assert.Equal((before, OrderState.Ready), (_store.Stock(item, _store.Shop).OnHand, order.State));
        _store.Pay(order, PaymentMethod.Card, _store.MissingForDelivery(order));
        _store.Dispatch(order);
    }

    [Theory]
    [InlineData(Settlement.AtDelivery)]
    [InlineData(Settlement.Cheques)]
    [InlineData(Settlement.Credit)]
    [InlineData(Settlement.Other)]
    public void Rest_is_paid_at_delivery_unless_the_contract_says_otherwise(Settlement settlement)
    {
        var order = _store.PlaceOrder("Kupac", "", "", 1, [new(new(Item("300302"), 1), "", _store.Shop)], new(_store.Today, PaymentMethod.Cash, 3_000), settlement: settlement, agreement: "Za 30 dana");
        _store.Dispatch(order);
        if (settlement == Settlement.AtDelivery)
        {
            var refused = Assert.Throws<RefusedException>(() => _store.Deliver(order));
            Assert.Equal(("rest", "5.950,00"), (refused.Code, refused.About));
            _store.Pay(order, PaymentMethod.Cash, 5_950);
        }
        _store.Deliver(order);
        Assert.Equal(OrderState.Delivered, order.State);
    }

    [Theory]
    [InlineData("sef-salona", 5, true)]
    [InlineData("menadzer", 5, true)]
    [InlineData("sef-salona", 5.01, false)]
    [InlineData("prodavac-1", 0.01, false)]
    [InlineData("zamenik", 40, true)]
    public void Discount_without_asking_ends_at_the_limit(string user, double percent, bool allowed)
    {
        As(user);
        Line line = new(Item("300303"), 1, (decimal)percent);
        Assert.Equal(!allowed, _store.NeedsApproval([line]));
        if (allowed)
            _store.Sell([line], Card(line.Total));
        else
            Assert.Equal("discount", Refusal(() => _store.Sell([line], Card(line.Total))));
    }

    [Theory]
    [InlineData(6, 0)] // 6 × 50.000 is not more than 300.000.
    [InlineData(7, 3)]
    [InlineData(12, 3)]
    [InlineData(13, 5)]
    [InlineData(18, 5)]
    [InlineData(19, 7)]
    public void Quantity_discount_starts_above_each_step(int quantity, int percent)
    {
        var item = Item("300303") with { Price = 50_000 };
        Assert.Equal(percent, _store.QuantityPercent([new(item, quantity, 50), new(Item("900001"), 200)])); // Services and typed discounts do not count.
    }

    [Fact]
    public void Quantity_discount_needs_nobody_and_does_not_add_to_the_typed_one()
    {
        Line[] lines = [new(Item("100101"), 3), new(Item("500501"), 4, 2), new(Item("900001"), 1)]; // 361.700 of goods: 3 %.
        Assert.False(_store.NeedsApproval(lines));
        Assert.Equal([3m, 3m, 0m], _store.Priced(lines).Select(l => l.Discount));
        const decimal total = 354_349;
        _store.Sell(lines, Card(total));
        lines[1] = lines[1] with { Discount = 4 };
        Assert.True(_store.NeedsApproval(lines));
        Assert.Equal([3m, 4m, 0m], _store.Priced(lines).Select(l => l.Discount));
        var order = _store.PlaceOrder("Kupac", "", "", 7, [new(new(Item("100101"), 3), "", null)]);
        Assert.Equal(345_999, order.Total);
    }

    [Fact]
    public void Request_shows_what_would_really_be_charged()
    {
        Line[] lines = [new(Item("100101"), 3, 2), new(Item("500501"), 4, 10), new(Item("900001"), 1)]; // The goods reach the step of 3 %.
        var request = _store.AskForDiscount(lines);
        Assert.Equal([3m, 10m, 0m], request.Basket.Select(l => l.Discount));
        As("direktor");
        _store.Answer(request, true);
        As("prodavac-1");
        var total = request.Basket.Sum(l => l.Total);
        Assert.Equal(0, _store.Sell(lines, Card(total)).Change);
    }

    [Fact]
    public void Request_is_asked_only_by_somebody_who_sells_and_answered_by_somebody_who_may()
    {
        Line[] lines = [new(Item("300303"), 1, 10)];
        As("obracun");
        Assert.Equal("permission", Refusal(() => _store.AskForDiscount(lines)));
        As("prodavac-1");
        Assert.Equal(["direktor", "zamenik"], _store.Approvers.Select(u => u.Id));
        Access.SetActive("superadmin", "direktor", false);
        Access.Switch("superadmin", "zamenik", "discount.approve", false);
        Assert.Equal("nobody", Refusal(() => _store.AskForDiscount(lines)));
        Access.SetActive("superadmin", "prodavac-1", false);
        Assert.Equal("permission", Refusal(() => _store.AskForDiscount(lines)));
    }

    [Fact]
    public void Another_agreement_has_to_say_what_was_agreed()
    {
        Order Place(string agreement) => _store.PlaceOrder("Kupac", "", "", 7, [new(new(Item("300303"), 1), "", null)], settlement: Settlement.Other, agreement: agreement);
        Assert.Equal("agreement", Refusal(() => Place(" ")));
        Assert.Equal("Za 30 dana", Place(" Za 30 dana ").Agreement);
    }

    [Fact]
    public void Approval_for_a_large_basket_does_not_hold_for_a_part_of_it()
    {
        Line cheap = new(Item("500501"), 4, 30), large = new(Item("100101"), 2);
        var request = _store.AskForDiscount([cheap, large]);
        As("direktor");
        _store.Answer(request, true);
        As("prodavac-1");
        Assert.Equal("discount", Refusal(() => _store.Sell([cheap], Card(cheap.Total))));
        _store.Sell([large, cheap], Card(request.Basket.Sum(l => l.Total))); // The order of the lines does not matter.
        Assert.Equal(RequestState.Used, request.State);
    }

    [Fact]
    public void Quantity_discount_is_given_only_in_shops_that_have_it()
    {
        Line[] lines = [new(Item("100101"), 3)]; // 356.700, above the first step.
        Assert.Equal((true, 3m), (_store.Shop.QuantityDiscount, _store.QuantityPercent(lines)));
        As("prodavac-2");
        Assert.Equal((false, 0m), (_store.Shop.QuantityDiscount, _store.QuantityPercent(lines)));
        Assert.Equal("unpaid", Refusal(() => _store.Sell(lines, Card(345_999))));

        // The director works in a shop that has it, but the request comes from one that does not.
        var request = _store.AskForDiscount([lines[0] with { Discount = 2 }]);
        As("direktor");
        Assert.Equal((0m, 2m), (request.QuantityPercent, request.Basket[0].Discount));
    }
}
