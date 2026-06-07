#!/usr/bin/env python3
"""
a11y-audit: a zero-dependency static accessibility checker.

Scans HTML / JSX / TSX / Vue / Svelte markup for mechanically detectable
WCAG 2.2 Level A/AA failures. Standard library only -- no pip install.

Usage:
    python3 audit.py <file-or-directory> [--json] [--level A]

Output: a list of findings (severity, WCAG criterion, location, fix), or JSON.

This catches the mechanical subset of WCAG. It does not execute JavaScript and
does not replace manual keyboard/screen-reader testing. See references/wcag-checklist.md.
"""

import argparse
import json
import os
import re
import sys
from html.parser import HTMLParser

# ---------------------------------------------------------------------------
# Severity levels
# ---------------------------------------------------------------------------
BLOCKER = "blocker"
WARNING = "warning"
ADVISORY = "advisory"

GENERIC_LINK_TEXT = {
    "click here", "click", "here", "read more", "more", "learn more",
    "link", "this", "this page", "details", "info",
}

# A small but useful set of CSS named colors for inline-style contrast checks.
NAMED_COLORS = {
    "black": (0, 0, 0), "white": (255, 255, 255), "red": (255, 0, 0),
    "green": (0, 128, 0), "blue": (0, 0, 255), "gray": (128, 128, 128),
    "grey": (128, 128, 128), "silver": (192, 192, 192), "yellow": (255, 255, 0),
    "orange": (255, 165, 0), "purple": (128, 0, 128), "navy": (0, 0, 128),
    "teal": (0, 128, 128), "maroon": (128, 0, 0), "olive": (128, 128, 0),
    "lime": (0, 255, 0), "aqua": (0, 255, 255), "fuchsia": (255, 0, 255),
    "lightgray": (211, 211, 211), "lightgrey": (211, 211, 211),
    "darkgray": (169, 169, 169), "darkgrey": (169, 169, 169),
    "whitesmoke": (245, 245, 245), "dimgray": (105, 105, 105),
}

INTERACTIVE_NAMEABLE = {"a", "button", "input", "select", "textarea"}
HEADING_TAGS = {"h1", "h2", "h3", "h4", "h5", "h6"}


# ---------------------------------------------------------------------------
# Color helpers (WCAG 1.4.3 contrast)
# ---------------------------------------------------------------------------
def parse_color(value):
    """Return (r, g, b) from a CSS color string, or None if unparseable."""
    if not value:
        return None
    v = value.strip().lower()
    if v in NAMED_COLORS:
        return NAMED_COLORS[v]
    m = re.fullmatch(r"#([0-9a-f]{3})", v)
    if m:
        h = m.group(1)
        return tuple(int(c * 2, 16) for c in h)
    m = re.fullmatch(r"#([0-9a-f]{6})", v)
    if m:
        h = m.group(1)
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    m = re.fullmatch(r"rgba?\(\s*([\d.]+)\s*,\s*([\d.]+)\s*,\s*([\d.]+)\s*(?:,\s*[\d.]+\s*)?\)", v)
    if m:
        return tuple(min(255, int(float(m.group(i)))) for i in (1, 2, 3))
    return None


def _luminance(rgb):
    def chan(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (chan(x) for x in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(fg, bg):
    l1, l2 = _luminance(fg), _luminance(bg)
    lighter, darker = max(l1, l2), min(l1, l2)
    return (lighter + 0.05) / (darker + 0.05)


def style_props(style_value):
    """Parse an inline style attribute into a {prop: value} dict."""
    props = {}
    if not style_value:
        return props
    for decl in style_value.split(";"):
        if ":" in decl:
            k, val = decl.split(":", 1)
            props[k.strip().lower()] = val.strip()
    return props


# ---------------------------------------------------------------------------
# Parser
# ---------------------------------------------------------------------------
class A11yParser(HTMLParser):
    def __init__(self, path):
        super().__init__(convert_charrefs=True)
        self.path = path
        self.findings = []
        self.seen_ids = {}
        self.html_seen = False
        self.html_has_lang = False
        self.h1_count = 0
        self.last_heading_level = 0
        # text-capture state for the currently open nameable element
        self._open_stack = []  # list of (tag, attrs_dict, line, text_accum_index)
        self._text_buffers = {}

    def _add(self, severity, sc, level, line, element, problem, fix):
        self.findings.append({
            "severity": severity,
            "criterion": sc,
            "level": level,
            "file": self.path,
            "line": line,
            "element": element,
            "problem": problem,
            "fix": fix,
        })

    @staticmethod
    def _norm_attrs(attrs):
        """Normalize attrs: lowercase keys, map JSX className/htmlFor."""
        d = {}
        for k, v in attrs:
            k = k.lower()
            if k == "classname":
                k = "class"
            elif k == "htmlfor":
                k = "for"
            d[k] = v if v is not None else ""
        return d

    @staticmethod
    def _has_accessible_name_attr(a):
        return bool(a.get("aria-label") or a.get("aria-labelledby") or a.get("title"))

    @staticmethod
    def _snippet(tag, a):
        parts = [tag]
        for key in ("id", "class", "href", "src", "type", "role", "name"):
            if key in a and a[key] not in ("", None):
                val = a[key]
                if len(val) > 30:
                    val = val[:27] + "..."
                parts.append(f'{key}="{val}"')
        return "<" + " ".join(parts) + ">"

    def handle_starttag(self, tag, attrs):
        self.handle_startendtag_common(tag, attrs, self_closing=False)

    def handle_startendtag(self, tag, attrs):
        self.handle_startendtag_common(tag, attrs, self_closing=True)

    def handle_startendtag_common(self, tag, attrs, self_closing):
        line = self.getpos()[0]
        a = self._norm_attrs(attrs)
        snip = self._snippet(tag, a)

        # duplicate id (breaks label/aria associations)
        if a.get("id"):
            iid = a["id"]
            if iid in self.seen_ids:
                self._add(WARNING, "1.3.1 / 4.1.2", "A", line, snip,
                          f'Duplicate id "{iid}" (first at line {self.seen_ids[iid]}). '
                          "Breaks label[for] and aria-labelledby associations.",
                          "Make every id unique.")
            else:
                self.seen_ids[iid] = line

        # html lang
        if tag == "html":
            self.html_seen = True
            if a.get("lang", "").strip():
                self.html_has_lang = True

        # 1.1.1 images
        if tag == "img":
            if "alt" not in a:
                self._add(BLOCKER, "1.1.1", "A", line, snip,
                          "Image has no alt attribute; screen readers announce nothing useful.",
                          'Add alt="..." describing the image, or alt="" if decorative.')
        if tag == "input" and a.get("type", "").lower() == "image" and "alt" not in a:
            self._add(BLOCKER, "1.1.1", "A", line, snip,
                      "Image button has no alt text.",
                      'Add alt="..." describing the action (e.g. alt="Search").')
        if tag == "area" and "alt" not in a:
            self._add(BLOCKER, "1.1.1", "A", line, snip,
                      "Image-map area has no alt text.", 'Add alt="...".')

        # 3.3.2 / 1.3.1 form controls need a label
        if tag in ("input", "select", "textarea"):
            itype = a.get("type", "").lower()
            if not (tag == "input" and itype in ("hidden", "submit", "button", "reset", "image")):
                has_name = (self._has_accessible_name_attr(a) or "id" in a)  # id may be targeted by label[for]; verified loosely
                # We can't see label[for] resolution perfectly in a stream, so only
                # flag when there is clearly no naming hook at all.
                if not (self._has_accessible_name_attr(a) or a.get("id")):
                    self._add(BLOCKER, "3.3.2 / 1.3.1", "A", line, snip,
                              "Form control has no programmatic label (no aria-label, no id for a <label for>).",
                              "Associate a <label for=id>, or add aria-label. Placeholder is not a label.")

        # iframe/frame title (4.1.2 / 2.4.1)
        if tag in ("iframe", "frame") and not a.get("title", "").strip():
            self._add(WARNING, "4.1.2 / 2.4.1", "A", line, snip,
                      "Frame has no title, so its purpose is not announced.",
                      'Add title="..." describing the frame content.')

        # tabindex > 0 (2.4.3)
        ti = a.get("tabindex")
        if ti is not None and ti.strip().lstrip("+").isdigit() and int(ti) > 0:
            self._add(WARNING, "2.4.3", "A", line, snip,
                      f'Positive tabindex ({ti}) creates a fragile, confusing tab order.',
                      'Use tabindex="0" or rely on natural DOM order; "-1" for programmatic focus only.')

        # <a> with no href used as a control (4.1.2)
        if tag == "a" and "href" not in a:
            self._add(ADVISORY, "4.1.2", "A", line, snip,
                      "Anchor with no href is not keyboard-focusable or operable as a link.",
                      "Add href, or use <button> if it triggers an action.")

        # autoplay audio/video (1.4.2)
        if tag in ("audio", "video") and "autoplay" in a:
            self._add(WARNING, "1.4.2", "A", line, snip,
                      "Media autoplays; autoplaying audio over 3s with no control is a barrier.",
                      "Remove autoplay, or provide a visible pause/stop/mute control.")

        # viewport zoom lock (1.4.4)
        if tag == "meta" and a.get("name", "").lower() == "viewport":
            content = a.get("content", "").lower()
            if "user-scalable=no" in content or re.search(r"maximum-scale\s*=\s*1(\.0)?\b", content):
                self._add(BLOCKER, "1.4.4 / 1.4.10", "AA", line, snip,
                          "Viewport disables zoom (user-scalable=no or maximum-scale=1).",
                          "Remove the zoom restriction so users can magnify text.")

        # heading order (1.3.1)
        if tag in HEADING_TAGS:
            level = int(tag[1])
            if tag == "h1":
                self.h1_count += 1
            if self.last_heading_level and level > self.last_heading_level + 1:
                self._add(WARNING, "1.3.1", "A", line, snip,
                          f"Heading level jumps from h{self.last_heading_level} to h{level}, skipping a level.",
                          "Use sequential heading levels so structure is conveyed correctly.")
            self.last_heading_level = level

        # inline contrast (1.4.3)
        props = style_props(a.get("style", ""))
        fg = parse_color(props.get("color"))
        bg = parse_color(props.get("background-color") or props.get("background"))
        if fg and bg:
            ratio = contrast_ratio(fg, bg)
            if ratio < 4.5:
                self._add(WARNING, "1.4.3", "AA", line, snip,
                          f"Inline text contrast is {ratio:.2f}:1 (needs 4.5:1, or 3:1 for large text).",
                          "Darken text or lighten background until contrast is at least 4.5:1.")

        # track nameable elements to inspect their text on close
        if tag in INTERACTIVE_NAMEABLE and not self_closing:
            self._open_stack.append({"tag": tag, "attrs": a, "line": line, "snip": snip, "text": []})

    def handle_data(self, data):
        if self._open_stack and data.strip():
            self._open_stack[-1]["text"].append(data.strip())

    def handle_endtag(self, tag):
        if self._open_stack and self._open_stack[-1]["tag"] == tag:
            frame = self._open_stack.pop()
            a = frame["attrs"]
            text = " ".join(frame["text"]).strip()
            line, snip = frame["line"], frame["snip"]
            named = bool(text) or self._has_accessible_name_attr(a)

            if tag in ("a", "button"):
                if not named:
                    self._add(BLOCKER, "2.4.4 / 4.1.2", "A", line, snip,
                              f"<{tag}> has no accessible name (no text and no aria-label).",
                              "Add visible text, or aria-label if it's icon-only.")
                elif text.lower() in GENERIC_LINK_TEXT:
                    self._add(WARNING, "2.4.4", "A", line, snip,
                              f'Link/button text "{text}" does not describe its purpose out of context.',
                              "Use descriptive text (e.g. \"Download the 2026 report\") or add aria-label.")

    def error(self, message):  # py<3.10 compatibility; HTMLParser.error is deprecated
        pass


# ---------------------------------------------------------------------------
# Driving logic
# ---------------------------------------------------------------------------
def audit_file(path):
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            content = f.read()
    except OSError as e:
        return [{"severity": WARNING, "criterion": "-", "level": "-", "file": path,
                 "line": 0, "element": "-", "problem": f"Could not read file: {e}", "fix": "-"}]

    parser = A11yParser(path)
    parser.feed(content)

    # page-level checks after parse
    if parser.html_seen and not parser.html_has_lang:
        parser._add(BLOCKER, "3.1.1", "A", 1, "<html>",
                    "Document has no valid lang attribute on <html>.",
                    'Add lang, e.g. <html lang="en">.')
    if parser.html_seen and parser.h1_count == 0:
        parser._add(ADVISORY, "1.3.1", "A", 1, "<html>",
                    "No <h1> found; the page/document has no top-level heading.",
                    "Add a single descriptive <h1>.")
    if parser.h1_count > 1:
        parser._add(ADVISORY, "1.3.1", "A", 1, "-",
                    f"{parser.h1_count} <h1> elements found.",
                    "Prefer a single <h1> per page for a clear document outline.")
    return parser.findings


def gather_files(target):
    exts = (".html", ".htm", ".jsx", ".tsx", ".vue", ".svelte", ".xhtml")
    if os.path.isfile(target):
        return [target]
    out = []
    for root, dirs, files in os.walk(target):
        dirs[:] = [d for d in dirs if d not in ("node_modules", ".git", "dist", "build")]
        for fn in files:
            if fn.lower().endswith(exts):
                out.append(os.path.join(root, fn))
    return sorted(out)


SEVERITY_ORDER = {BLOCKER: 0, WARNING: 1, ADVISORY: 2}
SEVERITY_LABEL = {BLOCKER: "BLOCKER", WARNING: "WARNING", ADVISORY: "ADVISORY"}


def main():
    ap = argparse.ArgumentParser(description="Static WCAG 2.2 A/AA accessibility checker.")
    ap.add_argument("target", help="File or directory to audit.")
    ap.add_argument("--json", action="store_true", help="Output findings as JSON.")
    ap.add_argument("--level", choices=["A", "AA"], default="AA",
                    help="Highest conformance level to report (default AA reports A and AA).")
    args = ap.parse_args()

    files = gather_files(args.target)
    if not files:
        print(f"No auditable markup files found at: {args.target}", file=sys.stderr)
        sys.exit(2)

    findings = []
    for fp in files:
        findings.extend(audit_file(fp))

    if args.level == "A":
        findings = [f for f in findings if f["level"] in ("A", "-")]

    findings.sort(key=lambda f: (SEVERITY_ORDER.get(f["severity"], 9), f["file"], f["line"]))

    if args.json:
        print(json.dumps({"files_scanned": len(files), "findings": findings}, indent=2))
        return

    counts = {BLOCKER: 0, WARNING: 0, ADVISORY: 0}
    for f in findings:
        counts[f["severity"]] = counts.get(f["severity"], 0) + 1

    print(f"\nAccessibility audit — {len(files)} file(s) scanned, target standard WCAG 2.2 Level {args.level}")
    print(f"{counts[BLOCKER]} blocker(s) · {counts[WARNING]} warning(s) · {counts[ADVISORY]} advisory(ies)\n")

    if not findings:
        print("No mechanically detectable issues found. Manual review is still required "
              "(keyboard, screen reader, zoom) — automated checks cover only part of WCAG.\n")
        return

    for f in findings:
        print(f"[{SEVERITY_LABEL[f['severity']]}] SC {f['criterion']} (Level {f['level']})")
        print(f"  {f['file']}:{f['line']}  {f['element']}")
        print(f"  Problem: {f['problem']}")
        print(f"  Fix:     {f['fix']}\n")

    print("Reminder: this is a static-markup audit. It does not run JavaScript and does not "
          "replace manual keyboard and screen-reader testing.\n")
    if counts[BLOCKER] > 0:
        sys.exit(1)


if __name__ == "__main__":
    try:
        main()
    except BrokenPipeError:
        # Output was piped to a command that closed early (e.g. `| head`).
        try:
            sys.stdout.close()
        except Exception:
            pass
        sys.exit(0)
