"""Score the classifier against a hand-labelled sample.

Reads data/validation/{slug}_sample.csv (human_* columns filled with 0 or 1)
and writes data/validation/{slug}_results.json with precision, recall and F1
per category, with Wilson 95% intervals for precision and recall.
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from leftout.classify import CATEGORIES, LABELS
from leftout.summarize import wilson

DATA = Path(__file__).resolve().parent.parent / "data"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--slug", required=True)
    args = ap.parse_args()
    path = DATA / "validation" / f"{args.slug}_sample.csv"
    with path.open(encoding="utf-8") as fh:
        rows = [r for r in csv.DictReader(fh)]

    results = {}
    for c in CATEGORIES:
        labelled = [r for r in rows if r[f"human_{c}"].strip() in ("0", "1")]
        tp = sum(1 for r in labelled if r[f"human_{c}"].strip() == "1" and r[f"pred_{c}"] == "1")
        fp = sum(1 for r in labelled if r[f"human_{c}"].strip() == "0" and r[f"pred_{c}"] == "1")
        fn = sum(1 for r in labelled if r[f"human_{c}"].strip() == "1" and r[f"pred_{c}"] == "0")
        prec = tp / (tp + fp) if tp + fp else None
        rec = tp / (tp + fn) if tp + fn else None
        f1 = 2 * prec * rec / (prec + rec) if prec and rec else None
        results[c] = {
            "label": LABELS[c], "n_labelled": len(labelled), "tp": tp, "fp": fp, "fn": fn,
            "precision": prec, "precision_ci95": wilson(tp, tp + fp) if tp + fp else None,
            "recall": rec, "recall_ci95": wilson(tp, tp + fn) if tp + fn else None, "f1": f1,
        }
        if labelled:
            fmt = lambda x: "  -  " if x is None else f"{x:.2f}"
            print(f"{LABELS[c]:<38} n={len(labelled):<4} P={fmt(prec)} R={fmt(rec)} F1={fmt(f1)}")
    out = DATA / "validation" / f"{args.slug}_results.json"
    out.write_text(json.dumps(results, indent=1))
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
