# WCAG 2.2 Level A/AA Reference Checklist

This is the working reference for the `a11y-audit` skill. It lists the success criteria the skill targets, notes which ones `scripts/audit.py` can check mechanically, and collects everything that needs human judgment in one place.

## Table of contents
1. [How to read this file](#how-to-read-this-file)
2. [Criteria the script checks](#criteria-the-script-checks)
3. [Requires human review](#requires-human-review)
4. [Quick contrast reference](#quick-contrast-reference)

---

## How to read this file

Each entry: **SC number — Name (Level)** then what a failure looks like and how to fix it. "Script" means `audit.py` detects it mechanically; "Human" means you must judge it. Many criteria are *partly* both — the script finds the obvious cases, you confirm the subtle ones.

WCAG 2.2 note: SC **4.1.1 Parsing** was removed/deprecated in WCAG 2.2. Duplicate `id`s are still worth flagging because they break `label[for]` and `aria-labelledby` associations, so the skill reports them as a warning under 1.3.1 / 4.1.2 rather than 4.1.1.

---

## Criteria the script checks

### 1.1.1 Non-text Content (A) — Script
Images, image inputs, areas, and embedded objects need a text alternative.
- **Fail:** `<img src="x.png">` with no `alt` attribute.
- **Fix:** add `alt="meaningful description"`; decorative images get `alt=""` (empty, not missing).
- **Human follow-up:** is the alt text actually meaningful? (See human-review section.)

### 1.3.1 Info and Relationships (A) — Script + Human
Structure conveyed visually must be available programmatically.
- **Script-detectable fails:** form control with no associated label; data `<table>` with no `<th>`/`scope`; skipped heading level; duplicate `id`.
- **Fix:** associate labels (`<label for>`, `aria-label`, or wrap the control); add `<th scope="col|row">`; use sequential headings; make `id`s unique.

### 1.4.3 Contrast (Minimum) (AA) — Script (partial)
Text needs ≥ 4.5:1 contrast (≥ 3:1 for large text: ≥ 24px, or ≥ 18.66px bold).
- **Script:** computes the ratio only when both `color` and `background-color` are present in the element's inline `style`.
- **Human follow-up:** everything styled via CSS classes or external stylesheets — the script cannot see those colors.

### 1.4.4 Resize Text / 1.4.10 Reflow (AA) — Script (partial)
- **Script-detectable fail:** `<meta name="viewport">` containing `user-scalable=no` or `maximum-scale=1` — these block zoom.
- **Fix:** remove the zoom restriction.

### 2.4.1 Bypass Blocks (A) — Script (partial)
- **Script:** flags `<iframe>`/`<frame>` without a `title`.
- **Human:** is there a skip link / landmark structure to bypass repeated nav?

### 2.4.3 Focus Order (A) — Script (partial)
- **Script-detectable fail:** `tabindex` greater than 0 (creates a confusing, brittle tab order).
- **Fix:** use `tabindex="0"` (in order) or `-1` (programmatic focus only); never positive.

### 2.4.4 Link Purpose (In Context) (A) — Script (partial) + Human
- **Script:** warns on generic link text ("click here", "read more", "here", "learn more", "link") and on links/buttons with no accessible name at all.
- **Human:** even non-generic links may be unclear out of context.

### 3.1.1 Language of Page (A) — Script
- **Fail:** `<html>` missing a valid `lang` attribute.
- **Fix:** `<html lang="en">` (or the correct language code).

### 3.3.2 Labels or Instructions (A) — Script
- **Fail:** input/select/textarea with no label, `aria-label`, `aria-labelledby`, `title`, or wrapping `<label>`.
- **Fix:** provide a visible, programmatically associated label. Placeholder text is **not** a label.

### 4.1.2 Name, Role, Value (A) — Script + Human
- **Script-detectable fails:** button/link/control with no accessible name; `<a>` with no `href` used as a control; iframe with no title.
- **Human:** custom widgets (`role="..."` with JS behavior) need correct roles, states (`aria-expanded`, `aria-checked`), and keyboard handling — judge these.

### 1.4.2 Audio Control (A) — Script (partial)
- **Script:** warns on `<audio autoplay>` / `<video autoplay>` (autoplaying sound > 3s needs a pause/stop control).

---

## Requires human review

The script cannot judge any of the following. Work through them in step 3 of the audit.

**Text alternatives & media**
- [ ] Alt text is meaningful and conveys the image's purpose, not `alt="image"`, a filename, or a redundant caption. Decorative images use `alt=""`.
- [ ] Complex images (charts, diagrams) have a longer description nearby or via `aria-describedby`.
- [ ] Video has captions (1.2.2, A) and audio description where needed (1.2.5, AA); audio has a transcript (1.2.1, A).

**Structure & meaning**
- [ ] Headings describe their sections and nest logically (don't pick a level for its font size).
- [ ] Lists, quotes, and tables use real semantic elements, not styled `<div>`s.
- [ ] Reading order in the DOM matches the intended/visual order (watch CSS `order`, `row-reverse`, absolute positioning) (1.3.2, A).

**Color & contrast**
- [ ] Information is never conveyed by color alone — there's also text, an icon, or a pattern (1.4.1, A).
- [ ] Contrast of text set via CSS classes / external stylesheets meets 4.5:1 (3:1 large) (1.4.3, AA).
- [ ] Non-text contrast: UI component boundaries, icons, and focus indicators meet 3:1 (1.4.11, AA).

**Keyboard & focus**
- [ ] Every interactive element is reachable and operable by keyboard alone, with no trap (2.1.1, 2.1.2, A).
- [ ] Focus is visible on every interactive element (2.4.7, AA) and not removed with `outline: none` without a replacement.
- [ ] In modals/menus, focus moves in, is contained, and returns on close (judgment + needs live testing).
- [ ] Focus is never obscured by sticky headers/footers (2.4.11 Focus Not Obscured, AA — new in 2.2).
- [ ] Dragging actions have a single-pointer alternative (2.5.7, AA — new in 2.2); targets are ≥ 24×24px or have spacing (2.5.8, AA — new in 2.2).

**Forms & errors**
- [ ] Errors are identified in text, not by color/icon alone, and associated with their field (3.3.1, A; 3.3.3, AA).
- [ ] Inputs collecting known user data have appropriate `autocomplete` (1.3.5, AA).
- [ ] No repeated authentication step relies on memory/transcription with no alternative (3.3.8 Accessible Authentication, AA — new in 2.2).
- [ ] Information entered earlier is not re-requested in the same process without an easy way to reuse it (3.3.7 Redundant Entry, A — new in 2.2).

**Motion & timing**
- [ ] Animation respects `prefers-reduced-motion` and there's no content flashing > 3×/sec (2.3.1, A; 2.3.3, AAA but good practice).
- [ ] Time limits can be turned off, adjusted, or extended (2.2.1, A).

**Responsive / zoom**
- [ ] Content reflows to a single column at 320px width / 400% zoom with no horizontal scroll or loss of function (1.4.10, AA).
- [ ] Content doesn't lose meaning when text spacing is increased (1.4.12, AA).

---

## Quick contrast reference

Contrast ratio runs from 1:1 (identical) to 21:1 (black on white).

| Text | Minimum (AA) | Enhanced (AAA) |
|------|-------------|----------------|
| Normal (< 18.66px bold / < 24px) | 4.5:1 | 7:1 |
| Large (≥ 18.66px bold or ≥ 24px) | 3:1 | 4.5:1 |
| UI components & graphics (1.4.11) | 3:1 | — |

The ratio is `(L1 + 0.05) / (L2 + 0.05)`, where L is relative luminance (lighter color = L1). `audit.py` implements this; the formula is here for when you reason about contrast manually.
