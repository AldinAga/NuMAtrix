# ADR-0021: Reports as frozen PDF files, sent through an outbox

- Status: Proposed
- Date: 2026-12-26
- Decider: owner

## Context
ACIS mails daily reports. Its schema holds schedules and recipients, and a general table of sent mail with a sent flag but no error or number of attempts. Whether the reports are recorded there is unknown, and the sending program was not delivered. The new system must show whether a report went out, survive a restart, and never send different figures to different people. NexORIS is meant to be sold, so library licences matter.

## Decision
- Recipients are a list in the settings (a user or a typed address, with reports, shops, days and time), requested by the owner. Every save is a version. The sender reads the list before every message.
- A report is created once per recipient line. Its PDF files, text and delivery are stored in one database transaction (an outbox), and a background worker sends them.
- A worker claims a delivery for a limited time. Temporary failures are retried with growing pauses, permanent ones are not. Each attempt goes to an append-only log.
- A day that is not closed gives a provisional report, replaced once by a final one. A provisional report that still waits is then not sent any more.
- PDF: SkiaSharp (MIT). Mail: MailKit (MIT).
- The outbox lives in the database that ADR-0005 selects. The prototype uses SQLite in its place.

## Consequences
- A message can arrive twice when the connection breaks before the server answers. It is never lost silently.
- Files with names of buyers are stored, so retention and access must be decided (U-43).
- SkiaSharp draws and does not lay out: tables and page breaks are our own code. PDF/A and tagged (accessible) PDF were not examined.
- Two lines can hold different figures when data changed between their times.
- The worker needs outside monitoring, since a stopped worker cannot report itself.

## Alternatives
- **PDFsharp:** [AGPL-3.0 from version 6.5](https://docs.pdfsharp.net/General/License/License-FAQ.html); 6.2.4 was the last MIT version. Not suitable for a closed product without another licence.
- **QuestPDF:** has its own licence terms, which were not examined. A candidate if our own layout code becomes a burden.
- **Printing the WPF document:** the approved design exists there, but it needs a Windows desktop session, which a server job should not depend on.
- **Sending directly without an outbox:** a restart loses or repeats messages without a trace.
- **A separate scheduler or message broker:** nothing measured requires it.

## Validation
The prototype in `prototypes/daily-reports` tests the figures, the layout and the failures above. Still open: the chosen database, the company's mail provider with TLS and sign-in, real data volumes, and the owner's answers to U-40 to U-43.
