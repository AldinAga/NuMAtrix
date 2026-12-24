# WPF grid with 128 columns and 5,000 rows

Evidence for [ADR-0004](../../adr/0004-dotnet-wpf-platform.md). The standard WPF `DataGrid` with row and column virtualization, measured six times on GitHub's `windows-latest` machines (4 processors, .NET 10.0). Output: [`results/grid-windows.txt`](results/grid-windows.txt).

## Result

The standard grid can carry the widest document table for display, scrolling and entry of a quantity. The oldest workstation still has to be tried before ADR-0004 can be called validated ([U-17](../../../UNKNOWN-DATA.md)).

| Action | p50, ms | p95, ms | Slowest, ms |
|---|---|---|---|
| Open for the first time | 642 to 2,279 | – | – |
| Open again | 404 to 490 | 459 to 719 | 459 to 719 |
| Page down | 91 to 101 | 138 to 149 | 171 to 193 |
| Jump to any row | 70 to 77 | 78 to 100 | 80 to 107 |
| Scroll across columns | 78 to 93 | 101 to 106 | 111 to 129 |
| Enter a quantity | 64 to 79 | 95 to 111 | 163 to 224 |
| Sort 5,000 rows | 120 to 195 | 184 to 222 | 190 to 239 |

The cells give the lowest and highest value among six runs. The first opening includes loading WPF and is a single value per run. Memory was 199 to 279 MB, and only 40 of 5,000 rows existed as visual elements.

Entering a quantity means moving to the cell, opening it, writing a value, committing the row and recalculating the line, which the test checks. A clerk who types quickly may notice a p95 above 100 ms, so entry deserves attention in the real client.

## Limits

- Times end when the interface thread is idle. Drawing by the graphics card afterwards is not included.
- The test drives the grid from code. It does not press real keys, so keyboard-only entry, which ADR-0004 asks for, is not proven.
- GitHub's machine is a server. Old shop computers may be slower.
- Plain text columns only. Validation, lookups, colours and grouping add work.
- No commercial grid component and no other interface technology was compared.
