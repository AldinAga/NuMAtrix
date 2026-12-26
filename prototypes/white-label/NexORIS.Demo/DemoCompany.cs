using NexORIS.Core;

namespace NexORIS.Demo;

/// <summary>Invented goods, quantities and customers. The past is made by the same methods that the screens call, so it follows the same rules.</summary>
public static class DemoCompany
{
    public static Store Create(PermissionCatalog catalog)
    {
        Location p1 = new("P1", "Prodavnica 1, Beograd", QuantityDiscount: true), p2 = new("P2", "Prodavnica 2"), p3 = new("P3", "Prodavnica 3"), warehouse = new("MAG", "Magacin"), factory = new("FAB", "Fabrika");
        Item corner = new("100101", "Ugaona garnitura Tisa", "Garniture", "kom", 118_900, 73_720, Produced: true, ToOrder: true, Minimum: 1),
            sofa = new("100102", "Trosed Lana", "Garniture", "kom", 64_900, 40_240, Produced: true, ToOrder: true, Minimum: 3),
            loveseat = new("100103", "Dvosed Lana", "Garniture", "kom", 52_400, 32_490, Produced: true, ToOrder: true, Minimum: 2),
            armchair = new("100104", "Fotelja Lana", "Garniture", "kom", 31_900, 19_780, Produced: true, ToOrder: true, Minimum: 4),
            stool = new("100105", "Tabure Lana", "Garniture", "kom", 9_800, 6_080, Produced: true, Minimum: 4),
            bed = new("200201", "Krevet Morava 160 × 200 cm", "Spavaća soba", "kom", 58_700, 32_290, Minimum: 3),
            mattress = new("200202", "Dušek Morava 160 × 200 cm", "Spavaća soba", "kom", 41_300, 22_720, Minimum: 4),
            nightstand = new("200203", "Noćni ormarić Morava", "Spavaća soba", "kom", 11_900, 6_550, Minimum: 6),
            table = new("300301", "Trpezarijski sto Drina, hrast", "Trpezarija", "kom", 46_800, 25_740, Minimum: 2),
            chair = new("300302", "Stolica Drina", "Trpezarija", "kom", 8_950, 4_920, Minimum: 24),
            coffee = new("300303", "Klub sto Vrbas, hrast", "Dnevna soba", "kom", 19_800, 10_890, Minimum: 5),
            dresser = new("400401", "Komoda Ibar, tri fioke", "Dnevna soba", "kom", 24_600, 13_530, Minimum: 4),
            shoes = new("400402", "Cipelar Ibar", "Predsoblje", "kom", 13_400, 7_370, Minimum: 5),
            hanger = new("400403", "Čiviluk Ibar", "Predsoblje", "kom", 4_990, 2_740, Minimum: 8),
            pillow = new("500501", "Ukrasni jastuk, sivi", "Dekoracija", "kom", 1_250, 690, Minimum: 20),
            lamp = new("500502", "Stona lampa Zlatar", "Dekoracija", "kom", 3_450, 1_900, Minimum: 6),
            delivery = new("900001", "Isporuka", "Usluge", "usl", 3_500, 0, Service: true),
            assembly = new("900002", "Montaža", "Usluge", "usl", 2_500, 0, Service: true);
        Location[] places = [p1, p2, p3, warehouse, factory];
        var store = new Store
        {
            // The past is written by the shop manager, who may give discounts.
            Today = new(2026, 12, 1), VatRate = 20, PaidBeforeDelivery = 30, DiscountLimit = 5, QuantityDiscounts = [new(300_000, 3), new(600_000, 5), new(900_000, 7)],
            Shops = [p1, p2, p3], Workplaces = new Dictionary<string, Location> { ["prodavac-2"] = p2 }, Warehouse = warehouse, Access = new(catalog, Users()), UserId = "sef-salona", Locations = places,
            Items = [corner, sofa, loveseat, armchair, stool, bed, mattress, nightstand, table, chair, coffee, dresser, shoes, hanger, pillow, lamp, delivery, assembly],
        };

        void Open(Item item, params int[] quantities)
        {
            foreach (var (place, quantity) in places.Zip(quantities).Where(q => q.Second > 0))
                store.Move(item, place, MovementKind.Opening, "PS-2026/12", quantity);
        }
        void Send(Item item, Location from, Location to, int quantity, string document)
        {
            store.Move(item, from, MovementKind.TransferOut, document, -quantity);
            store.Move(item, to, MovementKind.TransferIn, document, quantity);
        }
        void Sell(params Line[] lines) => store.Sell(lines, new Dictionary<PaymentMethod, decimal> { [PaymentMethod.Card] = lines.Sum(l => l.Total) });
        Order Order(string customer, int days, string seller, decimal advance, params OrderLine[] lines) =>
            store.PlaceOrder(customer, "[Telefon]", "[Ulica i broj, mesto]", days, lines, new(store.Today, PaymentMethod.Cash, advance), seller);
        OrderLine Take(Item item, int quantity, Location from, string note = "", int discount = 0) => new(new(item, quantity, discount), note, from);
        OrderLine Make(Item item, int quantity, string note) => new(new(item, quantity), note, null);
        OrderLine Do(Item service) => new(new(service, 1), "", null);

        Open(corner, 1, 1, 0, 0, 0);
        Open(sofa, 2, 1, 1, 2, 1);
        Open(loveseat, 1, 1, 0, 1, 0);
        Open(armchair, 3, 2, 1, 3, 2);
        Open(stool, 2, 2, 1, 4, 0);
        Open(bed, 1, 1, 1, 4, 0);
        Open(mattress, 1, 1, 1, 5, 0);
        Open(nightstand, 2, 2, 0, 3, 0);
        Open(table, 1, 1, 1, 2, 0);
        Open(chair, 8, 6, 4, 20, 0);
        Open(coffee, 2, 1, 1, 5, 0);
        Open(dresser, 2, 1, 1, 3, 0);
        Open(shoes, 1, 1, 0, 1, 0);
        Open(hanger, 4, 3, 2, 12, 0);
        Open(pillow, 12, 10, 8, 40, 0);
        Open(lamp, 1, 0, 1, 0, 0);

        store.Today = new(2026, 12, 3);
        Sell(new Line(coffee, 1), new Line(pillow, 4));
        var a = Order("Kupac A (demo)", 21, "Prodavac 2 (demo)", 40_000, Make(corner, 1, "Sivi štof 05, trosed desno, tri velika jastuka"), Do(delivery));
        store.Today = new(2026, 12, 7);
        Send(coffee, warehouse, p1, 2, "PR-0207/26");
        Send(chair, warehouse, p1, 6, "PR-0207/26");
        var b = Order("Kupac B (demo)", 7, "Prodavac 1 (demo)", 30_000, Take(table, 1, warehouse), Take(chair, 6, warehouse, "Tapacirung bež", 5), Do(delivery), Do(assembly));
        store.Today = new(2026, 12, 10);
        store.Move(shoes, warehouse, MovementKind.Purchase, "UL-0098/26", 4);
        store.Move(sofa, factory, MovementKind.Production, "RN-0311/26", 2);
        Sell(new Line(shoes, 1), new Line(hanger, 1));
        store.Today = new(2026, 12, 14);
        store.Pay(b, PaymentMethod.Card, b.Remaining);
        store.Dispatch(b);
        store.Deliver(b);
        Send(sofa, factory, warehouse, 2, "PR-0214/26");
        var c = Order("Kupac C (demo)", 21, "Prodavac 1 (demo)", 25_000, Make(sofa, 1, "Zeleni štof 12, noge bukva"), Make(armchair, 2, "Zeleni štof 12, noge bukva"), Do(delivery));
        store.Today = new(2026, 12, 17);
        store.Move(coffee, p1, MovementKind.Return, "PV-0019/26", 1);
        Send(shoes, warehouse, p2, 1, "PR-0219/26");
        store.Complete(a);
        Order("Kupac D (demo)", 5, "Prodavac 3 (demo)", 20_000, Take(bed, 1, warehouse), Take(mattress, 1, warehouse), Do(delivery));
        store.Today = new(2026, 12, 21);
        store.Move(pillow, p1, MovementKind.Count, "PO-0012/26", -1);
        Sell(new Line(dresser, 1), new Line(lamp, 1));
        Order("Kupac E (demo)", 30, "Prodavac 2 (demo)", 50_000, Make(corner, 1, "Bež štof 02, trosed levo"), Take(coffee, 1, warehouse));
        var h = Order("Kupac H (demo)", 7, "Prodavac 2 (demo)", 10_000, Take(stool, 2, warehouse));
        store.Today = new(2026, 12, 24);
        store.Dispatch(h);
        store.Pay(c, PaymentMethod.Transfer, 40_000);
        Order("Kupac F (demo)", 4, "Prodavac 1 (demo)", 10_000, Take(nightstand, 2, warehouse), Take(lamp, 1, p3));
        Sell(new Line(coffee, 1), new Line(stool, 1));
        store.Today = new(2026, 12, 26);
        Order("Kupac G (demo)", 28, "Prodavac 1 (demo)", 35_000, Make(sofa, 1, "Sivi štof 05, noge crne, dva mala jastuka"), Make(loveseat, 1, "Sivi štof 05, noge crne"), Take(coffee, 1, p1), Do(delivery));
        Travels(store);
        store.UserId = "prodavac-1";
        return store;
    }

    /// <summary>Travel orders in every state. The amount for a day is the tax-free limit read on 2026-12-26; the company sets its own.</summary>
    private static void Travels(Store store)
    {
        Employee buyer = new("Zaposleni 1 (demo)", "Nabavka (demo)", "Magacin"), fitter = new("Zaposleni 2 (demo)", "Montažer (demo)", "Magacin"),
            seller = new("Zaposleni 3 (demo)", "Prodavac (demo)", "Prodavnica 2"), driver = new("Zaposleni 4 (demo)", "Vozač (demo)", "Magacin");
        Vehicle van = new("Kombi (demo)", "[Registracija 1]", 84_210), truck = new("Kamion (demo)", "[Registracija 2]", 131_480), car = new("Putničko vozilo (demo)", "[Registracija 3]", 45_120);
        var end = store.Today;
        var desk = store.Travel = new(() => store.Today)
        {
            Rules = new(PerDiem: 3_471, SettleDays: 3, VehicleOrderDays: 30, HalfFrom: 8, FullAfter: 12, LongestDays: 30, LargestAmount: 10_000_000), Approver = "Direktor (demo)", Employees = [buyer, fitter, seller, driver], Vehicles = [van, truck, car],
        };
        DateTime At(int day, int hour, int minute = 0) => new(2026, 12, day, hour, minute, 0);
        BusinessTrip Ask(int day, Employee who, string place, string purpose, DateTime leaves, DateTime returns, Transport transport, Lodging lodging, decimal estimate, decimal advance, bool approve = true)
        {
            store.Today = new(2026, 12, day);
            var trip = desk.Request(new(who, place, purpose, leaves, returns, transport, lodging, false, estimate, advance));
            if (approve)
                desk.Decide(trip, true);
            return trip;
        }

        desk.Cancel(Ask(3, driver, "[Mesto I]", "Preuzimanje vozila sa servisa.", At(4, 7), At(4, 16), Transport.Public, Lodging.None, 1_500, 1_000));
        desk.Cancel(desk.Issue(seller, car, "[Mesto polaska] – [Mesto A] – [Mesto polaska]", ""));
        var fair = Ask(7, seller, "[Mesto A]", "Obuka za rad sa novim programom nameštaja.", At(8, 6, 30), At(8, 17), Transport.Public, Lodging.None, 2_400, 0);
        store.Today = new(2026, 12, 9);
        desk.Settle(fair, At(8, 6, 30), At(8, 17, 10), [new(CostKind.Ticket, "Karte 1 i 2 (demo)", 2_360)], "Obuka je završena, materijal je podeljen kolegama.");
        desk.Check(fair, true);
        desk.Decide(Ask(14, fitter, "[Mesto B]", "Poseta sajmu alata.", At(20, 8), At(20, 20), Transport.OwnCar, Lodging.None, 6_000, 5_000, approve: false), false);
        var samples = Ask(18, buyer, "[Mesto C]", "Obilazak dobavljača i preuzimanje uzoraka.", At(21, 7), At(22, 18), Transport.CompanyCar, Lodging.Invoice, 9_500, 10_000);
        Ask(18, fitter, "[Mesto D]", "Montaža kuhinje i otklanjanje reklamacije kod kupca.", At(21, 6), At(21, 19), Transport.CompanyCar, Lodging.None, 1_500, 3_000);
        store.Today = new(2026, 12, 21);
        var delivery = desk.Issue(buyer, van, "[Mesto polaska] – [Mesto C] – [Mesto polaska]", samples.Number);
        store.Today = new(2026, 12, 22);
        desk.Add(delivery, "[Mesto polaska] – [Mesto C]", At(21, 7), At(21, 10, 30), 84_452);
        desk.Add(delivery, "[Mesto C] – [Mesto polaska]", At(22, 14, 20), At(22, 18), 84_697, "Utovar uzoraka, 40 minuta.");
        desk.Return(delivery, "38 l, račun 311 (demo)");
        store.Today = new(2026, 12, 23);
        desk.Settle(samples, At(21, 7), At(22, 18), [new(CostKind.Lodging, "Račun 12 (demo)", 7_800), new(CostKind.Toll, "Potvrde (demo)", 1_640)], "Pregledani uzorci štofova. Dogovorena isporuka za januar.");
        desk.Check(samples, true);
        var service = Ask(23, seller, "[Mesto E]", "Ispomoć u drugoj prodavnici.", At(24, 8), At(24, 17, 30), Transport.Public, Lodging.None, 1_800, 0);
        var goods = desk.Issue(driver, truck, "[Mesto polaska] – [Mesto E] – [Mesto F] – [Mesto polaska]", "Isporuka robe kupcima");
        store.Today = new(2026, 12, 24);
        desk.Add(goods, "[Mesto polaska] – [Mesto E]", At(24, 7, 15), At(24, 9, 40), 131_612, "Istovar kod kupca, 30 minuta.");
        desk.Add(goods, "[Mesto E] – [Mesto F]", At(24, 10, 10), At(24, 11, 25), 131_668);
        desk.Add(goods, "[Mesto F] – [Mesto polaska]", At(24, 12), At(24, 14, 50), 131_809);
        store.Today = new(2026, 12, 25);
        desk.Settle(service, At(24, 7, 45), At(24, 17, 30), [new(CostKind.Ticket, "Karta 7 (demo)", 1_720)], "Zamena za kolegu na bolovanju.");
        Ask(25, buyer, "[Mesto G]", "Dogovor o cenama za narednu godinu.", At(28, 7), At(29, 16), Transport.CompanyCar, Lodging.Invoice, 9_000, 8_000);
        store.Today = end;
        Ask(26, fitter, "[Mesto H]", "Uzimanje mera za garnituru po porudžbini.", At(29, 7), At(29, 18, 30), Transport.CompanyCar, Lodging.None, 1_200, 0, approve: false);
    }

    /// <summary>Who gets what at the start follows the owner's answers of 2026-12-26 where there is one; the rest is an example to be switched.</summary>
    private static IEnumerable<UserAccount> Users()
    {
        string[] sales = ["sale.create", "order.manage", "order.deliver"];
        string[] management = [.. sales, "discount.give", "discount.approve", "refund.approve", "price.purchase.read", "payroll.read"];
        static UserAccount User(string id, string name, string title, params string[] permissions) => new(id, $"{name} (demo)", title, $"{id}@primer.test", true, permissions.ToHashSet());
        return
        [
            User("prodavac-1", "Prodavac 1", "Prodavac", sales),
            User("prodavac-2", "Prodavac 2", "Prodavac", sales),
            User("sef-salona", "Šef salona", "Šef salona", [.. sales, "discount.give"]),
            User("menadzer", "Menadžer", "Menadžer maloprodaje", [.. sales, "discount.give"]),
            User("direktor", "Direktor", "Direktor", management),
            User("zamenik", "Zamenik", "Zamenik direktora", management),
            User("obracun", "Obračun zarada", "Obračun zarada", "payroll.read"),
            User("superadmin", "SuperAdministrator", "SuperAdministrator", "user.manage", "reports.recipients.manage"),
        ];
    }
}
