# White-label prototype

Disposable prototype for BATCH-0003 ([ADR-0001](../../docs/adr/0001-discovery-before-production-code.md)). It is never promoted to production. All business figures in it are invented demo data; it connects to no ACIS database, fiscal device or SEF.

It answers four questions:

1. Can one executable show NexORIS and Numatrix from configuration alone? (`NexORIS.Desktop`, `NexORIS.Branding`)
2. Can a bad branding or company configuration be refused before use? (`NexORIS.Branding`, `NexORIS.Configuration`)
3. Which checks keep one company out of another company's data? (`NexORIS.Core/Tenancy.cs`, on SQLite files as a stand-in)
4. Can modules, licences and countries be extension points instead of conditions in the code? (`NexORIS.Core`)

## Run

Needs the .NET 10 SDK. The application runs on Windows; the libraries and tests run anywhere.

```bash
dotnet test NexORIS.Prototype.Tests
dotnet run --project NexORIS.Desktop
```

Options: `--profile nexoris|numanovic`, `--theme light|dark`, `--page executive|branding|modules|document|login`, `--lang sr-Latn-RS|en`, `--shot file.png` (save a picture and exit).

The branding page keeps its versions in `%LOCALAPPDATA%/NexORIS.Prototype`; delete that folder to start again.
