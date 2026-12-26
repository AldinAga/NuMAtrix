using System.Windows;
using System.Windows.Automation.Peers;
using System.Windows.Automation.Provider;
using System.Windows.Controls;
using System.Windows.Input;
using NexORIS.Demo;
using NexORIS.Desktop.Daily;

namespace NexORIS.Desktop.Tests;

/// <summary>The daily work done with the real window: typed into fields, pressed on buttons and keys.</summary>
public class DailyTests(Ui ui)
{
    private void In(string page, Action<Shell, MainWindow> check) => ui.Run(() =>
    {
        var shell = ui.Shell("numanovic", page: page);
        var window = new MainWindow(shell);
        shell.Daily.Ask = _ => throw new InvalidOperationException("Unexpected question");
        Ui.With(window, () => check(shell, window));
    });

    private static void Click(DependencyObject root, string name)
    {
        var button = Ui.Visible<Button>(root).Single(b => UIElementAutomationPeer.CreatePeerForElement(b).GetName() == name);
        ((IInvokeProvider)new ButtonAutomationPeer(button).GetPattern(PatternInterface.Invoke)).Invoke();
        Ui.Settle();
    }

    private static TextBox Field(DependencyObject root, string name) => Ui.Visible<TextBox>(root).Single(t => UIElementAutomationPeer.CreatePeerForElement(t).GetName() == name);

    private static void Type(DependencyObject root, string name, string text)
    {
        Field(root, name).Text = text;
        Ui.Settle();
    }

    /// <summary>Sends the key the way Windows does, so the handlers of the window and of the field both see it.</summary>
    private static void Press(UIElement target, Key key)
    {
        target.RaiseEvent(new KeyEventArgs(Keyboard.PrimaryDevice, PresentationSource.FromVisual(target)!, 0, key) { RoutedEvent = Keyboard.PreviewKeyDownEvent });
        Ui.Settle();
    }

    private static void Add(Shell shell, MainWindow window, string query)
    {
        Type(window, shell["find.hint"], query);
        Press(Field(window, shell["find.hint"]), Key.Enter);
    }

    private static Item Item(Shell shell, string code) => shell.Daily.Store.Items.Single(i => i.Code == code);

    private static bool Shows(DependencyObject root, string text) => Ui.Visible<TextBlock>(root).Any(t => t.Text == text);

    [Fact]
    public void Sale_changes_the_stock_and_the_card() => In("sale", (shell, window) =>
    {
        var (store, item) = (shell.Daily.Store, Item(shell, "300303"));
        var before = store.Stock(item, store.Shop).OnHand;
        Add(shell, window, "300303");
        Add(shell, window, "jastuk");
        Add(shell, window, "jastuk");
        Type(window, $"{shell["line.discount"]}, Ukrasni jastuk, sivi", "10");
        Assert.True(Shows(window, "22.050,00"));
        Type(window, shell["pm.Cash"], "23.000");
        Press(window, Key.F9);
        Assert.Empty(shell.Daily.Sale.Lines);
        Assert.True(Shows(window, string.Format(shell["sale.change"], "950,00")));
        Assert.Equal(before - 1, store.Stock(item, store.Shop).OnHand);

        shell.Daily.OpenCard(item);
        Ui.Settle();
        Assert.Equal((shell["mv.Sale"], "1"), (shell.Daily.Card.Movements[0].Kind, shell.Daily.Card.Movements[0].Out));
        // In a small window the number stands in one line with the date.
        Assert.Contains(Ui.Visible<TextBlock>(window), t => t.Text.Contains(shell.Daily.Card.Movements[0].Document));
    });

    [Fact]
    public void Arrows_choose_from_the_search_list_and_escape_closes_it() => In("sale", (shell, window) =>
    {
        Type(window, shell["find.hint"], "lana");
        var field = Field(window, shell["find.hint"]);
        Press(field, Key.Down);
        Press(field, Key.Down);
        Press(field, Key.Up);
        var marked = Ui.Visible<ListBoxItem>(window).Single(i => i.IsSelected).DataContext;
        Press(field, Key.Enter);
        Assert.Equal(((FoundItem)marked).Item, shell.Daily.Sale.Lines.Single().Item);
        Assert.Equal("Dvosed Lana", shell.Daily.Sale.Lines.Single().Name);

        Type(window, shell["find.hint"], "lana");
        Press(field, Key.Escape);
        Assert.Equal("", field.Text);
        Assert.Single(shell.Daily.Sale.Lines);
    });

    [Fact]
    public void Full_amount_button_covers_what_the_other_payments_leave() => In("sale", (shell, window) =>
    {
        Add(shell, window, "300303");
        Type(window, shell["pm.Cash"], "5.000");
        Click(window, $"{shell["pay.all"]}, {shell["pm.Card"]}");
        Assert.Equal("14.800,00", Field(window, shell["pm.Card"]).Text);
        Type(window, shell["pm.Cash"], "6.000,555");
        Click(window, shell["sale.pay"]);
        Assert.Equal(shell["e.amount"], shell.Daily.Sale.Problem!.Text);
        Type(window, shell["pm.Cash"], "5.000");
        Assert.Null(shell.Daily.Sale.Problem);
        Click(window, shell["sale.pay"]);
        Assert.Empty(shell.Daily.Sale.Lines);
    });

    [Fact]
    public void Selling_more_than_is_free_asks_first() => In("sale", (shell, window) =>
    {
        var (store, item) = (shell.Daily.Store, Item(shell, "400401"));
        var before = store.Stock(item, store.Shop);
        Add(shell, window, "400401");
        Type(window, $"{shell["line.quantity"]}, {item.Name}", "3");
        Assert.True(Shows(window, string.Format(shell["line.short"], "P1", before.Available)));
        Click(window, $"{shell["pay.all"]}, {shell["pm.Card"]}");
        var asked = 0;
        shell.Daily.Ask = _ => asked++ > 0;
        Click(window, shell["sale.pay"]);
        Assert.Equal((1, before), (asked, store.Stock(item, store.Shop)));
        Assert.Single(shell.Daily.Sale.Lines);
        Click(window, shell["sale.pay"]);
        Assert.Equal(before.OnHand - 3, store.Stock(item, store.Shop).OnHand);
    });

    [Fact]
    public void Basket_becomes_an_order_that_is_paid_made_and_delivered() => In("sale", (shell, window) =>
    {
        var (daily, item) = (shell.Daily, Item(shell, "100102"));
        var before = daily.Store.Stock(item);
        Add(shell, window, "trosed");
        Press(window, Key.F8);
        Assert.Equal("orders", shell.Page);
        Click(window, shell["draft.save"]);
        Assert.Equal(shell["e.customer"], daily.Orders.Draft!.Problem!.Text);
        Type(window, shell["draft.customer"], "Kupac T");
        Type(window, $"{shell["draft.note"]}, {item.Name}", "Plavi štof 07");
        Type(window, shell["draft.advance"], "20.000");
        Press(window, Key.F9);
        Assert.Null(daily.Orders.Draft);
        Assert.Empty(daily.Sale.Lines);
        Assert.True(Shows(window, "Plavi štof 07"));
        Assert.True(Shows(window, "44.900,00"));

        Click(window, shell["ord.complete"]);
        Assert.Equal(before with { OnHand = before.OnHand + 1, Reserved = before.Reserved + 1 }, daily.Store.Stock(item));
        shell.Daily.Ask = _ => false;
        Click(window, shell["ord.deliver"]);
        Assert.Equal(OrderState.Ready, daily.Store.Orders[0].State); // Not paid, and the answer was no.
        Click(window, shell["pay.all"]);
        Click(window, shell["ord.pay.go"]);
        Assert.Equal(0, daily.Store.Orders[0].Remaining);
        shell.Daily.Ask = _ => throw new InvalidOperationException("Paid orders need no question");
        Click(window, shell["ord.deliver"]);
        Assert.Equal(OrderState.Delivered, daily.Store.Orders[0].State);
        Assert.Equal(before, daily.Store.Stock(item));
        Assert.True(Shows(window, "Kupac T")); // It left the list of open orders, but stays in front of the person.
    });

    [Fact]
    public void Giving_up_an_order_keeps_the_basket() => In("sale", (shell, window) =>
    {
        Add(shell, window, "cipelar");
        Click(window, shell["sale.order"]);
        Type(window, shell["draft.customer"], "Kupac T");
        shell.Daily.Ask = _ => false;
        Click(window, shell["cancel"]);
        Assert.Equal("Kupac T", shell.Daily.Orders.Draft!.Customer);
        Assert.Empty(shell.Daily.Sale.Lines); // The goods are in one place only.
        shell.Daily.Ask = _ => true;
        Click(window, shell["cancel"]);
        Assert.Null(shell.Daily.Orders.Draft);
        Assert.Single(shell.Daily.Sale.Lines);
    });

    [Fact]
    public void Order_offers_only_places_with_enough_free_goods() => In("orders", (shell, window) =>
    {
        Click(window, shell["ord.new"]);
        Add(shell, window, "300303");
        var line = shell.Daily.Orders.Draft!.Lines.Single();
        Assert.Equal("P1", line.Source!.Value!.Code);
        Assert.Equal(Visibility.Collapsed, line.MovedVisibility);
        line.Source = line.Sources.Single(s => s.Value?.Code == "MAG");
        Ui.Settle();
        Type(window, line.QuantityName, "50");
        Assert.Null(line.Source!.Value);
        Assert.Single(line.Sources);
        Assert.True(Shows(window, shell["draft.moved"]));
        Type(window, line.QuantityName, "1");
        Assert.Equal("MAG", line.Source!.Value!.Code);
        Assert.False(Shows(window, shell["draft.moved"]));
    });

    [Fact]
    public void Stock_is_filtered_and_opens_the_card_and_the_sale() => In("stock", (shell, window) =>
    {
        var stock = shell.Daily.Stock;
        var table = Ui.Visible<DataGrid>(window).Single();
        Assert.Equal(shell.Daily.Store.Items.Count(i => !i.Service), table.Items.Count);
        stock.OnlyLow = true;
        Ui.Settle();
        Assert.NotEmpty(stock.Rows);
        Assert.All(stock.Rows, r => Assert.True(shell.Daily.Store.Stock(r.Item).Available < r.Item.Minimum));
        stock.OnlyLow = false;
        Type(window, shell["stock.search"], "civiluk");
        table.SelectedIndex = 0;
        Ui.Settle();
        stock.Figure = stock.Figures[1];
        Ui.Settle();
        Assert.Equal("Čiviluk Ibar", stock.SelectedRow!.Name);
        Press(table, Key.Enter);
        Assert.Equal("card", shell.Page);
        Assert.True(Shows(window, "Čiviluk Ibar"));
        Click(window, shell["stock.sell"]);
        Assert.Equal(("sale", "Čiviluk Ibar"), (shell.Page, shell.Daily.Sale.Lines.Single().Name));
    });

    [Fact]
    public void Reservation_on_the_card_opens_its_order() => In("card", (shell, window) =>
    {
        shell.Daily.OpenCard(Item(shell, "200201"));
        Ui.Settle();
        var row = shell.Daily.Card.Reservations.Single();
        shell.Daily.Orders.Filter = shell.Daily.Orders.Filters[2];
        Click(window, row.Text);
        Assert.Equal(("orders", row.Order), (shell.Page, shell.Daily.Orders.SelectedRow!.Order));
        Assert.True(Shows(window, row.Order.Number));
    });

    [Fact]
    public void Movements_of_one_place_end_with_its_quantity() => In("card", (shell, window) =>
    {
        var card = shell.Daily.Card;
        foreach (var place in card.Places.Skip(1))
        {
            card.Place = place;
            Ui.Settle();
            Assert.Equal(card.PlaceRows.Single(r => r.Name == place.Value!.Name).OnHand, card.Movements.FirstOrDefault()?.Balance ?? "0");
        }
    });

    [Fact]
    public void Basket_of_the_next_customer_and_an_open_order_do_not_mix() => In("sale", (shell, window) =>
    {
        var daily = shell.Daily;
        Add(shell, window, "cipelar");
        Press(window, Key.F8);
        var draft = daily.Orders.Draft!;
        shell.Page = "sale";
        Ui.Settle();
        Add(shell, window, "300303");
        Press(window, Key.F8);
        Assert.Same(draft, daily.Orders.Draft);
        Assert.Equal(shell["draft.first"], shell.Notice?.Text);
        var texts = new List<string>();
        daily.Ask = q => { texts.Add(q.Message); return false; };
        daily.Orders.Open(daily.Store.Orders[0]); // From the item card.
        Assert.Same(draft, daily.Orders.Draft);
        Assert.Equal([shell["draft.leave.all"]], texts);
        draft.Customer = "Kupac T";
        draft.Save();
        Assert.Null(daily.Orders.Draft);
        Assert.Equal("300303", daily.Sale.Lines.Single().Item.Code);
    });

    [Fact]
    public void Basket_comes_back_as_it_was_without_the_change_of_another_customer() => In("sale", (shell, window) =>
    {
        var daily = shell.Daily;
        Add(shell, window, "cipelar");
        Type(window, shell["pm.Cash"], "1.000");
        Press(window, Key.F8);
        shell.Page = "sale";
        Ui.Settle();
        Add(shell, window, "300303");
        Type(window, shell["pm.Cash"], "20.000");
        Press(window, Key.F9);
        Assert.NotNull(daily.Sale.Last);
        Assert.True(daily.Orders.GiveUp());
        Assert.Null(daily.Sale.Last);
        Assert.Equal(("400402", "1.000"), (daily.Sale.Lines.Single().Item.Code, daily.Sale.Payments[0].Text));
    });

    [Fact]
    public void Open_order_and_basket_notice_that_goods_were_taken_meanwhile() => In("sale", (shell, window) =>
    {
        var (daily, item) = (shell.Daily, Item(shell, "300303"));
        var (store, free) = (daily.Store, daily.Store.Stock(Item(shell, "300303"), daily.Store.Shop).Available);
        Add(shell, window, "300303");
        Press(window, Key.F8);
        var line = daily.Orders.Draft!.Lines.Single();
        Assert.Equal(store.Shop, line.Source!.Value);
        daily.Sale.Add(item);
        Assert.Null(daily.Sale.Lines.Single().Remark);
        store.Sell([new(item, free)], new Dictionary<PaymentMethod, decimal> { [PaymentMethod.Card] = item.Price * free });
        daily.Refresh();
        Assert.DoesNotContain(line.Sources, s => s.Value == store.Shop);
        Assert.NotNull(daily.Sale.Lines.Single().Remark);
    });

    [Fact]
    public void New_order_with_items_is_not_lost_without_a_question() => In("orders", (shell, window) =>
    {
        Click(window, shell["ord.new"]);
        Click(window, shell["cancel"]); // Nothing was written, so nothing is asked.
        Assert.Null(shell.Daily.Orders.Draft);
        Click(window, shell["ord.new"]);
        Add(shell, window, "300303");
        shell.Daily.Ask = _ => false;
        Click(window, shell["cancel"]);
        Assert.Single(shell.Daily.Orders.Draft!.Lines);
    });

    [Fact]
    public void Order_whose_goods_were_sold_says_so_and_asks_before_delivery() => In("orders", (shell, window) =>
    {
        var (daily, item) = (shell.Daily, Item(shell, "400401"));
        var store = daily.Store;
        var order = store.PlaceOrder("Kupac T", "", "", 7, [new(new(item, 1), "", store.Shop)]);
        store.Pay(order, PaymentMethod.Card, order.Remaining);
        daily.Orders.Open(order);
        store.Sell([new(item, store.Stock(item, store.Shop).OnHand)], new Dictionary<PaymentMethod, decimal> { [PaymentMethod.Card] = item.Price * store.Stock(item, store.Shop).OnHand });
        daily.Refresh();
        Ui.Settle();
        Assert.True(Shows(window, shell["os.Endangered"]));
        Assert.True(Shows(window, string.Format(shell["src.endangered"], store.Shop.Name)));
        daily.Ask = _ => false;
        Click(window, shell["ord.deliver"]);
        Assert.Equal((OrderState.Ready, 0m), (order.State, store.Stock(item, store.Shop).OnHand));
        daily.Ask = _ => true;
        Click(window, shell["ord.deliver"]);
        Assert.Equal((OrderState.Delivered, -1m), (order.State, store.Stock(item, store.Shop).OnHand));
    });

    [Fact]
    public void Refused_payment_puts_the_cursor_into_cash() => In("sale", (shell, window) =>
    {
        Add(shell, window, "300303");
        Press(window, Key.F9);
        Assert.Equal(shell["e.unpaid"], shell.Daily.Sale.Problem!.Text);
        Assert.Same(Field(window, shell["pm.Cash"]), FocusManager.GetFocusedElement(window));
        Type(window, shell["pm.Card"], "20.000");
        Assert.Equal(shell["sale.over"], shell.Daily.Sale.RestName);
    });

    [Fact]
    public void Search_or_filter_without_a_result_hides_the_other_order() => In("orders", (shell, window) =>
    {
        Type(window, shell["ord.search"], "zzz");
        Assert.DoesNotContain(Ui.Visible<Button>(window), b => Equals(b.Content, shell["ord.deliver"]) || Equals(b.Content, shell["ord.pay.go"]));
        Type(window, shell["ord.search"], "");
        foreach (var late in shell.Daily.Store.Orders.Where(o => o.Late(shell.Daily.Store.Today)).ToList())
        {
            if (late.State == OrderState.InProgress)
                shell.Daily.Store.Complete(late);
            shell.Daily.Store.Deliver(late);
        }
        shell.Daily.Orders.Filter = shell.Daily.Orders.Filters[1];
        Ui.Settle();
        Assert.Equal(Visibility.Collapsed, shell.Daily.Orders.DetailVisibility);
        shell.Daily.Orders.Filter = shell.Daily.Orders.Filters[0];
        Ui.Settle();
        Assert.Contains(Ui.Visible<Button>(window), b => Equals(b.Content, shell["ord.pay.go"]));
    });

    [Theory]
    [InlineData("stock")]
    [InlineData("card")]
    public void Table_fits_again_when_the_window_changes_its_size(string page) => In(page, (_, window) =>
    {
        foreach (var width in new[] { window.MinWidth, 1280, window.MinWidth })
        {
            window.Width = width;
            Ui.Settle();
            foreach (var table in Ui.Visible<DataGrid>(window))
                Assert.InRange(table.Columns.Where(c => c.Visibility == Visibility.Visible).Sum(c => c.ActualWidth), 1, table.ActualWidth);
        }
    });

    [Fact]
    public void Trip_goes_from_the_request_to_the_accepted_settlement() => In("travels", (shell, window) =>
    {
        var (travel, desk) = (shell.Daily.Travel, shell.Daily.Store.Travel);
        Click(window, shell["trv.new"]);
        Press(window, Key.F9);
        Assert.True(Shows(window, shell["e.trv.place"]));
        Assert.Same(Field(window, shell["trv.place"]), FocusManager.GetFocusedElement(window));
        Type(window, shell["trv.place"], "Mesto");
        Type(window, shell["trv.purpose"], "Posao");
        Type(window, shell["trv.leavedate"], "26.12.2026");
        Type(window, shell["trv.leavetime.full"], "8:00");
        Type(window, shell["trv.returndate"], "26.12.2026.");
        Type(window, shell["trv.returntime"], "17:00");
        Type(window, shell["trv.estimate"], "1.000");
        Type(window, shell["trv.advance"], "2.735,51");
        Press(window, Key.F9);
        Assert.True(Shows(window, string.Format(shell["e.trv.advance"], "2.735,50")));
        Type(window, shell["trv.advance"], "2.735,50");
        Press(window, Key.F9);
        var trip = Assert.IsType<BusinessTrip>(desk.Papers[0]);
        Ui.Settle();
        Assert.True(FocusManager.GetFocusedElement(window) is ListBox or ListBoxItem);
        Assert.True(Shows(window, shell["trv.TravelState.Waiting"]));

        Click(window, shell["trv.approve"]);
        Click(window, shell["trv.settle"]);
        Click(window, shell["trv.addcost"]);
        Type(window, shell["trv.receipt"] + ", 1", "Račun 1");
        Assert.Same(Field(window, shell["trv.receipt"] + ", 1"), FocusManager.GetFocusedElement(window));
        Type(window, shell["trv.costamount"] + ", 1", "79228162514264337593543950335");
        Press(window, Key.F9);
        Assert.True(Shows(window, string.Format(shell["e.trv.large"], "10.000.000,00")));
        Type(window, shell["trv.costamount"] + ", 1", "500");
        Press(window, Key.F9);
        Assert.True(Shows(window, shell["e.trv.report"]));
        Type(window, shell["trv.report"], "Završeno");
        Assert.True(Shows(window, shell["trv.giveback"]));
        Press(window, Key.F9);
        Assert.Equal(-500m, desk.ToPay(trip));
        Assert.True(Shows(window, "500,00"));
        Click(window, shell["trv.print"]);
        Assert.Equal(shell["trv.TravelState.Settled"], shell.Document.Mark);
        shell.Page = "travels";
        Ui.Settle();
        shell.Daily.Ask = _ => true;
        Click(window, shell["trv.accept"]);
        Assert.Equal(TravelState.Closed, trip.State);

        Click(window, shell["trv.print"]);
        Assert.Equal("document", shell.Page);
        Assert.Contains(trip.Number, shell.Document.Subtitle);
        Assert.Equal(("travelcosts", shell["trv.giveback"], "500,00"), (shell.Document.Id, shell.Document.Main!.Label, shell.Document.Main.Value));
        // A sample can still be opened afterwards.
        shell.Document = shell.Documents[0];
        Ui.Settle();
        Assert.Same(shell.Documents[0], shell.Document);
    });

    [Fact]
    public void Vehicle_order_takes_drives_until_the_vehicle_returns() => In("travels", (shell, window) =>
    {
        var desk = shell.Daily.Store.Travel;
        Click(window, shell["trv.newvehicle"]);
        Type(window, shell["d.route"], "A – B – A");
        Press(window, Key.F9);
        var order = Assert.IsType<VehicleOrder>(desk.Papers[0]);
        Click(window, shell["trv.return.go"]);
        Assert.True(Shows(window, shell["e.trv.nodrive"]));
        Type(window, shell["d.route"], "A – B");
        Type(window, shell["trv.left"], "7:00");
        Type(window, shell["trv.came"], "8:15");
        Type(window, shell["trv.endkm"], "84.697");
        Click(window, shell["trv.adddrive"]);
        Assert.True(Shows(window, string.Format(shell["e.trv.km"], "84.697")));
        Type(window, shell["trv.endkm"], "84.750");
        Click(window, shell["trv.adddrive"]);
        Assert.Equal(53, order.Kilometres);
        Assert.Equal("", Field(window, shell["d.route"]).Text);
        Type(window, shell["trv.fuel"], "10 l");
        // A drive that passes midnight, first forgotten and then added; the fuel stays.
        Type(window, shell["d.route"], "B – A");
        Type(window, shell["trv.left"], "9:00");
        Type(window, shell["trv.came"], "8:00");
        Type(window, shell["trv.endkm"], "84.800");
        Click(window, shell["trv.return.go"]);
        Assert.True(Shows(window, shell["e.trv.unsaved"]));
        Click(window, shell["trv.adddrive"]);
        Assert.True(Shows(window, shell["e.trv.drive"]));
        Type(window, shell["trv.came"], "10:00");
        // Neither a filter nor another order may take the typed drive away without a question.
        var asked = 0;
        shell.Daily.Ask = _ => ++asked < 0;
        shell.Daily.Travel.Filter = shell.Daily.Travel.Filters.Single(f => f.Value == TravelFilter.Done);
        Ui.Settle();
        Assert.Equal("B – A", Field(window, shell["d.route"]).Text);
        shell.Daily.Travel.SelectedRow = shell.Daily.Travel.Rows[0];
        Ui.Settle();
        Assert.Equal((1, "B – A"), (asked, Field(window, shell["d.route"]).Text));
        Click(window, shell["trv.adddrive"]);
        Assert.Equal(103, order.Kilometres);
        shell.Daily.Travel.Select(order);
        Type(window, shell["trv.fuel"], "10 l");
        shell.Daily.Ask = _ => true;
        Click(window, shell["trv.return.go"]);
        Assert.False(order.Open);
        shell.Daily.Travel.Select(order);
        Ui.Settle();
        Click(window, shell["trv.reopen"]);
        Assert.Equal("10 l", Field(window, shell["trv.fuel"]).Text);
        // The saved note is no typed text: leaving asks nothing, and coming back finds it again.
        shell.Daily.Ask = _ => throw new InvalidOperationException();
        shell.Daily.Travel.Filter = shell.Daily.Travel.Filters.Single(f => f.Value == TravelFilter.All);
        shell.Daily.Travel.SelectedRow = shell.Daily.Travel.Rows[0];
        shell.Daily.Travel.SelectedRow = shell.Daily.Travel.Rows.Single(r => r.Paper == order);
        Ui.Settle();
        Assert.Equal("10 l", Field(window, shell["trv.fuel"]).Text);
        shell.Daily.Ask = _ => true;
        Click(window, shell["trv.return.go"]);
        Assert.False(order.Open);
        Assert.Equal("10 l", order.Fuel);
        Click(window, shell["trv.print"]);
        Assert.Equal("vehicle", shell.Document.Id);
        Assert.Contains(order.Number, shell.Document.Subtitle);
    });

    [Fact]
    public void Travel_form_is_left_only_after_a_question_when_something_was_typed() => In("travels", (shell, window) =>
    {
        Click(window, shell["trv.new"]);
        Click(window, shell["cancel"]);
        Assert.Null(shell.Daily.Travel.Form);
        Click(window, shell["trv.new"]);
        Click(window, shell["cancel"]);
        Ui.Settle();
        Assert.True(FocusManager.GetFocusedElement(window) is ListBox or ListBoxItem);
        // An order that is withdrawn takes its typed text along.
        shell.Daily.Travel.StartVehicle();
        var order = shell.Daily.Travel.Vehicle!;
        (order.Vehicle, order.Route) = (order.Vehicles[0], "A – B");
        order.Save();
        Ui.Settle();
        Type(window, shell["trv.fuel"], "5 l");
        shell.Daily.Ask = _ => true;
        Click(window, shell["trv.withdraw"]);
        Assert.Equal("", shell.Daily.Travel.Fuel);
        Click(window, shell["trv.new"]);
        // A choice counts as well as a text.
        shell.Daily.Travel.Trip!.Person = shell.Daily.Travel.Trip.People[2];
        var asked = 0;
        shell.Daily.Ask = _ => asked++ > 0;
        Click(window, shell["cancel"]);
        Assert.NotNull(shell.Daily.Travel.Form);
        Click(window, shell["cancel"]);
        Assert.Null(shell.Daily.Travel.Form);
    });
}
