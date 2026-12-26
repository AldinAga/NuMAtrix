using System.Text;
using NexORIS.Core;
using UglyToad.PdfPig;

namespace NexORIS.Reports.Tests;

internal static class Given
{
    public static readonly DateOnly Day = new(2026, 12, 23);
    public static readonly DateTimeOffset Made = new(2026, 12, 23, 19, 30, 0, TimeSpan.Zero);

    public static SaleLine Line(decimal value, string code = "1", string supplier = "Dobavljač", decimal quantity = 1, string name = "Sto", string note = "") => new(code, name, note, supplier, quantity, value / quantity, value);
    public static Contract Contract(string number, string seller, params SaleLine[] lines) => new(number, "Kupac", seller, 0, Day, false, lines);
    public static ShopDay Shop(params Contract[] contracts) => new("p1", "Prodavnica", Day, true, contracts, []);
    public static Report Contracts(params Contract[] contracts) => Reports.Create(ReportKind.Contracts, Day, [Shop(contracts)]).Single();

    public static decimal Number(string text) => decimal.Parse(text.Replace(".", "").Replace(',', '.'), System.Globalization.CultureInfo.InvariantCulture);

    /// <summary>All text of the file without white space, because a PDF keeps positions and not words.</summary>
    public static string TextOf(byte[] pdf)
    {
        using var document = PdfDocument.Open(pdf);
        var text = new StringBuilder();
        foreach (var page in document.GetPages())
            foreach (var letter in page.Letters)
                text.Append(letter.Value.Trim());
        return text.ToString();
    }

    public static string Packed(string text) => string.Concat(text.Where(c => !char.IsWhiteSpace(c)));
}

/// <summary>A clock, a mailbox and an outbox of its own for every test.</summary>
public sealed class Bench : IDisposable
{
    private readonly string folder = Directory.CreateTempSubdirectory("nexoris-reports-").FullName;
    private readonly Paper paper = new(Setup.Brand("numanovic"), Setup.Assets);

    public TestMailbox Mailbox { get; } = new();
    public DemoSource Source { get; } = new();
    public Store Store { get; }
    public MailSettings Mail { get; set; }
    public Dictionary<string, (string Email, bool Active)> Users { get; } = [];
    public ReportRecipients Recipients { get; }
    public string Database => Path.Combine(folder, "outbox.db");

    private static readonly TenantId Company = new("demo");
    private static readonly TenantSession Administrator = new(Company, "u-superadmin", new HashSet<string> { ReportRecipients.Manage });
    private static readonly TenantSession Job = new(Company, "job:daily-reports", new HashSet<string> { ReportRecipients.Read });

    /// <summary>One report on every day at 20:30 local time, from 21 December 2026, for two people.</summary>
    public Bench()
    {
        Store = new(Database);
        Mail = new("Europe/Belgrade", "izvestaji@numatrix.test", "127.0.0.1", Mailbox.Port, 7, 60);
        var file = Path.Combine(folder, "company.db");
        TenantDatabases.Create(file, Company);
        Recipients = new(new TenantDatabases(new Dictionary<TenantId, string> { [Company] = file }), _ => DemoSource.ShopIds, (_, id) => User(id));
        Save(At(21, 8), Row("a"), Row("b"));
    }

    public static ReportRecipient Row(string id) => new(id, $"Primalac {id}", true, null, $"{id}@numatrix.test", [ReportRecipients.Summary], [], Enum.GetValues<DayOfWeek>(), new(20, 30), false);

    public IReadOnlyList<ReportRecipient> Rows => Recipients.History(Job).Current.Rows;

    public void Save(DateTimeOffset now, params ReportRecipient[] rows) => Recipients.Save(Administrator, Recipients.History(Job).Current.Version, rows, now);

    /// <summary>The same list with one change in every line.</summary>
    public void Change(DateTimeOffset now, Func<ReportRecipient, ReportRecipient> change) => Save(now, [.. Rows.Select(change)]);

    private (string, bool)? User(string id) => Users.TryGetValue(id, out var user) ? user : null;

    public Dispatcher Dispatcher(ITransport? transport = null, IDaySource? source = null) => new(Mail, () => Recipients.History(Job), User, source ?? Source, Store, paper, Setup.Brand("numanovic"), transport ?? new LocalSmtp("127.0.0.1", Mailbox.Port));

    public static DateTimeOffset At(int day, int hour, int minute = 0) => new(2026, 12, day, hour, minute, 0, TimeSpan.FromHours(1));

    public void Dispose()
    {
        Mailbox.Dispose();
        paper.Dispose();
        Directory.Delete(folder, recursive: true);
    }
}
