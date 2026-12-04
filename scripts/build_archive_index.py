"""
Builds site/archive/index.html — a chronological listing of past daily pages,
grouped by month and filterable by research field.
Run after build.py each day.
"""

from __future__ import annotations

import re
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ARCHIVE_DIR = ROOT / "site" / "archive"
LIST_CSS = (ROOT / "scripts" / "list_style.css").read_text(encoding="utf-8")

TITLE_RE = re.compile(r'<h1 class="paper-title">(.*?)</h1>', re.S)
FIELD_KEY_RE = re.compile(r'<body data-field="([^"]*)"')
FIELD_NAME_RE = re.compile(r'<div class="field-name"[^>]*>(.*?)</div>', re.S)

MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]
FIELD_ORDER = ["physics", "astro", "math", "ai", "hep", "applied", "quantum", "condmat"]
FIELD_SHORT = {
    "physics": "Physics", "astro": "Astrophysics", "math": "Pure maths",
    "ai": "AI and ML", "hep": "Gravity and HEP", "applied": "Applied maths",
    "quantum": "Quantum", "condmat": "Condensed matter",
}

TABBAR = """<nav class="tabbar" aria-label="Sections">
  <a href="../" data-tab="today">
    <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 3h9l4 4v14H6z"/><path d="M9 11h7M9 15h7"/></svg>Today</a>
  <a href="./" data-tab="archive" aria-current="page">
    <svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3.5" y="4" width="17" height="5" rx="1.5"/><path d="M5 9v10a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1V9M10 13h4"/></svg>Archive</a>
  <a href="../favorites.html" data-tab="saved">
    <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3.2l2.7 5.6 6.1.8-4.5 4.2 1.1 6.1L12 17l-5.4 2.9 1.1-6.1-4.5-4.2 6.1-.8z"/></svg>Saved</a>
</nav>"""


def extract_title(html: str) -> str:
    m = TITLE_RE.search(html)
    return re.sub(r"\s+", " ", m.group(1)).strip() if m else "(untitled)"


def extract_field(html: str) -> tuple[str, str]:
    k = FIELD_KEY_RE.search(html)
    n = FIELD_NAME_RE.search(html)
    key = k.group(1) if k else "default"
    name = re.sub(r"\s+", " ", n.group(1)).strip() if n else ""
    return key, name


def _parse_stem(stem: str) -> date | None:
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})", stem)
    return date(int(m.group(1)), int(m.group(2)), int(m.group(3))) if m else None


def _sort_key(p):
    """Newest pick of the newest date first.
    Stem looks like '2026-05-15' or '2026-05-15-2' (suffix for same-day reruns).
    """
    m = re.match(r"^(\d{4}-\d{2}-\d{2})(?:-(\d+))?$", p.stem)
    if not m:
        return ("", 0)
    return (m.group(1), int(m.group(2)) if m.group(2) else 1)


def main() -> None:
    ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)
    files = sorted(
        (p for p in ARCHIVE_DIR.glob("*.html") if p.name != "index.html"),
        key=_sort_key,
        reverse=True,
    )
    rows = []
    fields_seen = set()
    current_month = None
    first_date = None
    for f in files:
        d = _parse_stem(f.stem)
        html = f.read_text(encoding="utf-8", errors="ignore")
        title = extract_title(html)
        key, name = extract_field(html)
        fields_seen.add(key)
        if d:
            first_date = d
            month = f"{MONTHS[d.month - 1]} {d.year}"
            if month != current_month:
                current_month = month
                rows.append(f'<li class="month">{month}</li>')
            when = f"{d.day} {MONTHS[d.month - 1][:3]}"
        else:
            when = f.stem
        rows.append(
            f'<li class="paper" data-field="{key}"><a href="{f.name}">'
            f'<div class="row-top"><span class="field"><span class="swatch"></span>{name}</span>'
            f'<span class="when">{when}</span></div>'
            f'<div class="title">{title}</div></a></li>'
        )
    count = len(files)

    chips = ['<button type="button" data-filter="all" aria-pressed="true">All</button>']
    for key in FIELD_ORDER:
        if key in fields_seen:
            chips.append(
                f'<button type="button" data-filter="{key}" aria-pressed="false" data-field="{key}">'
                f'<span class="swatch"></span>{FIELD_SHORT[key]}</button>'
            )

    since = f" since {MONTHS[first_date.month - 1]} {first_date.year}" if first_date else ""
    body = ''.join(rows) if rows else (
        '<li class="empty"><p>No papers yet.</p>'
        '<p class="hint">The first one appears here after tomorrow morning’s build.</p></li>'
    )

    page = f"""<!DOCTYPE html>
<html lang="en"><head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<link rel="manifest" href="../manifest.webmanifest">
<meta name="theme-color" content="#ffffff" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#111316" media="(prefers-color-scheme: dark)">
<meta name="color-scheme" content="light dark">
<link rel="icon" type="image/png" href="../icon-192.png">
<link rel="apple-touch-icon" href="../apple-touch-icon.png">
<script>if ('serviceWorker' in navigator) navigator.serviceWorker.register('../sw.js', {{ scope: '../' }});</script>
<title>Archive — One Journal A Day by Abhijeet</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Instrument+Sans:wdth,wght@75..100,400..700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.css" crossorigin="anonymous">
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.js" crossorigin="anonymous"></script>
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/contrib/auto-render.min.js" crossorigin="anonymous"></script>
<style>
{LIST_CSS}
</style></head><body>
<div class="wrap">
  <div class="topbar">
    <a class="wordmark" href="../">One Journal A Day</a>
    <nav class="topnav" aria-label="Sections">
      <a href="../">Today</a>
      <a href="./" aria-current="page">Archive</a>
      <a href="../favorites.html">Saved</a>
    </nav>
  </div>
  <h1>Archive</h1>
  <p class="subtitle">{count} papers{since}.</p>
  <div class="filters" role="group" aria-label="Filter by field">{''.join(chips)}</div>
  <ul class="list" id="list">{body}</ul>
</div>
{TABBAR}
<script>
// Draw $...$ maths in titles with KaTeX (prices like "$5" are left alone).
function renderTitleMath(root) {{
  if (!window.renderMathInElement) return;
  const re = /\\$(?!\\s)([^$\\n<>]*?[^$\\s\\\\])\\$(?!\\d)/g;
  root.querySelectorAll('.title').forEach(el => {{
    el.innerHTML = el.innerHTML.replace(re, (m, t) => '\\\\(' + t + '\\\\)');
    renderMathInElement(el, {{ delimiters: [{{ left: '\\\\(', right: '\\\\)', display: false }}], throwOnError: false }});
  }});
}}
document.addEventListener('DOMContentLoaded', () => renderTitleMath(document));
(function () {{
  const buttons = document.querySelectorAll('.filters button');
  const items = [...document.querySelectorAll('#list > li')];
  buttons.forEach(b => b.addEventListener('click', () => {{
    const f = b.dataset.filter;
    buttons.forEach(x => x.setAttribute('aria-pressed', String(x === b)));
    items.forEach(li => {{
      if (li.classList.contains('paper')) li.classList.toggle('hidden', f !== 'all' && li.dataset.field !== f);
    }});
    // Hide month headings with nothing visible under them
    items.forEach((li, i) => {{
      if (!li.classList.contains('month')) return;
      let any = false;
      for (let j = i + 1; j < items.length && !items[j].classList.contains('month'); j++) {{
        if (!items[j].classList.contains('hidden')) {{ any = true; break; }}
      }}
      li.classList.toggle('hidden', !any);
    }});
  }}));
}})();
</script>
</body></html>"""

    (ARCHIVE_DIR / "index.html").write_text(page, encoding="utf-8")
    print(f"Archive index written with {count} entries.")


if __name__ == "__main__":
    main()
