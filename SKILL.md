---
name: a11y-audit
description: Audit web interfaces for accessibility (a11y) defects against WCAG 2.2 Level AA and produce a prioritized, fix-oriented report. Use this whenever the user shares HTML, JSX/TSX, Vue, Svelte, or other frontend markup and mentions accessibility, a11y, WCAG, screen readers, ADA, Section 508, or EN 301 549 — or asks to review, audit, check, or fix a page, component, or site for accessibility. Also use it proactively when reviewing frontend code that has obvious accessibility problems (images without alt text, form fields with no label, low color contrast, missing lang attribute), even if the user never says the word "accessibility".
---

# Accessibility (a11y) Audit

Audit frontend markup against **WCAG 2.2 Level AA** and return a report a developer can act on: each issue mapped to a success criterion, ranked by severity, with the exact location and a concrete fix.

The goal is not to dump every possible warning. It is to find the issues that actually block disabled users — missing text alternatives, unlabeled controls, insufficient contrast, broken keyboard access, missing structure — and tell the developer precisely how to fix them.

## Core principle: deterministic checks by script, judgment by you

Two kinds of accessibility problems exist, and they need different tools:

1. **Mechanically detectable** (an image has no `alt` attribute, an input has no label, a contrast ratio is below 4.5:1). Run `scripts/audit.py`. Do **not** eyeball these — the script is faster and does not miss things or hallucinate line numbers.
2. **Requires human judgment** (is the alt text *meaningful*? does the focus order match the visual order? is the link purpose clear *in context*?). The script cannot judge these. You do, using `references/wcag-checklist.md`.

A good audit always uses both. Reporting only what the script found misses half the picture; reviewing by hand only is slow and unreliable for the mechanical part.

## Workflow

### 1. Identify and locate the input

- **File(s) on disk** (`.html`, `.htm`, `.jsx`, `.tsx`, `.vue`, `.svelte`): note the path(s). This is the normal case — go to step 2.
- **Markup pasted into the conversation**: save it to a temp file (e.g. `/tmp/a11y_input.html`) so the script can run on it.
- **A live URL**: you generally cannot fetch and render it here. Audit the source markup if the user can paste it; otherwise audit what you can see and clearly state that a live-DOM audit (post-JavaScript) was not performed.

### 2. Run the deterministic checker

```bash
python3 scripts/audit.py <path-to-file-or-directory>
```

Useful flags:
- `--json` — machine-readable output (use when you want to post-process or sort findings yourself).
- `--level A` — restrict to Level A criteria only (default audits A **and** AA).

The script is **zero-dependency** (Python 3 standard library only), so it runs anywhere without `pip install`. It reports, per finding: severity, WCAG success criterion + level, the file and line, the offending element, and a suggested fix. For `.jsx`/`.tsx` it understands `className`/`htmlFor` and treats dynamic attributes like `alt={caption}` as present (so it will not raise false positives on them).

### 3. Do the judgment review the script cannot

Read `references/wcag-checklist.md` and work through its **"Requires human review"** section against the markup. The high-value judgment checks:

- **Alt text quality** — the script confirms `alt` *exists*; you confirm it is *useful*. `alt="image"` or `alt="DSC_0042.jpg"` passes the script but fails the user. Decorative images should have `alt=""` (empty), not a description.
- **Link and button purpose** — "click here" / "read more" / "learn more" are flagged as warnings, but you judge whether each link's purpose is clear from its text or immediate context (2.4.4).
- **Reading and focus order** — does the DOM order match the intended reading order? Will a keyboard user reach things in a sensible sequence (2.4.3)? CSS can reorder things visually away from the DOM order — watch for `order`, `flex-direction: row-reverse`, absolute positioning.
- **Meaningful sequence & structure** — are headings used for structure or just for big text (1.3.1)? Is a list marked up as a list?
- **Error identification** — for forms, are errors described in text (not color alone) and programmatically associated (3.3.1, 3.3.3)?
- **Content that conveys meaning by color alone** (1.4.1) — e.g. "required fields are red" with no other indicator.

### 4. Write the report

ALWAYS use this exact structure:

```markdown
# Accessibility Audit — [target name]

**Standard:** WCAG 2.2 Level AA
**Scope:** [files / components audited; note if live-DOM/JS was not evaluated]
**Result:** [N] blockers · [N] warnings · [N] advisories

## Blockers (must fix)
Issues that prevent disabled users from completing tasks.

### [SC 1.1.1] Non-text Content — Level A
- **Where:** `src/Header.jsx:42` — `<img src="logo.png">`
- **Problem:** Image has no text alternative, so screen reader users get nothing.
- **Fix:** Add `alt="Acme Corp home"`. If decorative, use `alt=""`.

## Warnings (should fix)
Real problems, or things that are very likely problems pending human confirmation.

## Advisories (best practice)
Improvements that aren't strict WCAG failures.

## Manual checks still required
These cannot be verified from static markup — list them so the team knows the audit is not complete without them:
- [ ] Keyboard-only walkthrough (Tab/Shift+Tab/Enter/Esc) of every interactive element
- [ ] Screen reader pass (NVDA/JAWS on Windows, VoiceOver on macOS/iOS)
- [ ] 200% zoom / 400% reflow with no loss of content or function (1.4.10)
- [ ] Focus visible on every interactive element (2.4.7)
- [ ] Motion/animation respects `prefers-reduced-motion` (2.3.3)
```

### 5. Offer the fixes, don't silently apply them

If the user asks you to fix the issues, do it. Otherwise present the report and offer. When you do fix, change only what the finding describes — don't refactor unrelated code, and preserve existing behavior and styling intent.

## Severity definitions

- **Blocker** — a disabled user cannot perceive or operate something (no alt on an informative image, an unlabeled control, contrast below threshold on meaningful text, a keyboard trap, an interactive element not reachable by keyboard).
- **Warning** — likely a real failure, or a failure pending one piece of human judgment (vague link text, a skipped heading level, a positive `tabindex`).
- **Advisory** — good practice that isn't itself a WCAG 2.2 AA failure (single `<h1>` per page, `target="_blank"` notice, redundant ARIA roles).

## Scope and honest limits

State these in the report so no one mistakes the audit for full coverage:

- This is a **static-markup** audit. It does not execute JavaScript, so dynamically rendered content, live ARIA state changes, focus management in modals/menus, and SPA route changes are **not** evaluated.
- Automated checks catch roughly **a third to a half** of WCAG issues at best. The "Manual checks still required" list is not optional boilerplate — it is the rest of the audit.
- Contrast is only checked where both foreground and background colors are resolvable from inline styles or simple CSS; colors set in external stylesheets, via classes, or by JS are not seen and must be checked manually.
- This skill assists; it does not certify legal compliance (ADA, Section 508, EAA/EN 301 549). Say so if the user frames it as a compliance sign-off.

## Reference

`references/wcag-checklist.md` — the WCAG 2.2 Level A/AA success criteria this skill targets, what each script check maps to, and the full "Requires human review" list. Read it before the step-3 judgment review, and consult it whenever you need the precise wording or intent of a criterion.
