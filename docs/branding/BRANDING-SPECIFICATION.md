# Branding specification

Schema: [branding.schema.json](../../config/schemas/branding.schema.json). Defaults: [branding.json](../../config/defaults/branding.json).

## Default identity: NexORIS

| Color | Value | Use |
|---|---|---|
| Midnight Navy | `#101827` | Navigation, main action on light |
| Digital Teal | `#22C6B7` | Accent, main action on dark |
| Dark Teal | `#0D9488` | Focus and secondary on light |
| Slate | `#64748B` | Muted text |
| Ice White | `#F8FAFC` | Light background |

The remaining tokens (surfaces, borders) are proposals. White text on Dark Teal reaches 3.7:1, below 4.5:1, so Dark Teal is not used behind normal text.

## Official logo

The four files in `assets/branding/nexoris` are the owner's originals, byte for byte. `manifest.json` holds their SHA-256 and a test compares them.

| File | Use on |
|---|---|
| `NexORIS-light.svg` | Light surfaces |
| `NexORIS-dark.svg` | Dark surfaces |
| `NexORIS-mono.svg` | One-color print on light paper |
| `NexORIS-icon.svg` | Application icon |

Rules: keep the proportions, keep the clear space of the view box, do not recolor, do not place the light version on a dark surface.

`NexORIS.ico` contains 16, 20, 24, 32, 40, 48, 64, 128 and 256 px, rendered from the icon by `tools/branding/build_icon.py`.

**Known problem:** the icon has a transparent background and navy strokes, so on a dark Windows taskbar only the teal part is visible. The fix is an official variant for dark surfaces or an icon on a light tile. That is a change to the logo, so the owner decides (U-31).

## Numatrix assets

`assets/branding/numatrix` holds the owner's logo pack of 2026-12-23, 18 files, byte for byte; `manifest.json` has their SHA-256. The profile uses `Numatrix-light.svg` on light surfaces, `Numatrix-dark.svg` on dark ones and `Numatrix.ico` for the window. The pack's own readme says that it is not the official NUMANOVIĆ company logo.

## Company logo and letterhead

`assets/branding/numanovic/NUMANOVIC-wide.png` is the official company logo, one of eleven pictures that the owner supplied on 2026-12-23, byte for byte. It is used on documents only; the program itself shows the Numatrix logo. The wide purple version was chosen because documents are white and its transparent background and 1325 px stay sharp in print up to about 11 cm. The owner's old letterhead uses the same version. A vector original would remove the size limit (U-29).

Its purple is `#4D3667`, darker than the Numatrix primary `#593B7A`. The logo is not recolored, and the text under it is black, so the two purples do not meet on a document.

`documents.letterhead` selects the header: `split` (product default: logo left, details right, line below) or `centered` (logo in the middle, company details below it, as on the old NUMANOVIĆ letterhead). The address and registration numbers belong to the company configuration and are not in this public repository, so the prototype shows their place in brackets.

A document that goes to a customer has the full letterhead. An internal report has a small logo on the left and its title on the right in every profile, so the space goes to the figures. Text on paper is always ink on white or on an 8% tone of the primary color, so any company color stays readable.

Every kind of document is put together from the same parts. The kinds, their traces in ACIS and the rules to check are in [DOCUMENT-CATALOG.md](DOCUMENT-CATALOG.md).

## Profile format

A company profile is a JSON Merge Patch (RFC 7396) over the defaults:

- an omitted value is inherited, so product improvements reach every company;
- `null` removes the inherited value;
- anything else replaces it.

| Group | Content |
|---|---|
| `identity` | Product, edition and company name, attribution (optional: without it the program shows the edition name and never the platform), taglines per language, names with a fixed spelling (`exactNames`) |
| `assets` | Logos for light, dark and one-color use, icons, splash and sign-in images, company logo for documents |
| `palette`, `themes` | Brand colors; 17 tokens each for the light and the dark theme, including states and two chart colors |
| `typography` | Family, licence confirmation, fallbacks, the four weights |
| `corners`, `spacing`, `motion` | See Design tokens |
| `splash`, `login`, `windowTitle`, `dashboard` | Wording, with placeholders |
| `documents` | Letterhead layout, report header and footer, invoice, contract and e-mail template, signature, logo in PDF |
| `moduleNames` | Exceptions to the name built as product + module |
| `support`, `website`, `copyright` | Contact and legal line |

Placeholders: `{product}`, `{edition}`, `{company}`, `{attribution}`, `{tagline}`, `{module}`, `{page}`, `{pages}`.

## Design tokens

| Token | NexORIS | Numatrix | Used by |
|---|---|---|---|
| `corners.window` | 8 | 20 | Dialog, splash, sign-in card |
| `corners.card` | 8 | 20 | Cards, notifications |
| `corners.control` | 6 | 14 | Buttons, fields |
| `corners.small` | 4 | 6 | Check boxes, table cells |
| `corners.navigation` | 6 | 14 | Navigation entries |
| `corners.indicator` | 6 | 100 | Status, progress, search; 100 means fully round |
| `spacing.card` / `spacing.gap` | 18 / 12 | 20 / 14 | Inside and between cards |
| `motion.fast` / `motion.normal` | as in the defaults | inherited | Hover; page and window entry |

The client turns tokens into WPF resources (`Theme/ThemeResources.cs`). Styles live in `Theme/{Typography,Surfaces,Controls,Data}.xaml` and read tokens through `DynamicResource`, so a profile changes an open window. A radius is never larger than half the height of the element.

Windows 11 rounds the corners of the main window itself and does not accept a custom radius. On Windows 10 the main window stays square.

**Accessibility.** Keyboard focus has a visible ring with at least 3:1 contrast. State is shown by icon and text, never by color alone. The chart has a table view. Animations stop when Windows animations are switched off. In Windows high contrast the system colors replace the brand.

**Charts.** Two series colors per theme, checked for color-blind separation and contrast on the card.

## Fonts

Gotham Rounded is commercial. The licence is not confirmed (U-28), so the font is not in the repository and is not used. Numatrix shows **Nunito** instead: also rounded, open licence (SIL OFL 1.1), in the four weights Light 300, Book 400, Medium 600 and Bold 700. Medium is 600 because 500 looks the same as Book on screen. After the licence is confirmed, only the profile and the font files change.

## Validation

| Rule | Result |
|---|---|
| Anything the schema refuses: unknown setting, wrong type, color not `#RRGGBB`, corner above its limit | Error |
| Text below 4.5:1; controls, focus, states and chart colors below 3:1 (WCAG AA) | Error |
| `NexORIS`, or a name in `identity.exactNames`, written with other capitalization | Error |
| Unknown placeholder | Error |
| Asset missing, outside the asset folder or behind a link | Error |
| A program logo that is not `.svg`, or a Windows icon that is not a complete `.ico` | Error |
| A company logo for documents that is neither a safe `.svg` nor a complete `.png` of at most 1 MB and 4096 × 4096 px | Error |
| SVG with anything except groups, paths and rectangles with plain numbers and `#RRGGBB` colors | Error |
| Font name that looks like a path; unlicensed family listed as its own fallback | Error |
| Font licence not confirmed | Warning, and the fallback font is used |

An error blocks publication. The licence flag is a statement by the administrator, not a legal check. A damaged line in the version file is skipped, reported on the branding page and kept for inspection.

## Documents required by law

Templates change the look only. Mandatory elements of an invoice or fiscal receipt come from the jurisdiction pack, and a template that omits one must be refused. This check does not exist yet; the list of elements needs confirmation by the accountant.

## Not covered by the prototype

Upload of assets, real PDF and e-mail output, template editing, a company-specific name on the installer.

## Pictures

| | Light | Dark |
|---|---|---|
| Numatrix, overview | ![](images/numanovic-light-executive.png) | ![](images/numanovic-dark-executive.png) |
| Numatrix, components | ![](images/numanovic-light-components.png) | ![](images/numanovic-dark-components.png) |
| NexORIS, overview | ![](images/nexoris-light-executive.png) | ![](images/nexoris-dark-executive.png) |

More: [splash](images/numanovic-light-splash.png), [sign-in](images/numanovic-light-login.png), [dialog](images/numanovic-dark-dialog.png), notification [light](images/numanovic-light-notification.png) and [dark](images/numanovic-dark-notification.png), menu [light](images/numanovic-light-menu.png) and [dark](images/numanovic-dark-menu.png), [branding page](images/numanovic-light-branding.png), [documents page](images/numanovic-light-document.png), [invoice](images/numanovic-light-invoice.png), [daily report](images/numanovic-light-report.png), [NexORIS components](images/nexoris-light-components.png).

The pictures were made with Wine and a substitute for Segoe UI, so letter shapes of NexORIS differ slightly on Windows. The dark halo around windows with transparent corners comes from Wine.
