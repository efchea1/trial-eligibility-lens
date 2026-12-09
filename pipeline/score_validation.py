"""Score the classifier against a hand-labelled sample.

By default, reads data/validation/{slug}_sample.csv (human_* columns filled
with 0 or 1, pred_* columns alongside) and writes
data/validation/{slug}_results.json with precision, recall and F1 per
category, with Wilson 95% intervals for precision and recall.

When the predictions are kept in a separate file (make_validation_sample.py
--split), pass both: --labels has the human_* columns, --pred has nct_id and
the pred_* columns, and the two are joined on nct_id. Each file must list the
same trials, once each. For example:

    python score_validation.py --slug lung-cancer-v2 \\
        --labels ../data/validation/lung-cancer-v2_tolabel.csv \\
        --pred ../data/validation/lung-cancer-v2_pred.csv
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from leftout.classify import CATEGORIES, LABELS
from leftout.summarize import wilson

DATA = Path(__file__).resolve().parent.parent / "data"


def read_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def by_id(rows: list[dict], path: Path) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for r in rows:
        k = r["nct_id"].strip()
        if k in out:
            raise SystemExit(f"{path}: {k} appears more than once")
        out[k] = r
    return out


def load_rows(labels: Path, pred: Path | None = None) -> list[dict]:
    """Rows with human_* and pred_* columns; with pred, joined on nct_id."""
    rows = read_csv(labels)
    if pred is None:
        return rows
    if any(k.startswith("pred_") for k in (rows[0] if rows else {})):
        raise SystemExit(f"{labels} already has pred_* columns; leave out --pred or use a file without them")
    lab, prd = by_id(rows, labels), by_id(read_csv(pred), pred)
    if lab.keys() != prd.keys():
        only_l, only_p = sorted(lab.keys() - prd.keys()), sorted(prd.keys() - lab.keys())
        raise SystemExit(f"nct_id mismatch: only in {labels.name}: {only_l}; only in {pred.name}: {only_p}")
    return [{**r, **{f"pred_{c}": prd[k][f"pred_{c}"] for c in CATEGORIES}} for k, r in lab.items()]


def score(rows: list[dict]) -> dict:
    results = {}
    for c in CATEGORIES:
        labelled = [r for r in rows if r[f"human_{c}"].strip() in ("0", "1")]
        p = lambda r: r[f"pred_{c}"].strip()
        tp = sum(1 for r in labelled if r[f"human_{c}"].strip() == "1" and p(r) == "1")
        fp = sum(1 for r in labelled if r[f"human_{c}"].strip() == "0" and p(r) == "1")
        fn = sum(1 for r in labelled if r[f"human_{c}"].strip() == "1" and p(r) == "0")
        prec = tp / (tp + fp) if tp + fp else None
        rec = tp / (tp + fn) if tp + fn else None
        f1 = 2 * prec * rec / (prec + rec) if prec and rec else None
        results[c] = {
            "label": LABELS[c], "n_labelled": len(labelled), "tp": tp, "fp": fp, "fn": fn,
            "precision": prec, "precision_ci95": wilson(tp, tp + fp) if tp + fp else None,
            "recall": rec, "recall_ci95": wilson(tp, tp + fn) if tp + fn else None, "f1": f1,
        }
    return results


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--slug", required=True, help="names the results file, {slug}_results.json")
    ap.add_argument("--labels", type=Path, help="labelled CSV (default: data/validation/{slug}_sample.csv)")
    ap.add_argument("--pred", type=Path, help="separate predictions CSV, joined to --labels on nct_id")
    args = ap.parse_args()
    labels = args.labels or DATA / "validation" / f"{args.slug}_sample.csv"

    results = score(load_rows(labels, args.pred))
    fmt = lambda x: "  -  " if x is None else f"{x:.2f}"
    for r in results.values():
        if r["n_labelled"]:
            print(f"{r['label']:<38} n={r['n_labelled']:<4} P={fmt(r['precision'])} "
                  f"R={fmt(r['recall'])} F1={fmt(r['f1'])}")
    out = DATA / "validation" / f"{args.slug}_results.json"
    out.write_text(json.dumps(results, indent=1))
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
