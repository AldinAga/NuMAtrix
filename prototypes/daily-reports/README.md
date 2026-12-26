# Daily reports prototype

Creates daily reports as PDF files from **invented data** and sends them on a schedule to a mailbox inside the same process. It is disposable, not production code, and has no connection to ACIS.

- What each figure means: [REPORTS.md](../../docs/integrations/daily-reports/REPORTS.md)
- Schedule, retries and log: [DELIVERY.md](../../docs/integrations/daily-reports/DELIVERY.md)
- Decision: [ADR-0021](../../docs/adr/0021-report-generation-and-delivery.md)

Needs the .NET 10 SDK. From the repository root:

```bash
dotnet run --project prototypes/daily-reports/NexORIS.Reports -- pdf out     # the PDF files of one day
dotnet run --project prototypes/daily-reports/NexORIS.Reports -- demo out    # several days with failures and changed recipients, and the delivery log
dotnet test prototypes/daily-reports/NexORIS.Reports.Tests
```

A last argument `nexoris` or `numanovic` (default) selects the branding profile. The demo runs on a simulated clock.

It cannot reach real people: only addresses that end in `.test` and a mail server on this computer are accepted. The rule is in `TestOnly.cs` and is checked in the settings and again before sending.

The project uses the branding and font code of the [white-label prototype](../white-label/README.md).

| File | Purpose |
|---|---|
| `Data.cs`, `DemoSource.cs` | What a report needs to know about a day, and the invented days |
| `Reports.cs`, `Report.cs` | Figures and checks, without layout |
| `Paper.cs` | Layout on A4 |
| `ReportRecipients.cs` in [NexORIS.Core](../white-label/NexORIS.Core/ReportRecipients.cs) | Who gets which report and when: checks, versions, storage. The settings screen uses the same file |
| `MailSettings.cs`, `demo.mail.json` | Mail server, sender, time zone, waiting and catch-up |
| `Store.cs`, `Dispatcher.cs` | Outbox, retries, log, problem list |
| `Mail.cs`, `TestMailbox.cs` | The message, and a local mail server that can also fail |
