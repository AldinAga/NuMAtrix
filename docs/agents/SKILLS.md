# Installed design skills

Third-party skills in `.claude/skills/`. Files are unmodified copies; each folder keeps its MIT `LICENSE`.

| Skill | Upstream | Commit | Use here |
|---|---|---|---|
| `ui-ux-pro-max` 2.15.0 | [nextlevelbuilder/ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) | `96cb393` | Search of UX rules, styles, colours, charts, and WPF guidance with `--stack wpf` |
| `emil-design-eng` | [emilkowalski/skills](https://github.com/emilkowalski/skills) | `82d613b` | Interaction polish, as principles |
| `remove-animations` | same | `82d613b` | Finding motion that slows daily work |
| `review-animations` | same | `82d613b` | Motion review; upstream allows only a person to start it, with `/review-animations` |

## Rules
- Project documents win: `AGENTS.md`, accepted ADRs, the Numatrix brand rules and `docs/ux/`. Skill output is a suggestion. A palette or font that a skill proposes does not replace the brand.
- Pass `--stack wpf` explicitly. The other stacks, the GSAP presets and the landing page patterns are for web and mobile.
- Do not run `--persist` or `--force` without a task that allows the output files, and keep company data out of queries.
- The Emil Kowalski skills contain only CSS and JavaScript examples. Carry over the principle, not the code:

| Web | WPF |
|---|---|
| `transform`, `opacity` | `RenderTransform`, `Opacity`; not `LayoutTransform`, `Width`, `Height` or `Margin` |
| `cubic-bezier(...)` | `KeySpline` in a spline key frame, or `CubicEase` with `EaseOut` |
| `transform-origin` | `RenderTransformOrigin` |
| `prefers-reduced-motion` | `SystemParameters.ClientAreaAnimation` |

- No animation on keyboard actions, grid rows or figures: data entry is used hundreds of times a day.

## Availability
- A skill loads in sessions started from a checkout that contains it.
- Agent definitions list their tools and do not include `Skill`. Such an agent uses a skill by reading its `SKILL.md` and running its script through `Bash`.

## Omitted
- `ui-ux-pro-max`: the upstream `scripts/tests/` folder, and the sibling skills banner-design, brand, design, design-system, slides and ui-styling.
- emilkowalski/skills: the remaining skills, for example React Native, Swift and Sonner. References to `../choreograph/SKILL.md` therefore do not resolve.

## Updating
Copy the folder from a newer upstream commit, review scripts and instructions again, and update the table.
