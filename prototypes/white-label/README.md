# White-label prototype

Disposable prototype for BATCH-0003, BATCH-0009 and BATCH-0017 ([ADR-0001](../../docs/adr/0001-discovery-before-production-code.md)). It is never promoted to production. All business figures in it are invented demo data; it connects to no ACIS database, fiscal device or SEF.

It answers six questions:

1. Can one executable show NexORIS and Numatrix from configuration alone? (`NexORIS.Desktop`, `NexORIS.Branding`)
2. Can a bad branding or company configuration be refused before use? (`NexORIS.Branding`, `NexORIS.Configuration`)
3. Which checks keep one company out of another company's data? (`NexORIS.Core/Tenancy.cs`, on SQLite files as a stand-in)
4. Does every screen keep the same rules in both brands, themes and languages? (`NexORIS.Desktop.Tests`)
5. Can modules, licences and countries be extension points instead of conditions in the code? (`NexORIS.Core`)
6. Do the screens for daily work suit the people who will use them? (`NexORIS.Desktop/Daily`, on the invented company in `NexORIS.Demo`; guide in [Serbian](../../docs/ux/SVAKODNEVNI-RAD.md))

## Run

Needs the .NET 10 SDK. The application runs on Windows; the libraries and tests run anywhere.

```bash
dotnet test NexORIS.Prototype.Tests                # anywhere
dotnet run --project NexORIS.Desktop.Tests         # user interface, Windows
dotnet run --project NexORIS.Desktop
```

Options: `--profile nexoris|numanovic`, `--theme light|dark`, `--brands` (show the switch between brands; a company normally sees only its own), `--size 1024x700`, `--page executive|sale|orders|stock|card|requests|users|recipients|branding|modules|document|login|components|notification|menu|splash|dialog`, `--lang sr-Latn-RS|en`, `--shot file.png` (save a picture and exit). For pictures there are also the states `basket`, `sold`, `draft`, `asked` and `request`. `--page` also takes the name of a sample document, such as `invoice`, `dispatch` or `stocktake` (the names are in `SampleDocuments.cs`), and a picture then shows the paper alone.

The branding page keeps its versions in `%LOCALAPPDATA%/NexORIS.Prototype`; delete that folder to start again.

The daily screens keep their data in memory only and start again with the program. The button at the bottom left changes the person who works, without a password, so that permissions can be seen; this is not a security boundary. The report recipients are checked and stored by `NexORIS.Core/ReportRecipients.cs` in a temporary file; nothing is sent.

The user interface tests open real windows. They check every page at the opening and the smallest size for cut-off text, contrast, names for screen readers, corners from the profile and binding errors, and then the behavior: preview, publication, conflict, dialog, menu, notification, reduced motion, high contrast. They run on Windows in CI; on Linux they were run with Wine 9.
