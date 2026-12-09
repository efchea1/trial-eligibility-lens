"""Pick example evidence sentences for the app.

For each condition and each category, chooses up to --n trials at random
(fixed --seed, so the choice is reproducible and not hand-picked) from the
trials with readable criteria that the classifier flagged, and writes
app/public/data/examples/{slug}.json with each trial's ID, title and the
first sentence the classifier matched (cut to --max-chars).

Run by hand for now; the weekly refresh does not regenerate these files.
--data-date records which data pull the examples come from, for the app.

    python make_app_examples.py --data-date 2026-12-08
"""
from __future__ import annotations

import argparse
import json
import random
import re
from pathlib import Path

from leftout.classify import AGE_TEXT_UPPER, CATEGORIES, PATTERNS

ROOT = Path(__file__).resolve().parent.parent
SLUGS = ["lung-cancer", "heart-failure", "type-2-diabetes", "alzheimers", "depression"]
# The classifier records the registry's structured maximum age as "maximumAge: 70 Years".
MAX_AGE_FIELD = re.compile(r"^maximumAge:\s*(.+)$")


def unescape(text: str) -> str:
    """Drop the backslashes ClinicalTrials.gov puts before punctuation (\\< \\> \\[ ...)."""
    return re.sub(r"\\([\\`*_{}\[\]()#+\-.!<>|~^=])", r"\1", text)


def tidy(text: str) -> str:
    return " ".join(unescape(text).split())


def find_match(cat: str, text: str) -> re.Match | None:
    """The earliest place in text where the classifier's own patterns for cat match."""
    pats = [AGE_TEXT_UPPER] if cat == "age_upper" else PATTERNS[cat]
    hits = [m for p in pats if (m := p.search(text))]
    return min(hits, key=lambda m: m.start()) if hits else None


def window(text: str, start: int, end: int, max_chars: int) -> str:
    """At most max_chars of text that include text[start:end], cut at spaces, with … at cut ends."""
    if len(text) <= max_chars:
        return text
    room = max_chars - 2 - (end - start)          # 2: room for the "…" marks
    lo = max(0, start - max(room, 0) // 3)          # keep about a third of the room before the match
    hi = min(len(text), lo + max_chars - 2)
    lo = max(0, min(lo, hi - (max_chars - 2)))
    if lo > 0 and " " in text[lo:start]:
        lo = text.index(" ", lo) + 1
    if hi < len(text) and " " in text[end:hi]:
        hi = text.rindex(" ", end, hi)
    return ("…" if lo > 0 else "") + text[lo:hi].strip() + ("…" if hi < len(text) else "")


def show(cat: str, evidence: str, max_chars: int) -> str:
    """The evidence as shown in the app: the registry age field in words, or a window round the match."""
    text = tidy(evidence)
    m = MAX_AGE_FIELD.match(text)
    if cat == "age_upper" and m:
        return f"Maximum age (registry field): {m.group(1).lower()}"
    hit = find_match(cat, text)
    start, end = (hit.start(), hit.end()) if hit else (0, 0)
    return window(text, start, end, max_chars)


def pick(rows: list[dict], n: int, seed: int, max_chars: int) -> dict[str, list[dict]]:
    """Up to n random flagged trials per category, each with its first evidence sentence."""
    rng = random.Random(seed)
    out = {}
    for c in CATEGORIES:
        pool = [r for r in rows if r["has_sections"] and r["findings"][c]["present"] and r["findings"][c]["evidence"]]
        chosen = rng.sample(pool, min(n, len(pool)))
        out[c] = [{"nct_id": r["nct_id"], "title": r.get("title") or "",
                   "sentence": show(c, r["findings"][c]["evidence"][0], max_chars)} for r in chosen]
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-date", required=True, help="date of the data pull the trials files come from, YYYY-MM-DD")
    ap.add_argument("--n", type=int, default=5)
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--max-chars", type=int, default=400)
    ap.add_argument("--slug", action="append", help="limit to these conditions (default: all five)")
    args = ap.parse_args()

    out_dir = ROOT / "app" / "public" / "data" / "examples"
    out_dir.mkdir(parents=True, exist_ok=True)
    for slug in args.slug or SLUGS:
        rows = json.loads((ROOT / "data" / "trials" / f"{slug}.json").read_text(encoding="utf-8"))
        data = {"data_date": args.data_date, "seed": args.seed, "n_per_category": args.n,
                "categories": pick(rows, args.n, args.seed, args.max_chars)}
        p = out_dir / f"{slug}.json"
        p.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"wrote {p} ({p.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
