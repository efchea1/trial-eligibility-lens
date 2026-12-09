"""Tests for make_app_examples.py and the example files the app loads."""
import json
from pathlib import Path

import make_app_examples as mae
from leftout.classify import CATEGORIES

ROOT = Path(__file__).resolve().parents[2]


def trial(i: int, flagged: set[str], readable: bool = True, sentence: str = "") -> dict:
    return {"nct_id": f"NCT{i:08d}", "title": f"Trial {i}", "has_sections": readable,
            "findings": {c: {"present": c in flagged, "evidence": [sentence or f"{c} rule {i}"] if c in flagged else []}
                         for c in CATEGORIES}}


def test_pick_takes_only_flagged_readable_trials_and_is_reproducible():
    rows = [trial(i, {"kidney"} if i % 2 else {"liver"}, readable=i % 5 != 0) for i in range(40)]
    got = mae.pick(rows, 5, 2026, 400)
    for ex in got["kidney"]:
        i = int(ex["nct_id"][3:])
        assert i % 2 == 1 and i % 5 != 0
        assert ex["sentence"] == f"kidney rule {i}" and ex["title"] == f"Trial {i}"
    assert len(got["kidney"]) == 5 and len({e["nct_id"] for e in got["kidney"]}) == 5
    assert got["hiv"] == []                    # nothing flagged: no examples
    assert got == mae.pick(rows, 5, 2026, 400)  # same seed, same examples
    assert got != mae.pick(rows, 5, 2027, 400)


def test_pick_returns_all_when_fewer_than_n():
    rows = [trial(i, {"weight"}) for i in range(3)] + [trial(9, set())]
    assert len(mae.pick(rows, 5, 1, 400)["weight"]) == 3


def test_cut_shortens_long_sentences_and_tidies_spaces():
    assert mae.cut("a  b\n c", 400) == "a b c"
    assert mae.cut(r"GFR \> 30 mL/min, age \[yr\], \< 1g, 1\. x", 400) == "GFR > 30 mL/min, age [yr], < 1g, 1. x"
    long = "word " * 200
    out = mae.cut(long, 50)
    assert len(out) <= 50 and out.endswith("…")


def test_app_example_files_are_complete_and_match_the_trials_data():
    for slug in mae.SLUGS:
        data = json.loads((ROOT / "app/public/data/examples" / f"{slug}.json").read_text(encoding="utf-8"))
        assert data["data_date"] and set(data["categories"]) == set(CATEGORIES)
        trials = {r["nct_id"]: r for r in json.loads((ROOT / "data/trials" / f"{slug}.json").read_text(encoding="utf-8"))}
        for c, exs in data["categories"].items():
            assert len(exs) <= data["n_per_category"]
            for ex in exs:
                r = trials[ex["nct_id"]]
                assert r["has_sections"] and r["findings"][c]["present"], (slug, c, ex["nct_id"])
                source = " ".join(mae.unescape(r["findings"][c]["evidence"][0]).split())
                assert ex["sentence"].rstrip("…") in source
                assert "\\" not in ex["sentence"] or "\\" in source
