# WPF grid with 128 columns and 5,000 rows

Evidence for [ADR-0004](../../adr/0004-dotnet-wpf-platform.md). The standard WPF `DataGrid` with row and column virtualization, measured six times on GitHub's `windows-latest` machines (4 processors, .NET 10.0). Output: [`results/grid-windows.txt`](results/grid-windows.txt).

## Result

No blocking slowness was found in the standard grid at the size of the widest document table. This does not validate ADR-0004 yet: keyboard entry, the oldest workstation ([U-17](../../../UNKNOWN-DATA.md)) and a comparison with ACIS are missing.

| Action | Samples per run | p50, ms | p95, ms | Slowest, ms |
|---|---|---|---|---|
| Open for the first time on that machine | 1 | 1,599 to 2,279 | – | – |
| Open for the first time, program started before | 1 | 642 to 760 | – | – |
| Open again | 5 | 404 to 490 | – | 459 to 719 |
| Page down | 100 | 91 to 101 | 138 to 149 | 171 to 193 |
| Jump to any row | 50 | 70 to 77 | 78 to 100 | 80 to 107 |
| Scroll across columns | 100 | 78 to 93 | 101 to 106 | 111 to 129 |
| Enter a quantity | 100 | 64 to 79 | 95 to 111 | 163 to 224 |
| Sort 5,000 rows | 20 | 120 to 195 | 184 to 222 | 190 to 239 |

The cells give the lowest and highest value among six runs; the two rows for the first opening cover three runs each. The first opening includes loading WPF, but not starting the program. Opening also includes inventing 5,000 rows and closing the window, so the real opening is somewhat faster. Memory was 199 to 279 MB, and only 40 of 5,000 rows existed as visual elements.

Entering a quantity means moving to the cell, opening it, setting the value at once, committing the row and recalculating the line. The test checks the recalculated value in the data, not on the screen. A clerk who types quickly may notice a p95 above 100 ms, so entry deserves attention in the real client.

## Limits

- Times end when the interface thread is idle. Drawing by the graphics card afterwards is not included.
- The test drives the grid from code. It does not press real keys, so keyboard-only entry, which ADR-0004 asks for, is not proven. Time per key, moving with Enter, Tab and arrows, focus after a commit, adding and deleting rows, pasting, and typing ahead while the program is busy were not measured.
- Sorting clears the old order before setting the new one, which probably sorts or refreshes twice. The resulting order was not checked.
- The machine reported full graphics support (render tier 2), but what drew the picture is not known.
- GitHub's machine is a server. Old shop computers may be slower.
- Plain text columns only. Validation, lookups, colours and grouping add work.
- No commercial grid component and no other interface technology was compared.
