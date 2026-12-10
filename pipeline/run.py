"""Fetch, classify and summarize trials for one condition.

Usage:
    python run.py --condition "lung cancer" --slug lung-cancer
Outputs (under ../data):
    raw/{slug}.json.gz        raw API records (not committed)
    trials/{slug}.json        one record per trial, with evidence text
    summary/{slug}.json       percentages with 95% intervals
"""
from __future__ import annotations

import argparse
import json
from datetime import date
from pathlib import Path

from leftout.classify import classify_trial
from leftout.fetch import fetch_studies, load, save
from leftout.summarize import summarize, trial_meta

DATA = Path(__file__).resolve().parent.parent / "data"
SCOPE = ("Interventional drug or biologic trials, phase 2 or 3 (including phase 1/2 and 2/3), "
         "with a start date of January 2015 "
         "or later as recorded when the data was pulled, any trial status (withdrawn trials included)")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--condition", required=True)
    ap.add_argument("--slug", required=True)
    ap.add_argument("--use-cache", action="store_true",
                    help="load raw/{slug}.json.gz instead of fetching; stop with an error if it is missing")
    args = ap.parse_args()

    raw_path = DATA / "raw" / f"{args.slug}.json.gz"
    if args.use_cache:
        if not raw_path.exists():
            raise SystemExit(f"--use-cache: {raw_path} not found. Nothing was fetched. "
                             f"Run without --use-cache to fetch from ClinicalTrials.gov.")
        studies = load(raw_path)
    else:
        studies = fetch_studies(args.condition)
        save(studies, raw_path)

    rows, meta = [], {}
    for s in studies:
        r = classify_trial(s)
        m = trial_meta(s)
        meta[r["nct_id"]] = m
        rows.append({**r, **m})

    summary = summarize(rows, meta)
    summary.update({"condition": args.condition, "refreshed": date.today().isoformat(),
                    "n_fetched": len(studies),
                    "scope": SCOPE})

    for sub, obj in (("trials", rows), ("summary", summary)):
        p = DATA / sub / f"{args.slug}.json"
        p.parent.mkdir(parents=True, exist_ok=True)
        compact = sub == "trials"
        p.write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":") if compact else None,
                                indent=None if compact else 1), encoding="utf-8")
    print(f"{args.condition}: fetched {len(studies)}, analysed {summary['n_trials']}")
    for cat, e in summary["categories"].items():
        o = e["overall"]
        print(f"  {e['label']:<38} {o['pct']:>5}%  [{o['ci95'][0]}-{o['ci95'][1]}]  (n={o['k']})")


if __name__ == "__main__":
    main()
