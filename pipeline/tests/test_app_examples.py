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


def test_tidy_removes_registry_escapes_and_extra_spaces():
    assert mae.tidy("a  b\n c") == "a b c"
    assert mae.tidy(r"GFR \> 30 mL/min, age \[yr\], \< 1g, 1\. x") == "GFR > 30 mL/min, age [yr], < 1g, 1. x"


def test_long_evidence_is_cut_round_the_match_with_marks_at_cut_ends():
    filler = "lorem ipsum dolor " * 30
    text = filler + "History of schizophrenia or bipolar disorder." + " " + filler
    out = mae.show("psychiatric", text, 200)
    assert len(out) <= 200
    assert out.startswith("…") and out.endswith("…")
    assert "schizophrenia" in out and mae.find_match("psychiatric", out)
    # match near the end: only the start is cut
    end = mae.show("substance", filler + "Active alcohol abuse.", 120)
    assert end.startswith("…") and not end.endswith("…") and "alcohol abuse" in end
    # short evidence is shown whole
    assert mae.show("hiv", "Known HIV infection.", 400) == "Known HIV infection."


def test_window_cuts_at_spaces():
    text = " ".join(f"w{i}" for i in range(100)) + " TARGET " + " ".join(f"v{i}" for i in range(100))
    s = text.index("TARGET")
    out = mae.window(text, s, s + 6, 60)
    words = out.strip("…").split()
    assert "TARGET" in words and all(w in text.split() for w in words)


def test_registry_max_age_is_shown_in_words():
    assert mae.show("age_upper", "maximumAge: 70 Years", 400) == "Maximum age (registry field): 70 years"
    # an age rule from the criteria text is shown as text
    assert mae.show("age_upper", "Age > 75 years.", 400) == "Age > 75 years."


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
                source = mae.tidy(r["findings"][c]["evidence"][0])
                s = ex["sentence"]
                if c == "age_upper" and source.startswith("maximumAge:"):
                    assert s.startswith("Maximum age (registry field): "), (slug, ex["nct_id"])
                    continue
                assert s.strip("…") in source, (slug, c, ex["nct_id"])
                # the reason for the flag is always visible
                assert mae.find_match(c, s), (slug, c, ex["nct_id"], s)
