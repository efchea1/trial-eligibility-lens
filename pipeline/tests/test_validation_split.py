"""Tests for the split validation files: drawing a sample with exclusions, and
scoring labels and predictions kept in separate files, joined on nct_id."""
import csv
from pathlib import Path

import pytest

import make_validation_sample as mvs
import score_validation as sv
from leftout.classify import CATEGORIES


def write(path: Path, header: list[str], rows: list[list]) -> Path:
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(header)
        w.writerows(rows)
    return path


def human(vals: dict) -> list:
    return [vals.get(c, "") for c in CATEGORIES]


def pred(vals: dict) -> list:
    return [vals.get(c, 0) for c in CATEGORIES]


LAB_HEAD = ["nct_id", "url", "max_age", "criteria"] + [f"human_{c}" for c in CATEGORIES]
PRED_HEAD = ["nct_id"] + [f"pred_{c}" for c in CATEGORIES]


def test_split_scores_match_combined_file(tmp_path):
    # A: kidney TP. B: kidney FP. C: kidney FN. Rows in a different order in each file.
    labs = {"NCT1": {"kidney": 1}, "NCT2": {"kidney": 0}, "NCT3": {"kidney": 1}}
    prds = {"NCT1": {"kidney": 1}, "NCT2": {"kidney": 1}, "NCT3": {"kidney": 0}}
    lab = write(tmp_path / "l.csv", LAB_HEAD, [[k, "", "", ""] + human(v) for k, v in labs.items()])
    prd = write(tmp_path / "p.csv", PRED_HEAD, [[k] + pred(prds[k]) for k in ("NCT3", "NCT1", "NCT2")])
    combined = write(tmp_path / "c.csv", LAB_HEAD + PRED_HEAD[1:],
                     [[k, "", "", ""] + human(v) + pred(prds[k]) for k, v in labs.items()])

    split = sv.score(sv.load_rows(lab, prd))
    assert split == sv.score(sv.load_rows(combined))
    k = split["kidney"]
    assert (k["n_labelled"], k["tp"], k["fp"], k["fn"]) == (3, 1, 1, 1)
    assert split["liver"]["n_labelled"] == 0


def test_split_rejects_mismatched_ids(tmp_path):
    lab = write(tmp_path / "l.csv", LAB_HEAD, [["NCT1", "", "", ""] + human({}), ["NCT2", "", "", ""] + human({})])
    prd = write(tmp_path / "p.csv", PRED_HEAD, [["NCT1"] + pred({}), ["NCT9"] + pred({})])
    with pytest.raises(SystemExit, match="NCT2.*NCT9"):
        sv.load_rows(lab, prd)


def test_split_rejects_duplicate_ids(tmp_path):
    lab = write(tmp_path / "l.csv", LAB_HEAD, [["NCT1", "", "", ""] + human({})])
    prd = write(tmp_path / "p.csv", PRED_HEAD, [["NCT1"] + pred({}), ["NCT1"] + pred({})])
    with pytest.raises(SystemExit, match="more than once"):
        sv.load_rows(lab, prd)


def test_split_rejects_labels_with_pred_columns(tmp_path):
    lab = write(tmp_path / "l.csv", LAB_HEAD + PRED_HEAD[1:], [["NCT1", "", "", ""] + human({}) + pred({})])
    prd = write(tmp_path / "p.csv", PRED_HEAD, [["NCT1"] + pred({})])
    with pytest.raises(SystemExit, match="already has pred_"):
        sv.load_rows(lab, prd)


def test_draw_excludes_ids_and_unreadable_trials():
    rows = [{"nct_id": f"NCT{i}", "has_sections": i % 5 != 0} for i in range(40)]
    exclude = {f"NCT{i}" for i in range(1, 10)}
    got = mvs.draw(rows, 20, 2027, exclude)
    ids = [r["nct_id"] for r in got]
    assert len(set(ids)) == 20
    assert not set(ids) & exclude
    assert all(int(i[3:]) % 5 for i in ids)
    assert got == mvs.draw(rows, 20, 2027, exclude)  # same seed, same sample


def test_draw_without_exclude_matches_original_method():
    # The v1 sample was drawn as: filter has_sections, shuffle with the seed, take n.
    import random
    rows = [{"nct_id": f"NCT{i}", "has_sections": i % 3 != 0} for i in range(50)]
    expected = [r for r in rows if r["has_sections"]]
    random.Random(2026).shuffle(expected)
    assert mvs.draw(rows, 10, 2026) == expected[:10]
