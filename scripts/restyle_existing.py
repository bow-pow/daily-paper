"""
Re-render already-published pages (site/index.html and site/archive/*.html)
with the current scripts/template.html, keeping their content as-is.

Run this after changing the template so past pages pick up the new look:
    python scripts/restyle_existing.py
    python scripts/build_archive_index.py
"""

from __future__ import annotations

import re
import sys
from datetime import date, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fields import field_for_date  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
TEMPLATE = (ROOT / "scripts" / "template.html").read_text(encoding="utf-8")


def grab(pattern: str, html: str, default: str | None = None) -> str:
    m = re.search(pattern, html, re.S)
    if m:
        return m.group(1).strip()
    if default is None:
        raise ValueError(f"pattern not found: {pattern[:60]}")
    return default


def inner_block(html: str, open_tag_pattern: str) -> str:
    """Inner HTML of the first element matching open_tag_pattern (a <div> or
    <article>), walking nested tags of the same name to find its close."""
    m = re.search(open_tag_pattern, html)
    if not m:
        raise ValueError(f"block not found: {open_tag_pattern}")
    tag = re.match(r"<(\w+)", m.group(0)).group(1)
    start = m.end()
    depth = 1
    for t in re.finditer(rf"<{tag}\b|</{tag}>", html[start:]):
        depth += 1 if not t.group(0).startswith("</") else -1
        if depth == 0:
            return html[start:start + t.start()].strip()
    raise ValueError("unbalanced block")


def guess_field(path: Path, today_label: str) -> tuple[str, str]:
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", path.stem)
    if m:
        d = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    else:
        try:
            d = datetime.strptime(today_label, "%A, %B %d, %Y").date()
        except ValueError:
            return ("Research", "default")
    return field_for_date(d)


def restyle(path: Path, root: str) -> None:
    html = path.read_text(encoding="utf-8")
    values = {
        "TITLE":        grab(r'<h1 class="paper-title">(.*?)</h1>', html),
        "AUTHORS":      grab(r'<div class="authors">(.*?)</div>', html, ""),
        "ARXIV_ID":     grab(r'<span class="arxiv-id">arXiv:(.*?)</span>', html),
        "CATEGORIES":   grab(r'<span>([^<]*)</span>\s*<span>Submitted', html, ""),
        "PUBLISHED":    grab(r'<span>Submitted (.*?)</span>', html, ""),
        "TODAY_LABEL":  grab(r'<div class="date">(.*?)</div>', html, ""),
        "GENERATED_AT": grab(r'<span>Generated (.*?)</span>', html, ""),
        "ABS_URL":      grab(r'<a[^>]*href="([^"]+)"[^>]*>(?:arXiv abstract|View on arXiv)', html),
        "PDF_URL":      grab(r'<a[^>]*href="([^"]+)"[^>]*>(?:<svg.*?</svg>)?(?:Full|Open) PDF', html),
        "TITLE_JS":     grab(r'title:\s*"((?:[^"\\]|\\.)*)"', html),
        "AUDIO_URL":    grab(r'audioUrl:\s*"((?:[^"\\]|\\.)*)"', html, ""),
        "BRIEF_HTML":   inner_block(html, r'<(?:div|article) class="brief" id="brief">'),
        "DEEP_HTML":    inner_block(html, r'<div class="deep-body">'),
        "ROOT":         root,
    }
    fm = re.search(r'<body data-field="([^"]*)">.*?<div class="field-name"[^>]*>(.*?)</div>', html, re.S)
    if fm and fm.group(1) != "default":
        values["FIELD_KEY"], values["FIELD"] = fm.group(1), fm.group(2).strip()
    else:
        values["FIELD"], values["FIELD_KEY"] = guess_field(path, values["TODAY_LABEL"])
    out = TEMPLATE
    for key, val in values.items():
        out = out.replace("{{" + key + "}}", val)
    if "{{" in out:
        raise ValueError("unfilled placeholder left in output")
    path.write_text(out, encoding="utf-8")


def main() -> int:
    targets = [(SITE / "index.html", "./")]
    targets += [
        (p, "../") for p in sorted((SITE / "archive").glob("*.html"))
        if p.name != "index.html"
    ]
    done, failed = 0, []
    for path, root in targets:
        if not path.exists():
            continue
        try:
            restyle(path, root)
            done += 1
        except Exception as e:  # leave that page untouched
            failed.append(f"{path.relative_to(ROOT)}: {e}")
    print(f"Restyled {done} page(s).")
    for f in failed:
        print("  skipped", f, file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
