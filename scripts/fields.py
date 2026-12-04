"""
Display name and colour key for each topic in the weekly rotation.
Used by build.py (new pages) and restyle_existing.py (past pages).
"""

from __future__ import annotations

from datetime import date

# topic_label (as in WEEKLY_TOPICS) -> (display name, colour key)
FIELDS = {
    "physics":           ("Physics", "physics"),
    "astro-ph":          ("Astrophysics", "astro"),
    "math":              ("Pure mathematics", "math"),
    "cs.AI/cs.LG":       ("AI and machine learning", "ai"),
    "gr-qc/hep-th":      ("Gravity and high-energy theory", "hep"),
    "math-applied":      ("Applied mathematics", "applied"),
    "quant-ph/cond-mat": ("Quantum and condensed matter", "quantum"),
    # Topic labels used before the November 2026 rotation change
    "cs.AI":             ("Artificial intelligence", "ai"),
    "cs.LG":             ("Machine learning", "ai"),
    "quant-ph":          ("Quantum physics", "quantum"),
    "cond-mat":          ("Condensed matter", "condmat"),
}

# Weekday (Mon=0) -> topic_label, for each rotation the site has used.
_ROTATION_OLD = ["physics", "astro-ph", "math", "cs.AI", "cs.LG", "quant-ph", "cond-mat"]
_ROTATION_NEW = ["physics", "astro-ph", "math", "cs.AI/cs.LG", "gr-qc/hep-th",
                 "math-applied", "quant-ph/cond-mat"]
_NEW_ROTATION_FROM = date(2026, 11, 25)


def field_for_label(topic_label: str) -> tuple[str, str]:
    return FIELDS.get(topic_label, ("Research", "default"))


def field_for_date(d: date) -> tuple[str, str]:
    """Best guess for pages built before the field was stored on the page."""
    rotation = _ROTATION_NEW if d >= _NEW_ROTATION_FROM else _ROTATION_OLD
    return field_for_label(rotation[d.weekday()])
