# a11y-audit

A Claude skill that audits web interfaces for accessibility (a11y) defects against **WCAG 2.2 Level AA** and returns a prioritized, fix-oriented report.

It pairs a **zero-dependency static checker** (for the issues a machine can detect reliably) with a **structured human-judgment review** (for the issues only a person can judge — alt-text quality, focus order, link purpose in context). The output is a report a developer can act on directly: every issue mapped to a success criterion, ranked by severity, with the exact location and a concrete fix.

## Why this skill

Asking an AI to "check accessibility" usually produces a vague paragraph. Asking it to *guess* line numbers and contrast ratios produces hallucinations. This skill fixes both: deterministic checks run as code, judgment runs against a real WCAG checklist, and the result follows a fixed report format.

## What it catches automatically

The bundled checker (`scripts/audit.py`, Python 3 standard library only) flags:

- Images / image inputs / image-map areas with no `alt` (1.1.1)
- Form controls with no programmatic label (3.3.2 / 1.3.1)
- Links and buttons with no accessible name, and generic text like "click here" (2.4.4 / 4.1.2)
- Insufficient text contrast where colors are set inline (1.4.3)
- Missing `lang` on `<html>` (3.1.1)
- Viewport zoom locks — `user-scalable=no`, `maximum-scale=1` (1.4.4 / 1.4.10)
- Skipped heading levels and missing/multiple `<h1>` (1.3.1)
- Frames/iframes with no `title` (4.1.2 / 2.4.1)
- Positive `tabindex` (2.4.3)
- Autoplaying audio/video (1.4.2)
- Duplicate `id`s that break label/ARIA associations (1.3.1 / 4.1.2)

It understands **HTML, JSX/TSX, Vue, and Svelte** — including `className`/`htmlFor`, and dynamic attributes like `alt={caption}` (treated as present, so no false positives).

## What it leaves to human review

Automated tools catch only part of WCAG. The skill explicitly drives a manual pass for: alt-text *meaningfulness*, color-only meaning (1.4.1), reading/focus order (1.3.2, 2.4.3), keyboard operability and traps (2.1.1–2.1.2), visible focus (2.4.7), reflow at 400% zoom (1.4.10), form error identification (3.3.1/3.3.3), and the new WCAG 2.2 criteria (target size 2.5.8, focus not obscured 2.4.11, accessible authentication 3.3.8, redundant entry 3.3.7). See `references/wcag-checklist.md`.

## Install

**Claude Code / agent setups** — drop the folder into your skills directory:

```bash
mkdir -p ~/.claude/skills
cp -r a11y-audit ~/.claude/skills/
```

Or for a project, place it at `.claude/skills/a11y-audit/` and commit it so your team shares it.

**Claude.ai** — upload the packaged `.skill` file in your skills settings.

## Use

Once installed, just ask in natural language:

> "Audit this component for accessibility."
> "Check `src/` for WCAG issues."
> "Is this page screen-reader friendly?"

Claude triggers the skill, runs the checker, does the judgment review, and returns the report.

You can also run the checker standalone:

```bash
python3 scripts/audit.py path/to/file-or-dir      # human-readable
python3 scripts/audit.py src/ --json              # machine-readable
python3 scripts/audit.py index.html --level A     # Level A only
```

Exit code is `1` when blockers are found, `0` otherwise — handy for CI.

## Limits (read these)

- **Static markup only.** It does not execute JavaScript, so dynamically rendered content, live ARIA state, modal focus management, and SPA route changes are not evaluated.
- **Automated checks cover roughly a third to a half of WCAG.** The manual checklist is the rest of the audit, not an afterthought.
- **Contrast** is checked only where both colors are resolvable from inline styles; colors from CSS classes, external stylesheets, or JS are not seen.
- **Not a legal compliance certification.** It assists with WCAG conformance; it does not certify ADA, Section 508, or EAA / EN 301 549 compliance. Have qualified review for legal sign-off.

## Layout

```
a11y-audit/
├── SKILL.md                      # skill instructions + report template
├── scripts/
│   └── audit.py                  # zero-dependency static checker
└── references/
    └── wcag-checklist.md         # WCAG 2.2 A/AA criteria + manual-review list
```

## License

MIT — see `LICENSE`.

## Contributing

WCAG is a moving target (2.2 is current; 3.0 is in draft). Issues and PRs welcome — especially additional deterministic checks with low false-positive rates, and corrections to criterion mappings.
