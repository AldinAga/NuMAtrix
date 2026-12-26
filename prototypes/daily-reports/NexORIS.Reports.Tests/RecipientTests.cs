using MimeKit;
using NexORIS.Core;
using static NexORIS.Reports.Tests.Bench;

namespace NexORIS.Reports.Tests;

/// <summary>What a change in the settings does to reports that are due, waiting or already sent.</summary>
public class RecipientTests
{
    private static string[] Sent(Bench bench) => [.. bench.Mailbox.Messages.Select(m => $"{m.To} {m.Subject}")];

    private static void Busy(Bench bench, DateTimeOffset now)
    {
        bench.Mailbox.Behavior = _ => Fault.Busy;
        bench.Dispatcher().Tick(now);
        bench.Mailbox.Behavior = _ => Fault.None;
    }

    [Fact]
    public void The_names_of_reports_in_the_settings_are_the_reports_that_exist() =>
        Assert.Equal(Enum.GetNames<ReportKind>().Select(n => n.ToLowerInvariant()), ReportRecipients.Reports);

    [Fact]
    public void Everyone_gets_only_the_chosen_reports_of_the_chosen_shops()
    {
        using var bench = new Bench();
        bench.Save(At(21, 9), Row("a") with { Reports = [ReportRecipients.Contracts], Shops = ["prodavnica-2"] }, Row("b"));
        bench.Dispatcher().Tick(At(21, 20, 30));
        Assert.Equal(["a@numatrix.test Dnevni pregled ugovora, Prodavnica 2 (demo), 21.12.2026.", "b@numatrix.test Zbirni dnevni pregled, sve prodavnice, 21.12.2026."], Sent(bench));
        Assert.Equal(["ugovori_prodavnica-2_2026-12-21.pdf"], bench.Mailbox.Messages.First().Attachments.Cast<MimePart>().Select(p => p.FileName));
    }

    [Fact]
    public void A_new_line_gets_nothing_from_before_it_was_saved()
    {
        using var bench = new Bench();
        bench.Dispatcher().Tick(At(22, 20, 30));
        bench.Save(At(22, 21), [.. bench.Rows, Row("c")]);
        bench.Dispatcher().Tick(At(22, 21));
        Assert.DoesNotContain(Sent(bench), m => m[0] == 'c');
        bench.Dispatcher().Tick(At(23, 20, 30));
        Assert.Single(Sent(bench), m => m[0] == 'c');
    }

    [Fact]
    public void Moving_the_time_neither_loses_nor_repeats_the_report_of_the_day()
    {
        using var bench = new Bench();
        // Moved at 20:15 from 20:30 to 20:00, which has already passed.
        bench.Change(At(21, 20, 15), r => r with { Time = new(20, 0) });
        bench.Dispatcher().Tick(At(21, 20, 15));
        Assert.Equal(2, Sent(bench).Length);
        Assert.All(bench.Mailbox.Messages, m => Assert.DoesNotContain("kasni", m.TextBody));
        // Moved later after sending, and then to the next morning.
        bench.Change(At(21, 20, 20), r => r with { Time = new(21, 0) });
        bench.Dispatcher().Tick(At(21, 21));
        bench.Change(At(21, 21, 30), r => r with { Time = new(7, 0), PreviousDay = true });
        bench.Dispatcher().Tick(At(22, 7));
        Assert.Equal(2, Sent(bench).Length);
        Assert.Empty(bench.Dispatcher().Problems(At(22, 9)));
    }

    [Fact]
    public void A_line_that_is_switched_on_again_does_not_bring_the_days_between()
    {
        using var bench = new Bench();
        bench.Change(At(21, 12), r => r with { Active = false });
        bench.Dispatcher().Tick(At(22, 21));
        bench.Change(At(23, 12), r => r with { Active = true });
        bench.Dispatcher().Tick(At(23, 20, 30));
        Assert.Equal(["2026-12-23", "2026-12-23"], bench.Store.Runs().Select(r => r.Day.ToString("O")));
    }

    [Theory]
    [InlineData("removed")]
    [InlineData("off")]
    [InlineData("reports")]
    [InlineData("shops")]
    public void A_waiting_message_is_withdrawn_when_the_recipient_may_no_longer_get_it(string change)
    {
        using var bench = new Bench();
        bench.Change(At(21, 9), r => r with { Reports = [ReportRecipients.Summary, ReportRecipients.Contracts] });
        Busy(bench, At(21, 20, 30));
        var a = bench.Rows[0];
        bench.Save(At(21, 20, 40), change switch
        {
            "removed" => [bench.Rows[1]],
            "off" => [a with { Active = false }, bench.Rows[1]],
            "reports" => [a with { Reports = [ReportRecipients.Summary] }, bench.Rows[1]],
            _ => [a with { Shops = ["prodavnica-1"] }, bench.Rows[1]],
        });
        bench.Dispatcher().Tick(At(21, 21));
        Assert.Equal([DeliveryState.Cancelled, DeliveryState.Sent], bench.Store.Deliveries().Select(d => d.State));
        Assert.All(Sent(bench), m => Assert.StartsWith("b@", m));
        Assert.Equal("cancelled", bench.Store.Attempts(1)[^1].Result);
        // A line that is still on is shown to a person; one that was removed or switched off needs nobody.
        Assert.Equal(change is "removed" or "off" ? 0 : 1, bench.Dispatcher().Problems(At(21, 21)).Count);
    }

    [Fact]
    public void A_wider_choice_does_not_hold_up_a_waiting_message()
    {
        using var bench = new Bench();
        bench.Change(At(21, 9), r => r with { Shops = ["prodavnica-1"] });
        Busy(bench, At(21, 20, 30));
        bench.Change(At(21, 20, 40), r => r with { Shops = [], Reports = ReportRecipients.Reports, Name = "Drugo ime" });
        bench.Dispatcher().Tick(At(21, 21));
        Assert.Equal(2, Sent(bench).Length);
    }

    [Fact]
    public void The_address_of_a_user_is_read_at_sending_and_a_blocked_user_gets_nothing()
    {
        using var bench = new Bench();
        bench.Users["u-1"] = ("prva@numatrix.test", true);
        bench.Save(At(21, 9), Row("c") with { UserId = "u-1", Email = null });
        bench.Users["u-1"] = ("druga@numatrix.test", true);
        bench.Dispatcher().Tick(At(21, 20, 30));
        Assert.StartsWith("druga@", Assert.Single(Sent(bench)));

        Busy(bench, At(22, 20, 30));
        bench.Users["u-1"] = ("druga@numatrix.test", false);
        bench.Dispatcher().Tick(At(22, 21));
        bench.Dispatcher().Tick(At(24, 21));
        Assert.Contains(bench.Dispatcher().Problems(At(24, 21)), p => p.Contains("korisnik blokiran"));
        Assert.Contains(bench.Dispatcher().Problems(At(24, 21)), p => p.Contains("nije isporučeno za druga@"));
        // A day is given up 24 hours after its report was due; the last day still arrives.
        bench.Users["u-1"] = ("druga@numatrix.test", true);
        bench.Dispatcher().Tick(At(25, 12));
        Assert.Equal("druga@numatrix.test Zbirni dnevni pregled, sve prodavnice, 24.12.2026.", Sent(bench)[1]);
        Assert.Contains(bench.Dispatcher().Problems(At(25, 12)), p => p.Contains("broj dana: 1 (prvi 23.12.2026."));
        bench.Dispatcher().Tick(At(25, 20, 30));
        Assert.Equal(3, Sent(bench).Length);
    }

    [Fact]
    public void A_message_waiting_for_an_old_address_of_a_user_is_withdrawn()
    {
        using var bench = new Bench();
        bench.Users["u-1"] = ("stara@numatrix.test", true);
        bench.Save(At(21, 9), Row("c") with { UserId = "u-1", Email = null });
        Busy(bench, At(21, 20, 30));
        bench.Users["u-1"] = ("nova@numatrix.test", true);
        bench.Dispatcher().Tick(At(21, 21));
        Assert.Empty(Sent(bench));
        Assert.Contains("nije isporučeno za stara@", Assert.Single(bench.Dispatcher().Problems(At(21, 21))));
    }

    [Fact]
    public void A_real_address_in_the_list_is_never_written_to()
    {
        using var bench = new Bench();
        bench.Save(At(21, 9), Row("c") with { Email = "person@example.com" }, Row("b"));
        bench.Dispatcher().Tick(At(21, 20, 30));
        Assert.StartsWith("b@", Assert.Single(Sent(bench)));
        Assert.DoesNotContain(bench.Store.Deliveries(), d => d.Recipient.Contains("example.com"));
        var problems = bench.Dispatcher().Problems(At(21, 21));
        Assert.Contains("adresa ne može", Assert.Single(problems));
    }

    [Fact]
    public void A_provisional_report_gets_its_final_version_after_a_change()
    {
        using var bench = new Bench();
        bench.Source.LeaveOpen("prodavnica-2", new(2026, 12, 21));
        bench.Dispatcher().Tick(At(21, 21, 30));
        bench.Change(At(21, 21, 40), r => r with { Time = new(22, 0), Days = [DayOfWeek.Friday] });
        bench.Source.Close("prodavnica-2", new(2026, 12, 21));
        bench.Dispatcher().Tick(At(21, 21, 45));
        Assert.Equal(2, Sent(bench).Count(m => m.EndsWith("(konačno)")));
    }

    [Fact]
    public void Nothing_is_sent_when_the_list_cannot_be_read()
    {
        using var bench = new Bench();
        bench.Dispatcher().CreateDue(At(21, 20, 30));
        var blind = new Dispatcher(bench.Mail, () => throw new IOException("no list"), _ => null, bench.Source, bench.Store, null!, Setup.Brand("numanovic"), new LocalSmtp("127.0.0.1", bench.Mailbox.Port));
        blind.SendDue(At(21, 20, 30));
        Assert.Empty(bench.Mailbox.Messages);
        Assert.All(bench.Store.Deliveries(), d => Assert.Equal(DeliveryState.Pending, d.State));
        var problems = new List<string>();
        blind.Tick(At(21, 20, 31), problems.Add);
        Assert.Contains("no list", Assert.Single(problems));
        bench.Dispatcher().Tick(At(21, 20, 31));
        Assert.Equal(2, bench.Mailbox.Messages.Count);
    }

    [Theory]
    [InlineData(false)]
    [InlineData(true)] // the provisional report is still waiting for another try when the address disappears
    public void A_user_who_is_blocked_for_a_while_still_gets_the_final_version(bool waiting)
    {
        using var bench = new Bench();
        bench.Users["u-1"] = ("prva@numatrix.test", true);
        bench.Save(At(21, 9), Row("c") with { UserId = "u-1", Email = null });
        bench.Source.LeaveOpen("prodavnica-2", new(2026, 12, 21));
        if (waiting)
            Busy(bench, At(21, 21, 30));
        else
            bench.Dispatcher().Tick(At(21, 21, 30));
        bench.Users["u-1"] = ("prva@numatrix.test", false);
        bench.Dispatcher().Tick(At(21, 21, 40));
        bench.Source.Close("prodavnica-2", new(2026, 12, 21));
        bench.Dispatcher().Tick(At(21, 21, 50));
        Assert.DoesNotContain(Sent(bench), m => m.EndsWith("(konačno)"));
        Assert.Contains(bench.Dispatcher().Problems(At(22, 21)), p => p.Contains("konačni izveštaj čeka da primalac dobije adresu"));
        bench.Users["u-1"] = ("prva@numatrix.test", true);
        bench.Dispatcher().Tick(At(21, 22));
        Assert.EndsWith("(konačno)", Sent(bench).Last());
        Assert.Equal(waiting ? 1 : 2, Sent(bench).Length);
        Assert.Empty(bench.Dispatcher().Problems(At(21, 22)));
    }

    [Fact]
    public void A_block_that_ends_before_the_shop_closes_loses_nothing()
    {
        using var bench = new Bench();
        bench.Users["u-1"] = ("prva@numatrix.test", false);
        bench.Save(At(21, 9), Row("c") with { UserId = "u-1", Email = null });
        bench.Source.LeaveOpen("prodavnica-2", new(2026, 12, 21));
        bench.Dispatcher().Tick(At(21, 20, 30));
        bench.Users["u-1"] = ("prva@numatrix.test", true);
        bench.Source.Close("prodavnica-2", new(2026, 12, 21));
        bench.Dispatcher().Tick(At(21, 21));
        Assert.Single(Sent(bench));
    }

    [Fact]
    public void A_withdrawn_message_that_may_have_arrived_is_worded_so()
    {
        using var bench = new Bench();
        bench.Mailbox.Behavior = _ => Fault.BreakBeforeAnswer;
        bench.Dispatcher().Tick(At(21, 20, 30));
        bench.Mailbox.Behavior = _ => Fault.None;
        bench.Change(At(21, 20, 31), r => r with { Shops = ["prodavnica-1"] });
        bench.Dispatcher().Tick(At(21, 20, 40));
        var problems = bench.Dispatcher().Problems(At(21, 20, 40));
        Assert.Equal(2, problems.Count);
        Assert.All(problems, p => Assert.Contains("možda nije isporučeno", p));
    }

    [Fact]
    public void Moving_the_time_after_a_standstill_does_not_hide_that_the_reports_are_late()
    {
        using var bench = new Bench();
        bench.Change(At(24, 12), r => r with { Time = new(20, 0) });
        bench.Dispatcher().Tick(At(24, 12, 5));
        Assert.Equal(6, bench.Mailbox.Messages.Count);
        Assert.All(bench.Mailbox.Messages, m => Assert.Contains("Izveštaj kasni", m.TextBody));
        Assert.Equal(At(21, 20, 30), bench.Store.Runs("a")[0].Due);
    }

    [Fact]
    public void Moving_a_report_that_is_already_late_to_a_later_time_sends_it_at_once_and_marked()
    {
        using var bench = new Bench();
        bench.Change(At(22, 12), r => r with { Time = new(13, 0), PreviousDay = true });
        bench.Dispatcher().Tick(At(22, 12, 1));
        Assert.Equal(2, Sent(bench).Length);
        Assert.All(bench.Mailbox.Messages, m => Assert.Contains("Izveštaj kasni", m.TextBody));
    }

    [Fact]
    public void A_user_without_an_address_at_the_moment_of_sending_does_not_lose_the_day()
    {
        using var bench = new Bench();
        bench.Users["u-1"] = ("", true);
        bench.Save(At(21, 9), Row("c") with { UserId = "u-1", Email = null });
        bench.Dispatcher().Tick(At(21, 20, 30));
        bench.Users["u-1"] = ("prva@numatrix.test", true);
        bench.Dispatcher().Tick(At(21, 20, 31));
        Assert.Single(Sent(bench));
    }

    [Fact]
    public void A_list_saved_with_a_wrong_clock_is_reported()
    {
        using var bench = new Bench();
        bench.Save(new DateTimeOffset(2027, 12, 21, 9, 0, 0, TimeSpan.Zero), [.. bench.Rows, Row("c")]);
        Assert.Contains("vremenom u budućnosti", bench.Dispatcher().Problems(At(21, 12))[0]);
    }
}
