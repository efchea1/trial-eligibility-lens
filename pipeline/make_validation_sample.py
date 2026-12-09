"""Draw a random sample of trials for hand-labelling.

By default, writes data/validation/{slug}_sample.csv with the criteria text,
the classifier's answer for each category (pred_*), and empty human_* columns.
Fill each human_* cell with 1 (the trial excludes this group) or 0, without
looking at the pred_* columns first, then run score_validation.py.

With --split, the predictions go in a separate file so the labeller cannot see
them: {name}_tolabel.csv has the criteria and empty human_* columns only, and
{name}_pred.csv has nct_id and the pred_* columns. Score with
score_validation.py --labels ... --pred ..., which joins the two on nct_id.

--exclude takes CSV files with an nct_id column (for example an earlier
labelled sample); those trials are removed before the draw.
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


def read_ids(path: Path) -> set[str]:
    with path.open(encoding="utf-8", newline="") as fh:
        return {r["nct_id"].strip() for r in csv.DictReader(fh)}


def draw(rows: list[dict], n: int, seed: int, exclude: set[str] = frozenset()) -> list[dict]:
    """Trials with readable criteria, minus exclude, shuffled with seed; the first n."""
    pool = [r for r in rows if r["has_sections"] and r["nct_id"] not in exclude]
    if len(pool) < n:
        raise SystemExit(f"only {len(pool)} eligible trials, fewer than --n {n}")
    random.Random(seed).shuffle(pool)
    return pool[:n]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--slug", required=True)
    ap.add_argument("--n", type=int, default=30)
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--exclude", type=Path, action="append", default=[],
                    help="CSV with an nct_id column; its trials are not drawn (repeatable)")
    ap.add_argument("--name", help="output file stem (default: the slug)")
    ap.add_argument("--split", action="store_true",
                    help="write {name}_tolabel.csv (no predictions) and {name}_pred.csv")
    args = ap.parse_args()
    name = args.name or args.slug

    rows = json.loads((DATA / "trials" / f"{args.slug}.json").read_text(encoding="utf-8"))
    exclude = set().union(*(read_ids(p) for p in args.exclude)) if args.exclude else set()
    sample = draw(rows, args.n, args.seed, exclude)
    raw = {s["protocolSection"]["identificationModule"]["nctId"]: s for s in load(DATA / "raw" / f"{args.slug}.json.gz")}

    def front(r: dict) -> list:
        elig = raw[r["nct_id"]]["protocolSection"]["eligibilityModule"]
        return [r["nct_id"], f"https://clinicaltrials.gov/study/{r['nct_id']}", elig.get("maximumAge", ""),
                elig.get("eligibilityCriteria", "")]

    def preds(r: dict) -> list:
        return [int(r["findings"][c]["present"]) for c in CATEGORIES]

    head = ["nct_id", "url", "max_age", "criteria"] + [f"human_{c}" for c in CATEGORIES]
    pred_head = [f"pred_{c}" for c in CATEGORIES]
    blank = [""] * len(CATEGORIES)
    out_dir = DATA / "validation"
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.split:
        tolabel, pred = out_dir / f"{name}_tolabel.csv", out_dir / f"{name}_pred.csv"
        with tolabel.open("w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(head)
            w.writerows(front(r) + blank for r in sample)
        with pred.open("w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["nct_id"] + pred_head)
            w.writerows([r["nct_id"]] + preds(r) for r in sample)
        print(f"wrote {tolabel} and {pred} ({len(sample)} trials, {len(exclude)} excluded)")
        return

    out = out_dir / f"{name}_sample.csv"
    with out.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(head + pred_head)
        w.writerows(front(r) + blank + preds(r) for r in sample)
    print(f"wrote {out} ({len(sample)} trials)")


if __name__ == "__main__":
    main()
