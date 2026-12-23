namespace NexORIS.Desktop;

/// <summary>Kinds whose content is set mostly by regulations: fiscal and electronic documents, travel, payroll, fixed assets and statutory books. Rates and allowances are those read on 2026-12-23 and belong to the samples only.</summary>
internal sealed partial class SampleDocuments
{
    private const decimal ReducedVatRate = 0.10m;
    private static readonly DateOnly YearEnd = new(2026, 12, 31);

    private static decimal Round(decimal value) => Math.Round(value, 2, MidpointRounding.AwayFromZero);
    private static string Amount(decimal value) => value == 0 ? "" : Written.Money(value);
    private static string Percent(decimal rate) => (rate * 100).ToString("0.##", System.Globalization.CultureInfo.GetCultureInfo("sr-Latn-RS")) + "%";

    // Fiscal and electronic documents

    /// <summary>A training receipt: the fiscal processor itself marks it as not fiscal.</summary>
    private static readonly (string Name, decimal Quantity, decimal Price)[] Till = [("Ципеларник са огледалом (демо)", 1, 9_700), ("Украсни јастук (демо)", 2, 1_950)];
    private static readonly decimal TillTotal = Till.Sum(l => l.Quantity * l.Price);
    private static readonly decimal TillVat = Round(TillTotal * VatRate / (1 + VatRate));

    private SampleDocument FiscalReceipt()
    {
        const int width = 40;
        static string Line(char c) => new(c, width);
        static string Middle(string text, char c) => text.PadLeft((width + text.Length) / 2, c).PadRight(width, c);
        static string Pair(string left, string right) => left + right.PadLeft(width - left.Length);
        string[] top =
        [
            Middle(" ОВО НИЈЕ ФИСКАЛНИ РАЧУН ", '='),
            Middle("[ПИБ]", ' '), Middle("[Назив фирме]", ' '), Middle("[Пословни простор]", ' '), Middle("[Адреса]", ' '), Middle("[Општина]", ' '),
            Pair("Касир:", "Продавац 2 (демо)"), Pair("ЕСИР број:", "[број]/[верзија]"),
            Middle(" ОБУКА ПРОДАЈА ", '-'),
            "Артикли", Line('='), Pair("Назив   Цена         Кол.", "Укупно"),
            .. Till.SelectMany(l => new[] { l.Name + " /ком (Ђ)", Pair("     " + Written.Money(l.Price).PadLeft(10) + Written.Whole(l.Quantity).PadLeft(9), Written.Money(l.Quantity * l.Price)) }),
            Line('-'), Pair("Укупан износ:", Written.Money(TillTotal)), Pair("Платна картица:", Written.Money(TillTotal)), Pair("Уплаћено:", Written.Money(TillTotal)), Pair("Повраћај:", Written.Money(0)), Line('='),
        ];
        string[] rest =
        [
            Line('='),
            Pair("Ознака    Име       Стопа", "Порез"), Pair("Ђ         ПДВ      " + Written.Money(VatRate * 100) + "%", Written.Money(TillVat)),
            Line('-'), Pair("Укупан износ пореза:", Written.Money(TillVat)), Line('='),
            Pair("ПФР време:", Written.Date(Today) + " 11:42:07"), Pair("ПФР број рачуна:", "[додељује ПФР]"), Pair("Бројач рачуна:", "[додељује ПФР]"), Line('='),
        ];
        return new("receipt", t("grp.fiscal"), t("d.receipt"), Internal: true)
        {
            Subtitle = t("d.receipt.sub"),
            Sections = [new SlipSection(string.Join('\n', top), "ОВО НИЈЕ\nФИСКАЛНИ РАЧУН", string.Join('\n', rest), "QR код даје ПФР", Middle(" ОВО НИЈЕ ФИСКАЛНИ РАЧУН ", '=')), new TextSection(t("d.note"), t("d.receipt.note"))],
        };
    }

    private SampleDocument ElectronicInvoice() => WithVat(new("einvoice", t("grp.fiscal"), t("d.einvoice"))
    {
        Facts =
        [
            new(t("doc.number"), "DEMO-0120/26"), Issued(), new(t("doc.supplied"), Written.Date(Today)), new(t("doc.due"), Written.Date(Today.AddDays(15))),
            new(t("d.sefid"), t("d.bysef")), new(t("d.sefstatus"), t("d.sent")), new(t("d.sefsent"), Written.Date(Today) + " 12:10"), new(t("d.doctype"), "380, " + t("doc.title")),
        ],
        Parties = [Buyer(), Delivery()],
        Sections =
        [
            Priced(Order),
            TableSection.Of(t("d.vatrecap"), [new(t("d.category")), new(t("doc.vat"), 80, true), new(t("doc.base"), 130, true), new(t("d.vatamount"), 130, true)],
                [["S, " + t("d.standardrate"), VatRateText, Written.Money(Order.Sum(l => l.Value)), Written.Money(Round(Order.Sum(l => l.Value) * VatRate))]]),
        ],
        Notes = [new(t("doc.pay"), t("doc.account")), new(t("doc.reference"), "DEMO-0120/26")],
        Remark = t("d.einvoice.note"),
    }, Order, "doc.base", "doc.total");

    private SampleDocument ElectronicDispatch()
    {
        var paper = Dispatch();
        return paper with
        {
            Id = "edispatch",
            Group = t("grp.fiscal"),
            Title = t("d.edispatch"),
            Facts = [.. paper.Facts, new(t("d.systemid"), t("d.bysystem")), new(t("d.sefstatus"), t("d.sent")), new(t("d.sefsent"), Written.Date(Today) + " 08:40"), new(t("d.verification"), t("d.qrbysystem"))],
            Remark = t("d.edispatch.note"),
            Signatures = [t("d.issuedby"), t("d.carriedby")],
        };
    }

    // Business travel

    private const decimal PerDiem = 3_471, TravelAdvance = 10_000;
    private static readonly DateTime Leaving = new(2026, 12, 21, 7, 0, 0), Back = new(2026, 12, 22, 18, 0, 0);

    /// <summary>A full day for each 24 hours; of the rest, more than 12 hours is a full one and 8 to 12 hours a half.</summary>
    private static decimal PerDiems(TimeSpan trip)
    {
        var rest = trip - TimeSpan.FromDays(trip.Days);
        return trip.Days + (rest.TotalHours > 12 ? 1 : rest.TotalHours >= 8 ? 0.5m : 0);
    }

    private static string Moment(DateTime value) => $"{Written.Date(DateOnly.FromDateTime(value))} {value:HH\\:mm}";

    private SampleDocument TravelOrder() => new("travel", t("grp.travel"), t("d.travel"), Internal: true)
    {
        Subtitle = "PN-0019/26, " + Written.Date(Today.AddDays(-5)),
        Facts =
        [
            new(t("d.traveller"), "Zaposleni 1 (demo)"), new(t("d.jobtitle"), "Nabavka (demo)"), new(t("d.unit"), "Prodavnica 1 (demo)"), new(t("d.destination"), "[Mesto]"),
            new(t("d.departure"), Moment(Leaving)), new(t("d.returnplan"), Moment(Back)), new(t("d.transport"), "Službeno vozilo"), new(t("d.registration"), t("d.registration.text")),
        ],
        Sections =
        [
            new TextSection(t("d.task"), "Obilazak dobavljača i preuzimanje uzoraka."),
            new TextSection(t("d.route"), "[Mesto polaska] – [Mesto] – [Mesto polaska]"),
            TableSection.Of(t("d.approvedcosts"), [new(t("d.description")), new(t("d.condition"), 300)],
                [["Dnevnica", $"{Written.Money(PerDiem)} RSD za ceo dan"], ["Smeštaj", "Prema računu"], ["Prevoz i putarina", "Prema računu"]]),
        ],
        Main = new(t("d.advancetopay"), Written.Money(TravelAdvance)),
        Remark = t("d.travel.note"),
        Signatures = [t("d.proposed"), t("d.approved"), t("d.traveller")],
    };

    private SampleDocument TravelCosts()
    {
        var days = PerDiems(Back - Leaving);
        (string Text, string Document, decimal Amount)[] costs = [("Smeštaj", "Račun 12 (demo)", 7_800), ("Putarina", "Potvrde (demo)", 1_640)];
        var perDiem = Round(days * PerDiem);
        var total = perDiem + costs.Sum(c => c.Amount);
        return new("travelcosts", t("grp.travel"), t("d.travelcosts"), Internal: true)
        {
            Subtitle = "PN-0019/26, " + Written.Date(Today),
            Facts = [new(t("d.traveller"), "Zaposleni 1 (demo)"), new(t("d.departure"), Moment(Leaving)), new(t("d.arrival"), Moment(Back)), new(t("d.hours"), Written.Whole((decimal)(Back - Leaving).TotalHours))],
            Sections =
            [
                TableSection.Of(t("d.perdiem"), [new(t("d.description")), new(t("d.hours"), 80, true), new(t("d.perdiemcount"), 100, true), new(t("d.perdiemrate"), 110, true), Value],
                    [["U zemlji", Written.Whole((decimal)(Back - Leaving).TotalHours), days.ToString("0.0", System.Globalization.CultureInfo.GetCultureInfo("sr-Latn-RS")), Written.Money(PerDiem), Written.Money(perDiem)]]),
                TableSection.Of(t("d.costs"), [No, new(t("d.description")), new(t("d.document"), 180), Value], costs.Select((c, i) => new[] { $"{i + 1}", c.Text, c.Document, Written.Money(c.Amount) })),
                new TextSection(t("d.tripreport"), "Pregledani uzorci štofova. Dogovorena isporuka za januar."),
            ],
            Sums = [new(t("d.costtotal"), Written.Money(total)), new(t("d.advancepaid"), Written.Money(TravelAdvance))],
            Main = new(t("d.topay"), Written.Money(total - TravelAdvance)),
            Remark = t("d.travelcosts.note"),
            Signatures = [t("d.traveller"), t("d.calculated"), t("d.approved")],
        };
    }

    private SampleDocument VehicleOrder()
    {
        (string Day, string Route, string From, string To, int Start, int End)[] drives =
            [("21.12.", "[Mesto polaska] – [Mesto]", "07:00", "10:30", 84_210, 84_452), ("22.12.", "[Mesto] – [Mesto polaska]", "14:20", "18:00", 84_452, 84_697)];
        return new("vehicle", t("grp.travel"), t("d.vehicleorder"), Internal: true)
        {
            Subtitle = "PNV-0044/26, " + Written.Date(Today.AddDays(-2)),
            Facts =
            [
                new(t("d.registration"), t("d.registration.text")), new(t("d.makemodel"), "Kombi (demo)"), new(t("d.driver"), "Zaposleni 1 (demo)"), new(t("d.basis"), "PN-0019/26"),
                new(t("d.kmstart"), Written.Whole(drives[0].Start)), new(t("d.kmend"), Written.Whole(drives[^1].End)), new(t("d.fuel"), "38 l, račun 311 (demo)"), new(t("d.issueplace"), "[Mesto]"),
            ],
            Sections =
            [
                TableSection.Of(t("d.drives"), [new(t("d.date"), 60), new(t("d.route")), new(t("d.departure"), 70), new(t("d.arrived"), 70), new(t("d.kmstart"), 80, true), new(t("d.kmend"), 80, true), new("km", 60, true)],
                    drives.Select(d => new[] { d.Day, d.Route, d.From, d.To, Written.Whole(d.Start), Written.Whole(d.End), Written.Whole(d.End - d.Start) }),
                    ["", t("rep.total"), "", "", "", "", Written.Whole(drives.Sum(d => d.End - d.Start))]),
                new TextSection(t("d.stops"), "Bez zadržavanja i kvarova."),
                new TextSection(t("d.checkbefore"), t("d.checkbefore.text")),
            ],
            Signatures = [t("d.orderissued"), t("d.vehicletaken")],
        };
    }

    // Payroll

    private const decimal TaxFree = 34_221, TaxRate = 0.10m, Pension = 0.14m, Health = 0.0515m, Unemployment = 0.0075m, EmployerPension = 0.10m;

    private sealed record Pay(string Who, decimal Hours, decimal Gross, decimal Deduction)
    {
        public decimal ForPension => Round(Gross * Pension);
        public decimal ForHealth => Round(Gross * Health);
        public decimal ForUnemployment => Round(Gross * Unemployment);
        public decimal Taxable => Gross - TaxFree;
        public decimal Tax => Round(Taxable * TaxRate);
        public decimal Net => Gross - ForPension - ForHealth - ForUnemployment - Tax;
        public decimal Payout => Net - Deduction;
        public decimal ForEmployerPension => Round(Gross * EmployerPension);
        public decimal Employer => ForEmployerPension + ForHealth;
    }

    private static readonly (string Text, decimal Hours, decimal Amount)[] Earned =
    [
        ("Redovan rad", 144, 86_400), ("Državni praznik", 8, 4_800), ("Godišnji odmor", 16, 9_600),
        ("Minuli rad, 5 godina, 2%", 0, 1_728), ("Topli obrok", 0, 9_000), ("Regres", 0, 4_000),
    ];
    private static readonly Pay[] Staff = [new("Zaposleni 1 (demo)", Earned.Sum(e => e.Hours), Earned.Sum(e => e.Amount), 5_000), new("Zaposleni 2 (demo)", 168, 98_400, 0), new("Zaposleni 3 (demo)", 168, 142_600, 12_000)];

    private SampleDocument Payslip()
    {
        var pay = Staff[0];
        string[] Levy(string name, decimal basis, decimal rate, decimal amount) => [name, Written.Money(basis), Percent(rate), Written.Money(amount)];
        Column[] levies = [new(t("d.description")), new(t("doc.base"), 120, true), new(t("d.rate"), 80, true), Value];
        return new("payslip", t("grp.payroll"), t("d.payslip"), Internal: true)
        {
            Subtitle = t("d.finalpay") + ", 11/2026. " + t("d.paydue") + ": 10.12.2026.",
            Facts = [new(t("d.employee"), pay.Who), new(t("d.personal"), t("d.personal.text")), new(t("d.bankaccount"), t("doc.account")), new(t("d.employeraccount"), t("doc.account"))],
            Sections =
            [
                TableSection.Of(t("d.earnings"), [new(t("d.description")), new(t("d.hours"), 80, true), Value], Earned.Select(e => new[] { e.Text, e.Hours == 0 ? "" : Written.Whole(e.Hours), Written.Money(e.Amount) }), [t("d.gross"), Written.Whole(pay.Hours), Written.Money(pay.Gross)]),
                TableSection.Of(t("d.fromgross"), levies,
                    [Levy(t("d.pension"), pay.Gross, Pension, pay.ForPension), Levy(t("d.health"), pay.Gross, Health, pay.ForHealth), Levy(t("d.unemployment"), pay.Gross, Unemployment, pay.ForUnemployment), Levy($"{t("d.tax")}\n{t("d.taxfree")} {Written.Money(TaxFree)}", pay.Taxable, TaxRate, pay.Tax)]),
                TableSection.Of(t("d.ongross"), levies, [Levy(t("d.pension"), pay.Gross, EmployerPension, pay.ForEmployerPension), Levy(t("d.health"), pay.Gross, Health, pay.ForHealth)]),
            ],
            Sums = [new(t("d.net"), Written.Money(pay.Net)), new(t("d.deductionloan"), Written.Money(pay.Deduction))],
            Main = new(t("d.payout"), Written.Money(pay.Payout)),
            Remark = t("d.payslip.note"),
        };
    }

    private SampleDocument Payroll()
    {
        string[] Row(string first, IEnumerable<Pay> pays) => [first, .. new Func<Pay, decimal>[] { p => p.Gross, p => p.ForPension, p => p.ForHealth, p => p.ForUnemployment, p => p.Tax, p => p.Net, p => p.Deduction, p => p.Payout, p => p.Employer }.Select(of => Written.Money(pays.Sum(of)))];
        string[] heads = [t("d.grossshort"), t("d.pension"), t("d.health"), t("d.unemployment"), t("d.tax"), t("d.net"), t("d.deductions"), t("d.payout"), t("d.employercost")];
        return new("payroll", t("grp.payroll"), t("d.payroll"), Internal: true, Wide: true)
        {
            Subtitle = t("d.finalpay") + ", 11/2026",
            Facts = [new(t("d.paydue"), "10.12.2026."), new(t("d.staffcount"), Written.Whole(Staff.Length)), new(t("d.hours"), Written.Whole(Staff.Sum(p => p.Hours))), new(t("d.unit"), "Prodavnica 1 (demo)")],
            Sections = [TableSection.Of("", [new(t("d.employee")), .. heads.Select(h => new Column(h, 93, true))], Staff.Select(p => Row(p.Who, [p])), Row(t("rep.total"), Staff), wide: true)],
            Sums = [new(t("d.gross"), Written.Money(Staff.Sum(p => p.Gross))), new(t("d.employercost"), Written.Money(Staff.Sum(p => p.Employer)))],
            Main = new(t("d.totalcost"), Written.Money(Staff.Sum(p => p.Gross + p.Employer))),
            Remark = t("d.rsd"),
            Signatures = [t("d.calculated"), t("d.checked"), t("d.approved")],
        };
    }

    // Fixed assets

    /// <summary>Equal yearly amounts, from the month after the asset is put into use.</summary>
    private sealed record Asset(string Number, string Name, DateOnly InUse, decimal Cost, decimal Rate)
    {
        private decimal Until(DateOnly day) => Math.Min(Cost, Round(Cost * Rate * Math.Max(0, (day.Year - InUse.Year) * 12 + day.Month - InUse.Month) / 12));
        public decimal Before(int year) => Until(new(year - 1, 12, 31));
        public decimal In(int year) => Until(new(year, 12, 31)) - Before(year);
        public decimal Left(int year) => Cost - Until(new(year, 12, 31));
        public int Months(int year) => InUse.Year < year ? 12 : 12 - InUse.Month;
    }

    private static readonly Asset[] Assets =
    [
        new("OS-0014", "Viljuškar (demo)", new(2026, 3, 15), 1_200_000, 0.20m),
        new("OS-0009", "Dostavno vozilo (demo)", new(2024, 6, 10), 3_600_000, 0.20m),
        new("OS-0003", "Mašina za šivenje (demo)", new(2022, 6, 1), 240_000, 0.20m),
    ];

    private SampleDocument AssetInUse()
    {
        var asset = Assets[0];
        (string Text, string Document, decimal Amount)[] parts = [("Nabavna cena", "Račun 208 (demo)", 1_150_000), ("Prevoz i puštanje u rad", "Račun 41 (demo)", 50_000)];
        return new("assetinuse", t("grp.assets"), t("d.assetinuse"), Internal: true)
        {
            Subtitle = "OSU-0002/26, " + Written.Date(asset.InUse),
            Facts =
            [
                new(t("d.assetnumber"), asset.Number), new(t("d.asset"), asset.Name), new(t("d.serial"), "[Serijski broj]"), new(t("d.inuse"), Written.Date(asset.InUse)),
                new(t("d.location"), "Magacin 1 (demo)"), new(t("d.responsible"), "Zaposleni 2 (demo)"), new(t("d.usefullife"), Written.Whole(1 / asset.Rate) + " godina"), new(t("d.rate"), Percent(asset.Rate)),
            ],
            Sections =
            [
                TableSection.Of(t("d.costparts"), [No, new(t("d.description")), new(t("d.document"), 180), Value], parts.Select((p, i) => new[] { $"{i + 1}", p.Text, p.Document, Written.Money(p.Amount) })),
                new TextSection(t("d.finding"), "Sredstvo je pregledano, ispravno je i spremno za upotrebu."),
            ],
            Main = new(t("d.cost0"), Written.Money(parts.Sum(p => p.Amount))),
            Remark = t("d.asset.note"),
            Signatures = [t("d.committeehead"), t("d.member"), t("d.responsible")],
        };
    }

    private SampleDocument AssetCard()
    {
        var asset = Assets[1];
        var years = Enumerable.Range(asset.InUse.Year, YearEnd.Year - asset.InUse.Year + 1);
        return new("assetcard", t("grp.assets"), t("d.assetcard"), Internal: true)
        {
            Subtitle = asset.Number + ", " + Written.Date(YearEnd),
            Facts =
            [
                new(t("d.asset"), asset.Name), new(t("d.serial"), "[Broj šasije]"), new(t("d.inuse"), Written.Date(asset.InUse)), new(t("d.rate"), Percent(asset.Rate)),
                new(t("d.location"), "Prodavnica 1 (demo)"), new(t("d.responsible"), "Zaposleni 1 (demo)"), new(t("d.method"), "Proporcionalni"), new(t("d.supplier"), "Dobavljač B (demo)"),
            ],
            Sections =
            [
                TableSection.Of(t("d.changes"), [new(t("d.date"), 84), new(t("d.description")), new(t("d.cost0"), 104, true), new(t("d.depreciation"), 104, true), new(t("d.accumulated"), 104, true), new(t("d.bookvalue"), 104, true)],
                    [[Written.Date(asset.InUse), "Stavljanje u upotrebu", Written.Money(asset.Cost), "", "", Written.Money(asset.Cost)],
                        .. years.Select(y => new[] { $"31.12.{y}.", "Amortizacija", "", Written.Money(asset.In(y)), Written.Money(asset.Before(y) + asset.In(y)), Written.Money(asset.Left(y)) })]),
            ],
            Main = new(t("d.bookvalue"), Written.Money(asset.Left(YearEnd.Year))),
            Remark = t("d.rsd"),
        };
    }

    private SampleDocument Depreciation()
    {
        var year = YearEnd.Year;
        string[] Amounts(IEnumerable<Asset> assets) => [Written.Money(assets.Sum(a => a.Before(year))), Written.Money(assets.Sum(a => a.In(year))), Written.Money(assets.Sum(a => a.Before(year) + a.In(year))), Written.Money(assets.Sum(a => a.Left(year)))];
        return new("depreciation", t("grp.assets"), t("d.depreciationrun"), Internal: true, Wide: true)
        {
            Subtitle = "AM-2026, " + Written.Date(YearEnd),
            Facts = [new(t("d.period"), "01.01.2026. do 31.12.2026."), new(t("d.method"), "Proporcionalni"), new(t("d.startsfrom"), t("d.nextmonth")), new(t("d.purpose"), t("d.accounting"))],
            Sections =
            [
                TableSection.Of("", [new(t("d.assetnumber"), 78), new(t("d.asset")), new(t("d.inuse"), 92), new(t("d.cost0"), 110, true), new(t("d.rate"), 56, true), new(t("d.months"), 60, true), new(t("d.beforeyear"), 110, true), new(t("d.thisyear"), 110, true), new(t("d.accumulated"), 110, true), new(t("d.bookvalue"), 110, true)],
                    Assets.Select(a => new[] { a.Number, a.Name, Written.Date(a.InUse), Written.Money(a.Cost), Percent(a.Rate), $"{a.Months(year)}" }.Concat(Amounts([a])).ToArray()),
                    ["", t("rep.total"), "", Written.Money(Assets.Sum(a => a.Cost)), "", "", .. Amounts(Assets)], wide: true),
            ],
            Main = new(t("d.thisyear"), Written.Money(Assets.Sum(a => a.In(year)))),
            Remark = t("d.depreciation.note"),
            Signatures = [t("d.calculated"), t("d.checked"), t("d.approved")],
        };
    }

    private SampleDocument AssetWriteOff()
    {
        var asset = Assets[2];
        return new("assetwriteoff", t("grp.assets"), t("d.assetwriteoff"), Internal: true)
        {
            Subtitle = "RAS-0001/26, " + Written.Date(YearEnd),
            Facts = [new(t("d.assetnumber"), asset.Number), new(t("d.asset"), asset.Name), new(t("d.inuse"), Written.Date(asset.InUse)), new(t("d.basis"), "Odluka o rashodovanju (demo)")],
            Sections =
            [
                new TextSection(t("d.reason"), "Neispravan pogon. Popravka se ne isplati."),
                new TextSection(t("d.finding"), "Komisija je pregledala sredstvo i predlaže rashodovanje."),
                new TextSection(t("d.disposal"), "Predaja ovlašćenom sakupljaču otpada, uz dokument o predaji."),
            ],
            Sums = [new(t("d.cost0"), Written.Money(asset.Cost)), new(t("d.accumulated"), Written.Money(asset.Cost - asset.Left(YearEnd.Year)))],
            Main = new(t("d.writtenoff"), Written.Money(asset.Left(YearEnd.Year))),
            Remark = t("d.rsd"),
            Signatures = [t("d.committeehead"), t("d.member"), t("d.member"), t("d.approved")],
        };
    }

    // Statutory books

    private sealed record Entry(string Day, string Document, string Partner, decimal Base, decimal Vat, decimal ReducedBase = 0, decimal ReducedVat = 0, decimal NotDeductible = 0)
    {
        public decimal Total => Base + Vat + ReducedBase + ReducedVat;
        public decimal Deductible => Vat + ReducedVat - NotDeductible;
    }

    private static Entry At20(string day, string document, string partner, decimal net) => new(day, document, partner, net, Round(net * VatRate));

    private SampleDocument Book(string id, string title, string date, string document, Entry[] entries, (string Label, Func<Entry, decimal> Of)[] amounts, Fact main, string remark)
    {
        string[] Amounts(IEnumerable<Entry> of) => [.. amounts.Select(a => Written.Money(of.Sum(a.Of)))];
        return new(id, t("grp.books"), title, Internal: true, Wide: true)
        {
            Subtitle = "12/2026",
            Facts = [new(t("d.period"), "01.12.2026. do 31.12.2026."), new(t("d.asof"), Written.Date(Today))],
            Sections =
            [
                TableSection.Of("", [No, new(date, 84), new(document, 104), new(t("d.partner")), .. amounts.Select(a => new Column(a.Label, 92, true))],
                    entries.Select((e, i) => new[] { $"{i + 1}", e.Day, e.Document, e.Partner }.Concat(Amounts([e])).ToArray()), ["", "", "", t("rep.total"), .. Amounts(entries)], wide: true),
            ],
            Main = main,
            Remark = remark,
            Signatures = [t("d.made"), t("d.checked")],
        };
    }

    private static readonly Entry[] Issues =
    [
        At20("23.12.2026.", "DEMO-0120/26", "Primer d.o.o.\n[PIB]", Order.Sum(l => l.Value)),
        At20("23.12.2026.", "AV-0007/26", "Primer d.o.o., avans\n[PIB]", 50_000),
        At20("23.12.2026.", "KO-0003/26", "Primer d.o.o., smanjenje\n[PIB]", -Order[1].Price),
        new("23.12.2026.", "Dnevni promet", "Prodavnica 1 (demo)", TillTotal - TillVat, TillVat),
    ];

    private SampleDocument IssuedInvoices() => Book("kir", t("d.kir"), t("d.issuedon"), t("d.document"), Issues,
        [(t("d.withvattotal"), e => e.Total), (t("d.exemptwith"), _ => 0), (t("d.exemptwithout"), _ => 0), ($"{t("doc.base")} {VatRateText}", e => e.Base), ($"{t("doc.vat")} {VatRateText}", e => e.Vat), ($"{t("doc.base")} {Percent(ReducedVatRate)}", e => e.ReducedBase), ($"{t("doc.vat")} {Percent(ReducedVatRate)}", e => e.ReducedVat)],
        new(t("d.vatcharged"), Written.Money(Issues.Sum(e => e.Vat + e.ReducedVat))), t("d.books.note"));

    private static readonly Entry[] Receipts =
    [
        At20("23.12.2026.", "UF-0041\n21.12.2026.", "Dobavljač A (demo)\n[PIB]", Purchase.Sum(l => l.Value)),
        At20("23.12.2026.", "UF-0042\n22.12.2026.", "Prevoznik (demo)\n[PIB]", 7_000),
        At20("23.12.2026.", "POV-0004/26\n23.12.2026.", "Dobavljač A (demo), povraćaj\n[PIB]", -12_000),
        new("23.12.2026.", "UF-0043\n18.12.2026.", "Vodovod (demo)\n[PIB]", 0, 0, 3_000, 300),
        At20("23.12.2026.", "UF-0044\n21.12.2026.", "Restoran (demo), reprezentacija\n[PIB]", 5_000) with { NotDeductible = 1_000 },
    ];

    private SampleDocument ReceivedInvoices() => Book("kpr", t("d.kpr"), t("d.receivedat"), t("d.supplierinvoice"), Receipts,
        [(t("d.withvattotal"), e => e.Total), (t("d.exemptin"), _ => 0), ($"{t("doc.base")} {VatRateText}", e => e.Base), ($"{t("doc.base")} {Percent(ReducedVatRate)}", e => e.ReducedBase), (t("d.vattotal"), e => e.Vat + e.ReducedVat), (t("d.vatdeductible"), e => e.Deductible), (t("d.vatnot"), e => e.NotDeductible)],
        new(t("d.vatdeductible"), Written.Money(Receipts.Sum(e => e.Deductible))), t("d.books.note"));

    private SampleDocument TradeBook()
    {
        (string Day, string Text, decimal In, decimal Out)[] rows =
        [
            ("", t("d.broughtforward"), 4_215_000, 1_982_400), ("23.12.", "Kalkulacija KAL-0052/26 od 23.12.2026.\nDobavljač A (demo), UF-0041", 254_520, 0), ("23.12.", "Interni prenos IP-0018/26 od 23.12.2026.\nMagacin 1 (demo)", 127_440, 0),
            ("23.12.", "Popis POP-0002/26 od 23.12.2026, višak", 1_950, 0), ("23.12.", "Popis POP-0002/26 od 23.12.2026, manjak", 0, 19_800), ("23.12.", "Dnevni promet 23.12.2026, fiskalni računi", 0, TillTotal),
        ];
        var (inTotal, outTotal) = (rows.Sum(r => r.In), rows.Sum(r => r.Out));
        return new("kep", t("grp.books"), t("d.kep"), Internal: true)
        {
            Subtitle = t("d.foryear") + " 2026",
            Facts = [new(t("d.shop"), "Prodavnica 1 (demo)"), new(t("d.address1"), "[Adresa objekta]"), new(t("d.responsibleperson"), "[Ime i prezime]"), new(t("d.pageno"), "46")],
            Sections = [TableSection.Of("", [No, new(t("d.date"), 60), new(t("d.kepdescription")), new(t("d.kepin"), 120, true), new(t("d.kepout"), 120, true)],
                rows.Select((r, i) => new[] { i == 0 ? "" : $"{i + 511}", r.Day, r.Text, Amount(r.In), Amount(r.Out) }), ["", "", t("d.carriedforward"), Written.Money(inTotal), Written.Money(outTotal)])],
            Main = new(t("d.kepbalance"), Written.Money(inTotal - outTotal)),
            Remark = t("d.kep.note"),
            Signatures = [t("d.responsibleperson")],
        };
    }
}
