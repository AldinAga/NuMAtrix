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

## Profile format

A company profile is a JSON Merge Patch (RFC 7396) over the defaults:

- an omitted value is inherited, so product improvements reach every company;
- `null` removes the inherited value;
- anything else replaces it.

| Group | Content |
|---|---|
| `identity` | Product, edition and company name, attribution, taglines per language |
| `assets` | Logos, icons, splash and sign-in images |
| `palette`, `themes` | Brand colors; 12 tokens each for the light and the dark theme |
| `typography` | Family, licence confirmation, fallbacks |
| `splash`, `login`, `windowTitle`, `dashboard` | Wording, with placeholders |
| `documents` | Report header and footer, invoice, contract and e-mail template, signature, logo in PDF |
| `moduleNames` | Exceptions to the name built as product + module |
| `support`, `website`, `copyright` | Contact and legal line |

Placeholders: `{product}`, `{edition}`, `{company}`, `{attribution}`, `{tagline}`, `{module}`, `{page}`, `{pages}`.

## Validation

| Rule | Result |
|---|---|
| Unknown or missing value, wrong type, color not `#RRGGBB` | Error |
| Text below 4.5:1, controls and focus below 3:1 (WCAG AA) | Error |
| `NexORIS`, `Numatrix` or `NUMANOVIĆ` written with other capitalization | Error |
| Unknown placeholder | Error |
| Asset missing, outside the asset folder, or not `svg`, `png`, `ico` | Error |
| SVG with script, link, style, embedded content or DTD | Error |
| Font licence not confirmed | Warning, and the fallback font is used |

An error blocks publication. The licence flag is a statement by the administrator, not a legal check.

## Documents required by law

Templates change the look only. Mandatory elements of an invoice or fiscal receipt come from the jurisdiction pack, and a template that omits one must be refused. This check does not exist yet; the list of elements needs confirmation by the accountant.

## Not covered by the prototype

Splash screen, upload of assets, PNG content checks, real PDF and e-mail output, template editing, and translated validation messages.

## Pictures

| NexORIS | Numatrix |
|---|---|
| ![](images/nexoris-light-executive.png) | ![](images/numanovic-light-executive.png) |
| ![](images/nexoris-dark-executive.png) | ![](images/numanovic-dark-executive.png) |

Branding page and sample document: [page](images/numanovic-light-branding.png), [document](images/numanovic-light-document.png). The pictures were made with Wine and a substitute for Segoe UI, so letter shapes differ slightly on Windows.
