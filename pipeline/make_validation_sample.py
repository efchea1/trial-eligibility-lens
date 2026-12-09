"""Draw a random sample of trials for hand-labelling.

Writes data/validation/{slug}_sample.csv with the criteria text, the
classifier's answer for each category (pred_*), and empty human_* columns.
Fill each human_* cell with 1 (the trial excludes this group) or 0, without
looking at the pred_* columns first, then run score_validation.py.
"""
from __future__ import annotations

import argparse
import csv
import json
import random
from pathlib import Path

from leftout.classify import CATEGORIES
from leftout.fetch import load

DATA = Path(__file__).resolve().parent.parent / "data"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--slug", required=True)
    ap.add_argument("--n", type=int, default=30)
    ap.add_argument("--seed", type=int, default=2026)
    args = ap.parse_args()

    rows = [r for r in json.loads((DATA / "trials" / f"{args.slug}.json").read_text()) if r["has_sections"]]
    raw = {s["protocolSection"]["identificationModule"]["nctId"]: s for s in load(DATA / "raw" / f"{args.slug}.json.gz")}
    random.Random(args.seed).shuffle(rows)
    sample = rows[: args.n]

    out = DATA / "validation" / f"{args.slug}_sample.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["nct_id", "url", "max_age", "criteria"]
                   + [f"human_{c}" for c in CATEGORIES] + [f"pred_{c}" for c in CATEGORIES])
        for r in sample:
            elig = raw[r["nct_id"]]["protocolSection"]["eligibilityModule"]
            w.writerow([r["nct_id"], f"https://clinicaltrials.gov/study/{r['nct_id']}", elig.get("maximumAge", ""),
                        elig.get("eligibilityCriteria", "")]
                       + [""] * len(CATEGORIES)
                       + [int(r["findings"][c]["present"]) for c in CATEGORIES])
    print(f"wrote {out} ({len(sample)} trials)")


if __name__ == "__main__":
    main()
