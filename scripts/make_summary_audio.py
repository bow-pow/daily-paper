"""
Make full-summary audio on request.

A paper page's "Make audio" button opens a GitHub issue titled
"Audio: <arXiv ID>". The summary-audio workflow then runs this script, which:

  1. finds every open "Audio:" issue opened by the repo owner,
  2. reads that paper's full summary from its page in site/archive/,
  3. voices it with the same voice as the brief (edge-tts, Ava),
  4. saves site/audio/summary-<id>.mp3, comments on the issue and closes it.

The page checks for that file and shows a play button once it exists.

Usage:
    python scripts/make_summary_audio.py --from-issues   # in GitHub Actions
    python scripts/make_summary_audio.py 2605.31477      # one paper, locally
"""

from __future__ import annotations

import html
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from build import synthesize_brief_audio  # noqa: E402

SITE = ROOT / "site"
ARCHIVE = SITE / "archive"
AUDIO_DIR = SITE / "audio"

# New-style (2605.31477) and old-style (math/0601001) arXiv IDs
ARXIV_ID_RE = re.compile(r"\b(\d{4}\.\d{4,5}|[a-z\-]+(?:\.[A-Z]{2})?/\d{7})(?:v\d+)?\b")


def audio_filename(arxiv_id: str) -> str:
    """Must match summaryAudioUrl() in scripts/template.html."""
    return "summary-" + re.sub(r"[^A-Za-z0-9.\-]", "_", arxiv_id) + ".mp3"


def find_page(arxiv_id: str) -> Path | None:
    marker = f"arXiv:{arxiv_id}</span>"
    for p in sorted(ARCHIVE.glob("*.html"), reverse=True):
        if p.name == "index.html":
            continue
        if marker in p.read_text(encoding="utf-8", errors="ignore"):
            return p
    return None


def summary_text(page_html: str) -> tuple[str, str]:
    """Return (title, speakable summary) from a paper page."""
    t = re.search(r'<h1 class="paper-title">(.*?)</h1>', page_html, re.S)
    title = html.unescape(re.sub(r"<[^>]+>", "", t.group(1))).strip() if t else ""

    m = re.search(r'<div class="deep-body">(.*?)</div>\s*</details>', page_html, re.S)
    if not m:
        return title, ""
    body = m.group(1)
    parts = []
    for tag, inner in re.findall(r"<(h3|p)\b[^>]*>(.*?)</\1>", body, re.S):
        text = html.unescape(re.sub(r"<[^>]+>", "", inner))
        text = re.sub(r"\s+", " ", text).strip()
        if not text:
            continue
        if tag == "h3":
            # Headings are often in capitals; read them as a short sentence.
            text = text[0].upper() + text[1:].lower()
            if not text.endswith((".", "?", "!")):
                text += "."
        parts.append(text)
    return title, "\n\n".join(parts)


def make_audio(arxiv_id: str) -> tuple[bool, str]:
    """Create the MP3 for one paper. Returns (ok, message for the issue)."""
    out = AUDIO_DIR / audio_filename(arxiv_id)
    if out.exists():
        return True, f"Audio for {arxiv_id} already exists."
    page = find_page(arxiv_id)
    if page is None:
        return False, f"Couldn't find a page for arXiv:{arxiv_id} in the archive."
    title, text = summary_text(page.read_text(encoding="utf-8"))
    if not text:
        return False, f"The page for arXiv:{arxiv_id} has no full summary to read."

    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    intro = f"Full summary of: {title}.\n\n" if title else ""
    if not synthesize_brief_audio(intro + text, out):
        out.unlink(missing_ok=True)
        return False, "The voice service failed. Reopen this issue to try again."
    size_mb = out.stat().st_size / 1_000_000
    return True, (f"Done: the full-summary audio for **{title or arxiv_id}** is ready "
                  f"({size_mb:.1f} MB). It appears on the paper's page once this deploy finishes, "
                  f"usually within a couple of minutes.")


def gh(*args: str) -> str:
    return subprocess.run(["gh", *args], check=True, capture_output=True, text=True).stdout


def from_issues() -> int:
    owner = os.environ.get("REPO_OWNER", "")
    issues = json.loads(gh("issue", "list", "--state", "open", "--limit", "50",
                           "--json", "number,title,body,author"))
    requests = [
        i for i in issues
        if i["title"].strip().lower().startswith("audio")
        and (not owner or i["author"]["login"].lower() == owner.lower())
    ]
    if not requests:
        print("No open audio requests.")
        return 0

    for issue in requests:
        m = ARXIV_ID_RE.search(issue["title"]) or ARXIV_ID_RE.search(issue.get("body") or "")
        if not m:
            msg = "Couldn't find an arXiv ID in this request. The title should look like `Audio: 2605.31477`."
            ok = False
        else:
            print(f"#{issue['number']}: making audio for {m.group(1)}")
            ok, msg = make_audio(m.group(1))
        print("  " + msg)
        num = str(issue["number"])
        gh("issue", "comment", num, "--body", msg)
        if ok:
            gh("issue", "close", num)
    return 0


def main() -> int:
    if len(sys.argv) > 1 and sys.argv[1] == "--from-issues":
        return from_issues()
    if len(sys.argv) > 1:
        ok, msg = make_audio(sys.argv[1])
        print(msg)
        return 0 if ok else 1
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main())
