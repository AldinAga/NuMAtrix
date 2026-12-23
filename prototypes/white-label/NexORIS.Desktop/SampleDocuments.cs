namespace NexORIS.Desktop;

/// <summary>Invented data for one document of each kind. Amounts are added up from the lines. The tax rate and the periods belong to the samples; they are not rules of the program.</summary>
internal sealed class SampleDocuments(Func<string, string> t)
{
    private const decimal VatRate = 0.20m;
    private static readonly string VatRateText = Written.Whole(VatRate * 100) + "%";
    private static readonly DateOnly Today = new(2026, 12, 23);

    private sealed record Goods(string Code, string Name, string Note, string Unit, decimal Quantity, decimal Price, decimal Discount = 0)
    {
        public decimal Value => Quantity * Price * (1 - Discount);
        public string Title => Note.Length == 0 ? Name : Name + "\n" + Note;
    }

    private static readonly Goods[] Order =
    [
        new("100001", "Trosed, demo artikal", "Štof siva 05, noge bukva, sa dva ukrasna jastuka", "kom", 1, 74_500),
        new("100002", "Fotelja, demo artikal", "Štof siva 05", "kom", 2, 28_900),
        new("100003", "Klub sto, demo artikal", "Hrast, 110 × 60 cm", "kom", 1, 16_500),
        new("900002", "Isporuka i montaža", "", "usl", 1, 2_800),
    ];

    /// <summary>In the order of the list on the screen; documents of one group stay together.</summary>
    public IReadOnlyList<SampleDocument> All() =>
    [
        Quote(), Contract(), Invoice(), Advance(), Dispatch(), CreditNote(), new("report", t("grp.sales"), t("rep.title"), Internal: true) { Subtitle = $"{SampleReport.Demo.Shop}, {SampleReport.Demo.DayText}" },
        PurchaseOrder(), SupplierReturn(), Costing(),
        Transfer(), PriceChange(), Stocktake(),
        Complaint(), ServiceOrder(), ProductionOrder(), ProductionReceipt(),
        OpenItems(), Offset(), Assignment(), Posting(), Cash(), Travel(),
    ];

    // Sales

    private SampleDocument Quote() => WithVat(new("quote", t("grp.sales"), t("d.quote"))
    {
        Facts = [new(t("d.number"), "PON-0012/26"), Issued(Today.AddDays(-8)), new(t("d.validuntil"), Written.Date(Today.AddDays(7))), new(t("d.term"), "30 dana")],
        Parties = [Buyer(), Delivery()],
        Sections = [Priced(Order)],
        Notes = [new(t("d.payterms"), "15 dana od isporuke"), new(t("doc.pay"), t("doc.account"))],
        Remark = t("d.quote.note"),
        Signatures = [t("d.made"), t("d.accepted")],
    }, Order, "doc.base", "doc.total");

    private SampleDocument Contract()
    {
        Goods[] lines =
        [
            new("100001", "Trosed, demo artikal", "Štof siva 05, noge bukva", "kom", 1, 89_400, 0.10m),
            new("100003", "Klub sto, demo artikal", "Hrast, 110 × 60 cm", "kom", 1, 19_800),
            new("900001", "Isporuka", "", "usl", 1, 2_800),
        ];
        const decimal paid = 30_000;
        var total = lines.Sum(l => l.Value);
        return new("contract", t("grp.sales"), t("d.contract"))
        {
            Facts = [new(t("d.number"), "D-0090"), Issued(Today.AddDays(-9)), new(t("d.deliverby"), Written.Date(Today.AddDays(19))), new(t("rep.seller"), "Prodavac 1 (demo)")],
            Parties = [new(t("doc.buyer"), "Kupac D (demo)", [t("d.contact")]), new(t("d.deliveryplace"), t("d.address"), [t("d.access")])],
            Sections =
            [
                TableSection.Of("", [No, Code, new(t("doc.item")), Unit, Quantity, new(t("d.pricevat"), 92, true), new(t("d.discount"), 58, true), Value],
                    lines.Select((l, i) => new[] { $"{i + 1}", l.Code, l.Title, l.Unit, Written.Whole(l.Quantity), Written.Money(l.Price), l.Discount == 0 ? "" : Written.Whole(l.Discount * 100) + "%", Written.Money(l.Value) })),
                new TextSection(t("d.terms"), t("d.terms.text")),
            ],
            Notes = [new(t("d.payterms"), "Avans pri ugovaranju, ostatak pre isporuke"), new(t("doc.pay"), t("doc.account"))],
            Sums = [new(t("d.totalvat"), Written.Money(total)), new(t("d.paid"), Written.Money(paid))],
            Main = new(t("d.left"), Written.Money(total - paid)),
            Remark = t("d.withvat"),
            Signatures = [t("rep.seller"), t("doc.buyer")],
        };
    }

    private SampleDocument Invoice() => WithVat(new("invoice", t("grp.sales"), t("doc.title"))
    {
        Facts = [new(t("doc.number"), "DEMO-0120/26"), Issued(), new(t("doc.supplied"), Written.Date(Today)), new(t("doc.due"), Written.Date(Today.AddDays(15)))],
        Parties = [Buyer(), Delivery()],
        Sections = [Priced(Order)],
        Notes = [new(t("doc.pay"), t("doc.account")), new(t("doc.reference"), "DEMO-0120/26")],
        Remark = t("doc.currency"),
        Signatures = [t("doc.made"), t("doc.received")],
    }, Order, "doc.base", "doc.total");

    private SampleDocument Advance()
    {
        const decimal received = 60_000;
        var net = Math.Round(received / (1 + VatRate), 2, MidpointRounding.AwayFromZero);
        return new("advance", t("grp.sales"), t("d.advance"))
        {
            Facts = [new(t("doc.number"), "AV-0007/26"), Issued(), new(t("d.receivedon"), Written.Date(Today)), new(t("d.basis"), "PON-0009/26")],
            Parties = [Buyer()],
            Sections = [TableSection.Of("", [No, new(t("d.description")), new(t("doc.base"), 110, true), new(t("doc.vat"), 60, true), new(t("d.vatamount"), 110, true), new(t("doc.value"), 110, true)],
                [["1", "Avans za nameštaj po ponudi", Written.Money(net), VatRateText, Written.Money(received - net), Written.Money(received)]])],
            Notes = [new(t("doc.reference"), "PON-0009/26")],
            Sums = [new(t("doc.base"), Written.Money(net)), new($"{t("doc.vat")} {VatRateText}", Written.Money(received - net))],
            Main = new(t("d.received"), Written.Money(received)),
            Remark = t("d.advance.note"),
            Signatures = [t("doc.made")],
        };
    }

    private SampleDocument Dispatch() => new("dispatch", t("grp.sales"), t("d.dispatch"))
    {
        Facts =
        [
            new(t("d.number"), "OTP-0031/26"), Issued(), new(t("d.basis"), "DEMO-0120/26"), new(t("d.vehicle"), t("d.plate")),
            new(t("d.from"), t("d.address")), new(t("d.to"), t("d.address")), new(t("d.start"), Written.Date(Today) + " 09:00"), new(t("d.end"), Written.Date(Today) + " 12:00"),
        ],
        Parties = [new(t("d.recipient"), "Primer d.o.o.", [t("doc.address"), t("doc.numbers")]), new(t("d.carrier"), "Prevoznik (demo)", [t("doc.address"), t("doc.numbers")])],
        Sections = [TableSection.Of("", [No, Code, new(t("doc.item")), Unit, Quantity, new(t("d.packages"), 80, true)],
            Order.SkipLast(1).Select((l, i) => new[] { $"{i + 1}", l.Code, l.Title, l.Unit, Written.Whole(l.Quantity), Written.Whole(l.Quantity) }),
            ["", "", t("rep.total"), "", Written.Whole(Order.SkipLast(1).Sum(l => l.Quantity)), Written.Whole(Order.SkipLast(1).Sum(l => l.Quantity))])],
        Remark = t("d.dispatch.note"),
        Signatures = [t("d.issuedby"), t("d.carriedby"), t("doc.received")],
    };

    private SampleDocument CreditNote()
    {
        Goods[] lines = [Order[1] with { Quantity = 1 }];
        return WithVat(new("credit", t("grp.sales"), t("d.credit"))
        {
            Facts = [new(t("d.number"), "KO-0003/26"), Issued(), new(t("d.forinvoice"), "DEMO-0120/26"), new(t("d.changedon"), Written.Date(Today))],
            Parties = [Buyer()],
            Sections = [Priced(lines), new TextSection(t("d.reason"), "Vraćena jedna fotelja zbog oštećenja u prevozu.")],
            Remark = t("doc.currency"),
            Signatures = [t("d.made"), t("d.recipient")],
        }, lines, "d.basedown", "d.credited");
    }

    // Purchasing

    private static readonly Goods[] Purchase =
    [
        new("200030", "Cipelarnik, demo artikal", "Bela, visoki sjaj", "kom", 2, 40_000),
        new("300020", "Stolica, demo artikal", "Bukva, natur", "kom", 10, 6_000),
    ];

    private SampleDocument PurchaseOrder() => WithVat(new("purchase", t("grp.purchase"), t("d.purchase"))
    {
        Facts = [new(t("d.number"), "PD-0045/26"), Issued(), new(t("d.deliverby"), Written.Date(Today.AddDays(21))), new(t("d.contactperson"), "Nabavka (demo)")],
        Parties = [Supplier(), new(t("d.deliveryplace"), "Magacin 1 (demo)", [t("doc.address")])],
        Sections = [Priced(Purchase)],
        Notes = [new(t("d.payterms"), "30 dana od prijema robe")],
        Remark = t("doc.currency"),
        Signatures = [t("d.ordered"), t("d.approved")],
    }, Purchase, "doc.base", "d.ordertotal");

    private SampleDocument SupplierReturn()
    {
        Goods[] lines = [Purchase[1] with { Quantity = 2 }];
        return WithVat(new("return", t("grp.purchase"), t("d.return"))
        {
            Facts = [new(t("d.number"), "POV-0004/26"), Issued(), new(t("d.supplierdoc"), "UF-0040"), new(t("d.receivedon"), Written.Date(Today.AddDays(-5)))],
            Parties = [Supplier(), new(t("d.from"), "Magacin 1 (demo)", [t("doc.address")])],
            Sections = [Priced(lines), new TextSection(t("d.reason"), "Napukle noge, utvrđeno pri prijemu robe.")],
            Remark = t("doc.currency"),
            Signatures = [t("d.issuedby"), t("d.carriedby"), t("doc.received")],
        }, lines, "doc.base", "d.returntotal");
    }

    private SampleDocument Costing()
    {
        var lines = Purchase.Zip([(Cost: 2_000m, Margin: 0.40m), (Cost: 300m, Margin: 0.50m)], (g, x) =>
        {
            var full = g.Price + x.Cost;
            var net = full * (1 + x.Margin);
            return (Goods: g, x.Cost, x.Margin, Full: full, Net: net, Retail: net * (1 + VatRate));
        }).ToArray();
        decimal Sum(Func<(Goods Goods, decimal Cost, decimal Margin, decimal Full, decimal Net, decimal Retail), decimal> of) => lines.Sum(l => l.Goods.Quantity * of(l));
        return new("costing", t("grp.purchase"), t("d.costing"), Internal: true)
        {
            Subtitle = "KAL-0052/26, " + Written.Date(Today),
            Facts = [new(t("d.shop"), "Prodavnica 1 (demo)"), new(t("d.supplier"), "Dobavljač A (demo)"), new(t("d.supplierdoc"), "UF-0041"), new(t("d.receivedon"), Written.Date(Today))],
            Sections = [TableSection.Of("", [No, new(t("doc.item")), Quantity, new(t("d.buyprice"), 78, true), new(t("d.extracost"), 64, true), new(t("d.margin"), 52, true), new(t("d.netprice"), 80, true), new(t("doc.vat"), 44, true), new(t("d.retail"), 84, true)],
                lines.Select((l, i) => new[] { $"{i + 1}", $"{l.Goods.Name}\n{l.Goods.Code}, {l.Goods.Unit}", Written.Whole(l.Goods.Quantity), Written.Money(l.Goods.Price), Written.Money(l.Cost), Written.Whole(l.Margin * 100) + "%", Written.Money(l.Net), VatRateText, Written.Money(l.Retail) }))],
            Sums = [new(t("d.buyvalue"), Written.Money(Sum(l => l.Goods.Price))), new(t("d.extratotal"), Written.Money(Sum(l => l.Cost))), new(t("d.marginvalue"), Written.Money(Sum(l => l.Net - l.Full))), new(t("d.netvalue"), Written.Money(Sum(l => l.Net))), new($"{t("doc.vat")} {VatRateText}", Written.Money(Sum(l => l.Retail - l.Net)))],
            Main = new(t("d.retailvalue"), Written.Money(Sum(l => l.Retail))),
            Remark = t("d.rsd"),
            Signatures = [t("d.receivedby"), t("d.calculated"), t("d.approved")],
        };
    }

    // Stock

    private SampleDocument Transfer()
    {
        Goods[] lines = [new("100003", "Klub sto, demo artikal", "Hrast, 110 × 60 cm", "kom", 3, 19_800), new("300020", "Stolica, demo artikal", "Bukva, natur", "kom", 6, 11_340)];
        return new("transfer", t("grp.stock"), t("d.transfer"), Internal: true)
        {
            Subtitle = "IP-0018/26, " + Written.Date(Today),
            Facts = [new(t("d.from"), "Magacin 1 (demo)"), new(t("d.to"), "Prodavnica 1 (demo)"), new(t("d.basis"), "Zahtev prodavnice"), new(t("d.vehicle"), t("d.plate"))],
            Sections = [TableSection.Of("", [No, Code, new(t("doc.item")), Unit, Quantity, new(t("d.pricevat"), 96, true), Value],
                lines.Select((l, i) => new[] { $"{i + 1}", l.Code, l.Title, l.Unit, Written.Whole(l.Quantity), Written.Money(l.Price), Written.Money(l.Value) }))],
            Main = new(t("d.retailvalue"), Written.Money(lines.Sum(l => l.Value))),
            Remark = t("d.withvat"),
            Signatures = [t("d.issuedby"), t("d.carriedby"), t("d.receivedby")],
        };
    }

    private SampleDocument PriceChange()
    {
        (Goods Goods, decimal New)[] lines = [(new("100003", "Klub sto, demo artikal", "", "kom", 4, 19_800), 17_900), (new("200022", "Čiviluk, demo artikal", "", "kom", 6, 9_700), 10_200)];
        return new("pricechange", t("grp.stock"), t("d.pricechange"), Internal: true)
        {
            Subtitle = "NIV-0009/26, " + Written.Date(Today),
            Facts = [new(t("d.shop"), "Prodavnica 1 (demo)"), new(t("d.basis"), "Odluka o cenama (demo)"), new(t("d.validfrom"), Written.Date(Today.AddDays(5)))],
            Sections = [TableSection.Of("", [No, Code, new(t("doc.item")), Quantity, new(t("d.oldprice"), 88, true), new(t("d.newprice"), 88, true), new(t("d.difference"), 84, true), Value],
                lines.Select((l, i) => new[] { $"{i + 1}", l.Goods.Code, l.Goods.Name, Written.Whole(l.Goods.Quantity), Written.Money(l.Goods.Price), Written.Money(l.New), Written.Money(l.New - l.Goods.Price), Written.Money(l.Goods.Quantity * (l.New - l.Goods.Price)) }))],
            Main = new(t("d.valuechange"), Written.Money(lines.Sum(l => l.Goods.Quantity * (l.New - l.Goods.Price)))),
            Remark = t("d.withvat"),
            Signatures = [t("d.made"), t("d.shopmanager"), t("d.approved")],
        };
    }

    private SampleDocument Stocktake()
    {
        (Goods Goods, decimal Counted)[] lines =
        [
            (new("100001", "Trosed, demo artikal", "", "kom", 12, 89_400), 12),
            (new("100003", "Klub sto, demo artikal", "", "kom", 5, 19_800), 4),
            (new("100012", "Ukrasni jastuk, demo artikal", "", "kom", 20, 1_950), 21),
        ];
        return new("stocktake", t("grp.stock"), t("d.stocktake"), Internal: true)
        {
            Subtitle = "POP-0002/26, " + Written.Date(Today),
            Facts = [new(t("d.shop"), "Prodavnica 1 (demo)"), new(t("d.asof"), Written.Date(Today)), new(t("d.basis"), "Rešenje o popisu (demo)")],
            Sections = [TableSection.Of("", [No, Code, new(t("doc.item")), Unit, new(t("d.booked"), 62, true), new(t("d.counted"), 62, true), new(t("d.difference"), 62, true), new(t("d.pricevat"), 88, true), new(t("d.diffvalue"), 96, true)],
                lines.Select((l, i) => new[] { $"{i + 1}", l.Goods.Code, l.Goods.Name, l.Goods.Unit, Written.Whole(l.Goods.Quantity), Written.Whole(l.Counted), Written.Whole(l.Counted - l.Goods.Quantity), Written.Money(l.Goods.Price), Written.Money((l.Counted - l.Goods.Quantity) * l.Goods.Price) })),
                new TextSection(t("d.remarks"), t("d.remarks.text"))],
            Main = new(t("d.netdifference"), Written.Money(lines.Sum(l => (l.Counted - l.Goods.Quantity) * l.Goods.Price))),
            Remark = t("d.stocktake.note"),
            Signatures = [t("d.committeehead"), t("d.member"), t("d.member")],
        };
    }

    // Service and production

    private SampleDocument Complaint() => new("complaint", t("grp.service"), t("d.complaint"))
    {
        Facts = [new(t("d.number"), "REK-0015/26"), new(t("d.receivedon"), Written.Date(Today)), new(t("d.confirmedon"), Written.Date(Today)), new(t("d.replyby"), Written.Date(Today.AddDays(8))), new(t("d.solveby"), Written.Date(Today.AddDays(30)))],
        Parties = [new(t("d.applicant"), "Kupac D (demo)", [t("d.contact")]), new(t("d.goods"), "Trosed, demo artikal", ["100001, D-0035", t("d.proof")])],
        Sections =
        [
            new TextSection(t("d.defect"), "Popustio šav na levom naslonu. Uz prijavu su priložene dve fotografije."),
            new TextSection(t("d.request"), "Popravka"),
            new TextSection(t("d.decision"), t("d.decision.text")),
            new TextSection(t("d.answer"), t("d.answer.text")),
            new TextSection(t("d.solution"), t("d.solution.text")),
        ],
        Remark = t("d.complaint.note"),
        Signatures = [t("d.receivedcomplaint"), t("d.applicant")],
    };

    private SampleDocument ServiceOrder()
    {
        Goods[] lines = [new("800001", "Konac za tapaciranje, demo", "", "kom", 1, 400), new("900010", "Rad tapetara", "", "sat", 2, 1_500)];
        return new("service", t("grp.service"), t("d.service"), Internal: true)
        {
            Subtitle = "SRV-0021/26, " + Written.Date(Today),
            Facts = [new(t("d.basis"), "REK-0015/26"), new(t("doc.buyer"), "Kupac D (demo)"), new(t("d.worker"), "Majstor 1 (demo)"), new(t("d.deadline"), Written.Date(Today.AddDays(14)))],
            Sections =
            [
                new TextSection(t("d.goods"), "Trosed, demo artikal, 100001"),
                new TextSection(t("d.job"), "Ponovo prošiti šav na levom naslonu i proveriti ostale šavove."),
                TableSection.Of(t("d.partswork"), [No, Code, new(t("doc.item")), Unit, Quantity, Price, Value],
                    lines.Select((l, i) => new[] { $"{i + 1}", l.Code, l.Title, l.Unit, Written.Whole(l.Quantity), Written.Money(l.Price), Written.Money(l.Value) })),
            ],
            Notes = [new(t("d.charged"), "Bez naplate, reklamacija")],
            Main = new(t("d.cost"), Written.Money(lines.Sum(l => l.Value))),
            Signatures = [t("d.opened"), t("d.worker"), t("d.customerconfirms")],
        };
    }

    private SampleDocument ProductionOrder()
    {
        const decimal pieces = 5;
        (string Code, string Name, string Unit, decimal Each)[] parts = [("700001", "Štof siva 05, demo", "m", 8), ("700002", "Sunđer, demo", "m²", 6), ("700003", "Ram trosed, demo", "kom", 1), ("700004", "Noga bukva, demo", "kom", 4)];
        return new("production", t("grp.service"), t("d.production"), Internal: true)
        {
            Subtitle = "RN-0033/26, " + Written.Date(Today.AddDays(-8)),
            Facts = [new(t("d.product"), "Trosed, demo artikal"), new(t("d.quantity"), Written.Whole(pieces) + " kom"), new(t("d.basis"), "D-0090 i zaliha"), new(t("d.deadline"), Written.Date(Today.AddDays(6)))],
            Sections =
            [
                TableSection.Of(t("d.material"), [No, Code, new(t("doc.item")), Unit, new(t("d.perpiece"), 90, true), new(t("d.needed"), 90, true), new(t("d.issued"), 90, true)],
                    parts.Select((p, i) => new[] { $"{i + 1}", p.Code, p.Name, p.Unit, Written.Whole(p.Each), Written.Whole(p.Each * pieces), "" })),
                TableSection.Of(t("d.operations"), [No, new(t("d.operation")), new(t("d.worker"), 170), new(t("d.startend"), 150), new(t("d.quantity"), 80, true)],
                    [["1", "Krojenje", "", "", ""], ["2", "Šivenje", "", "", ""], ["3", "Tapaciranje", "", "", ""], ["4", "Kontrola i pakovanje", "", "", ""]]),
            ],
            Signatures = [t("d.opened"), t("d.foreman"), t("d.control")],
        };
    }

    private SampleDocument ProductionReceipt()
    {
        Goods[] lines = [new("100001", "Trosed, demo artikal", "Štof siva 05, noge bukva", "kom", 5, 48_000)];
        return new("finished", t("grp.service"), t("d.finished"), Internal: true)
        {
            Subtitle = "PRP-0027/26, " + Written.Date(Today),
            Facts = [new(t("d.basis"), "RN-0033/26"), new(t("d.from"), "Proizvodnja (demo)"), new(t("d.to"), "Magacin 1 (demo)")],
            Sections = [TableSection.Of("", [No, Code, new(t("doc.item")), Unit, Quantity, new(t("d.costprice"), 96, true), Value],
                lines.Select((l, i) => new[] { $"{i + 1}", l.Code, l.Title, l.Unit, Written.Whole(l.Quantity), Written.Money(l.Price), Written.Money(l.Value) }))],
            Main = new(t("d.costvalue"), Written.Money(lines.Sum(l => l.Value))),
            Remark = t("d.rsd"),
            Signatures = [t("d.handedover"), t("d.control"), t("d.receivedby")],
        };
    }

    // Finance

    private static readonly (string Number, DateOnly Date, DateOnly Due, decimal Amount, decimal Paid)[] Open =
        [("DEMO-0081/26", new(2026, 10, 14), new(2026, 10, 29), 181_920, 100_000), ("DEMO-0094/26", new(2026, 11, 5), new(2026, 11, 20), 64_800, 0)];

    private SampleDocument OpenItems()
    {
        var left = Open.Sum(o => o.Amount - o.Paid);
        return new("openitems", t("grp.finance"), t("d.openitems"))
        {
            Facts = [new(t("d.number"), "IOS-0011/26"), Issued(), new(t("d.asof"), "30.11.2026."), new(t("d.balance"), t("d.ourfavor"))],
            Parties = [new(t("d.debtor"), "Primer d.o.o.", [t("doc.address"), t("doc.numbers")])],
            Sections =
            [
                TableSection.Of("", [new(t("d.document")), new(t("d.date"), 90), new(t("doc.due"), 100), new(t("doc.value"), 106, true), new(t("d.settled"), 106, true), new(t("d.open"), 106, true)],
                    Open.Select(o => new[] { o.Number, Written.Date(o.Date), Written.Date(o.Due), Written.Money(o.Amount), Written.Money(o.Paid), Written.Money(o.Amount - o.Paid) }),
                    [t("rep.total"), "", "", Written.Money(Open.Sum(o => o.Amount)), Written.Money(Open.Sum(o => o.Paid)), Written.Money(left)]),
                new TextSection(t("d.confirm"), t("d.confirm.text")),
                new TextSection(t("d.dispute"), t("d.dispute.text")),
            ],
            Main = new(t("d.openrsd"), Written.Money(left)),
            Signatures = [t("d.creditor"), t("d.debtor")],
        };
    }

    private SampleDocument Offset()
    {
        const decimal amount = 120_000;
        var rest = amount;
        var ours = Open.Select(o =>
        {
            var used = Math.Min(rest, o.Amount - o.Paid);
            rest -= used;
            return (o.Number, o.Date, Left: o.Amount - o.Paid, Used: used);
        }).ToArray();
        Column[] columns = [new(t("d.document")), new(t("d.date"), 100), new(t("d.open"), 120, true), new(t("d.offsetamount"), 120, true)];
        return new("offset", t("grp.finance"), t("d.offset"))
        {
            Facts = [new(t("d.number"), "KOM-0006/26"), Issued(), new(t("d.asof"), Written.Date(Today))],
            Parties = [new(t("d.otherside"), "Primer d.o.o.", [t("doc.address"), t("doc.numbers")])],
            Sections =
            [
                TableSection.Of(t("d.ourclaims"), columns, ours.Select(o => new[] { o.Number, Written.Date(o.Date), Written.Money(o.Left), Written.Money(o.Used) }), [t("rep.total"), "", Written.Money(ours.Sum(o => o.Left)), Written.Money(ours.Sum(o => o.Used))]),
                TableSection.Of(t("d.ourdebts"), columns, [["UF-0022", "12.11.2026.", Written.Money(amount), Written.Money(amount)]], [t("rep.total"), "", Written.Money(amount), Written.Money(amount)]),
                new TextSection(t("d.statement"), t("d.offset.text")),
            ],
            Main = new(t("d.offsetrsd"), Written.Money(amount)),
            Signatures = [t("d.forus"), t("d.forthem")],
        };
    }

    private SampleDocument Assignment() => new("assignment", t("grp.finance"), t("d.assignment"))
    {
        Facts = [new(t("d.number"), "CES-0002/26"), Issued()],
        Parties = [new(t("d.assignee"), "Primer d.o.o.", [t("doc.address"), t("doc.numbers")]), new(t("d.debtor"), "Dužnik (demo)", [t("doc.address"), t("doc.numbers")])],
        Sections =
        [
            TableSection.Of(t("d.assigned"), [new(t("d.document")), new(t("d.date"), 100), new(t("doc.due"), 100), new(t("doc.value"), 120, true)], [["DEMO-0077/26", "02.10.2026.", "17.10.2026.", Written.Money(90_000)]]),
            new TextSection(t("d.statement"), t("d.assignment.text")),
        ],
        Main = new(t("d.assignedrsd"), Written.Money(90_000)),
        Signatures = [t("d.assignor"), t("d.assignee"), t("d.debtornotified")],
    };

    private SampleDocument Posting()
    {
        var net = Order.Sum(l => l.Value);
        (string Account, string Text, decimal Debit, decimal Credit)[] lines = [("204", "Kupci u zemlji, Primer d.o.o.", net * (1 + VatRate), 0), ("614", "Prihodi od prodaje", 0, net), ("470", "Obaveze za PDV", 0, net * VatRate)];
        return new("posting", t("grp.finance"), t("d.posting"), Internal: true)
        {
            Subtitle = "FN-0210/26, " + Written.Date(Today),
            Facts = [new(t("d.basis"), "DEMO-0120/26"), new(t("d.postingdate"), Written.Date(Today)), new(t("d.unit"), "Prodavnica 1 (demo)")],
            Sections = [TableSection.Of("", [No, new(t("d.account"), 80), new(t("d.description")), new(t("d.document"), 120), new(t("d.debit"), 110, true), new(t("d.creditside"), 110, true)],
                lines.Select((l, i) => new[] { $"{i + 1}", l.Account, l.Text, "DEMO-0120/26", l.Debit == 0 ? "" : Written.Money(l.Debit), l.Credit == 0 ? "" : Written.Money(l.Credit) }),
                ["", "", t("rep.total"), "", Written.Money(lines.Sum(l => l.Debit)), Written.Money(lines.Sum(l => l.Credit))])],
            Remark = t("d.rsd"),
            Signatures = [t("d.made"), t("d.checked"), t("d.posted")],
        };
    }

    private SampleDocument Cash()
    {
        (string Text, string Document, decimal Amount)[] lines = [("Gorivo za dostavno vozilo", "Račun 118 (demo)", 6_500), ("Kancelarijski materijal", "Račun 74 (demo)", 2_150)];
        return new("cash", t("grp.finance"), t("d.cash"), Internal: true)
        {
            Subtitle = "BL-0064/26, " + Written.Date(Today),
            Facts = [new(t("d.cashdesk"), "Glavna blagajna (demo)"), new(t("d.paidto"), "Zaposleni 1 (demo)"), new(t("d.basis"), "Zahtev za isplatu")],
            Sections = [TableSection.Of("", [No, new(t("d.purpose")), new(t("d.document"), 180), Value], lines.Select((l, i) => new[] { $"{i + 1}", l.Text, l.Document, Written.Money(l.Amount) }))],
            Notes = [new(t("d.inwords"), t("d.words"))],
            Main = new(t("d.payout"), Written.Money(lines.Sum(l => l.Amount))),
            Signatures = [t("d.approved"), t("d.cashier"), t("d.moneyreceived")],
        };
    }

    private SampleDocument Travel()
    {
        (string Text, string Document, decimal Amount)[] costs = [("Smeštaj", "Račun 12 (demo)", 7_800), ("Putarina", "Potvrde (demo)", 1_640), ("Dnevnica", "Obračun (demo)", 3_000)];
        const decimal paid = 10_000;
        var total = costs.Sum(c => c.Amount);
        return new("travel", t("grp.finance"), t("d.travel"), Internal: true)
        {
            Subtitle = "PN-0019/26, " + Written.Date(Today.AddDays(-5)),
            Facts =
            [
                new(t("d.traveller"), "Zaposleni 1 (demo)"), new(t("d.destination"), "[Mesto]"), new(t("d.vehicle"), t("d.plate")), new(t("d.duration"), "2 dana"),
                new(t("d.departure"), "21.12.2026. 07:00"), new(t("d.arrival"), "22.12.2026. 18:00"), new(t("d.settledon"), Written.Date(Today)),
            ],
            Sections =
            [
                new TextSection(t("d.task"), "Obilazak dobavljača i preuzimanje uzoraka."),
                TableSection.Of(t("d.costs"), [No, new(t("d.description")), new(t("d.document"), 180), Value], costs.Select((c, i) => new[] { $"{i + 1}", c.Text, c.Document, Written.Money(c.Amount) })),
            ],
            Sums = [new(t("d.costtotal"), Written.Money(total)), new(t("d.advancepaid"), Written.Money(paid))],
            Main = new(t("d.topay"), Written.Money(total - paid)),
            Signatures = [t("d.approved"), t("d.traveller"), t("d.calculated")],
        };
    }

    // Shared parts

    private Column No => new(t("doc.no"), 34);
    private Column Code => new(t("doc.code"), 78);
    private Column Unit => new(t("doc.unit"), 44);
    private Column Quantity => new(t("doc.qty"), 50, true);
    private Column Price => new(t("doc.price"), 96, true);
    private Column Value => new(t("doc.value"), 104, true);

    private Fact Issued(DateOnly? day = null) => new(t("doc.issued"), $"{Written.Date(day ?? Today)} Mesto");
    private Party Buyer() => new(t("doc.buyer"), "Primer d.o.o.", [t("doc.address"), t("doc.numbers")]);
    private Party Delivery() => new(t("doc.delivery"), "Primer d.o.o.", [t("doc.address")]);
    private Party Supplier() => new(t("d.supplier"), "Dobavljač A (demo)", [t("doc.address"), t("doc.numbers")]);

    private TableSection Priced(Goods[] lines) => TableSection.Of("", [No, Code, new(t("doc.item")), Unit, Quantity, Price, new(t("doc.vat"), 54, true), Value],
        lines.Select((l, i) => new[] { $"{i + 1}", l.Code, l.Title, l.Unit, Written.Whole(l.Quantity), Written.Money(l.Price), VatRateText, Written.Money(l.Value) }));

    private SampleDocument WithVat(SampleDocument document, Goods[] lines, string baseLabel, string totalLabel)
    {
        var net = lines.Sum(l => l.Value);
        var vat = Math.Round(net * VatRate, 2, MidpointRounding.AwayFromZero);
        return document with { Sums = [new(t(baseLabel), Written.Money(net)), new($"{t("doc.vat")} {VatRateText}", Written.Money(vat))], Main = new(t(totalLabel), Written.Money(net + vat)) };
    }
}
