"""Tests for check_refresh.py: one passing refresh and each reason to block."""
import copy
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

import check_refresh as cr
from leftout.summarize import wilson

REAL = Path(__file__).resolve().parents[2] / "data" / "summary" / "heart-failure.json"
SLUG = "heart-failure"
OK = json.dumps([sys.executable, "-c", "pass"])
FAIL = json.dumps([sys.executable, "-c", "import sys; print('1 failed'); sys.exit(1)"])


def set_k(s: dict, cat: str, k: int) -> None:
    """Set a category's count and keep pct and ci95 consistent with it."""
    o = s["categories"][cat]["overall"]
    n = o["n"]
    lo, hi = wilson(k, n)
    o.update(k=k, pct=round(100 * k / n, 1), ci95=[round(100 * lo, 1), round(100 * hi, 1)])


def scale_trials(s: dict, factor: float) -> None:
    """Shrink every count consistently, as if fewer trials came back."""
    n = int(s["n_trials"] * factor)
    s["n_trials"], s["n_fetched"] = n, int(s["n_fetched"] * factor)
    for c in s["categories"].values():
        o = c["overall"]
        share = o["k"] / o["n"]
        o["n"] = n
        lo, hi = wilson(round(share * n), n)
        o.update(k=round(share * n), pct=round(100 * round(share * n) / n, 1), ci95=[round(100 * lo, 1), round(100 * hi, 1)])


@pytest.fixture
def base() -> dict:
    return json.loads(REAL.read_text(encoding="utf-8"))


def run(tmp_path: Path, baseline: dict | None, candidate: dict | str | None, *extra: str) -> tuple[int, dict, str]:
    bdir, cdir = tmp_path / "base", tmp_path / "cand"
    bdir.mkdir(exist_ok=True)
    cdir.mkdir(exist_ok=True)
    if baseline is not None:
        (bdir / f"{SLUG}.json").write_text(json.dumps(baseline), encoding="utf-8")
    if candidate is not None:
        text = candidate if isinstance(candidate, str) else json.dumps(candidate)
        (cdir / f"{SLUG}.json").write_text(text, encoding="utf-8")
    report, logf = tmp_path / "report.json", tmp_path / "log.txt"
    code = cr.main(["--baseline", str(bdir), "--candidate", str(cdir), "--slugs", SLUG,
                    "--report", str(report), "--log-line", str(logf), *extra])
    return code, json.loads(report.read_text(encoding="utf-8")), logf.read_text(encoding="utf-8")


def checks(report: dict) -> set[str]:
    return {p["check"] for p in report["blocking"]}


# ------------------------------------------------------------------ passing

def test_pass_unchanged_data_with_tests_and_build(tmp_path, base):
    code, report, line = run(tmp_path, base, base, "--pytest", "--pytest-cmd", OK,
                             "--app-build", str(tmp_path), "--app-build-cmd", OK)
    assert code == 0 and report["published"] and report["blocking"] == []
    assert ": published" in line


def test_pass_small_change_and_exact_thresholds(tmp_path, base):
    cand = copy.deepcopy(base)
    o = cand["categories"]["kidney"]["overall"]
    set_k(cand, "kidney", o["k"] + round(0.05 * o["n"]))   # +5.0 points: not "over 5"
    code, report, _ = run(tmp_path, base, cand)
    assert code == 0, report


def test_pass_trial_drop_of_exactly_ten_percent(tmp_path, base):
    b = copy.deepcopy(base)
    b["n_trials"], b["n_fetched"] = 1000, 1000
    for c in b["categories"].values():
        c["overall"]["n"] = 1000
    for cat in cr.CATEGORIES:
        set_k(b, cat, 300)
    cand = copy.deepcopy(b)
    scale_trials(cand, 0.9)
    code, report, _ = run(tmp_path, b, cand)
    assert code == 0, report


# ------------------------------------------------------------ data sanity

def test_block_malformed_json(tmp_path, base):
    code, report, _ = run(tmp_path, base, '{"n_trials": 5,')
    assert code == 1 and checks(report) == {"sanity"}
    assert "not valid JSON" in report["blocking"][0]["detail"]


def test_block_missing_candidate_file(tmp_path, base):
    code, report, _ = run(tmp_path, base, None)
    assert code == 1 and checks(report) == {"sanity"}


@pytest.mark.parametrize("breakage, message", [
    (lambda s: s["categories"].pop("hiv"), "categories missing"),
    (lambda s: s["categories"]["hiv"]["overall"].update(pct=101.0), "between 0 and 100"),
    (lambda s: s["categories"]["hiv"]["overall"].update(k=s["n_trials"] + 1), "0 ≤ k ≤ n"),
    (lambda s: s["categories"]["hiv"]["overall"].update(pct=50.0), "does not match k/n"),
    (lambda s: s["categories"]["hiv"]["overall"].update(ci95=[80.0, 90.0]), "not a valid interval"),
    (lambda s: s.update(n_trials=0), "positive integer"),
    (lambda s: s.update(n_fetched=1), "n_fetched"),
])
def test_block_impossible_values(tmp_path, base, breakage, message):
    cand = copy.deepcopy(base)
    breakage(cand)
    code, report, _ = run(tmp_path, base, cand)
    assert code == 1 and "sanity" in checks(report)
    assert any(message in p["detail"] for p in report["blocking"]), report


# ---------------------------------------------------------- large changes

def test_block_trial_drop_over_ten_percent(tmp_path, base):
    cand = copy.deepcopy(base)
    scale_trials(cand, 0.85)
    code, report, _ = run(tmp_path, base, cand)
    assert code == 1 and checks(report) == {"trial_drop"}


def test_block_pct_move_over_five_points(tmp_path, base):
    cand = copy.deepcopy(base)
    o = cand["categories"]["liver"]["overall"]
    set_k(cand, "liver", o["k"] + round(0.06 * o["n"]))   # +6 points
    code, report, _ = run(tmp_path, base, cand)
    assert code == 1 and checks(report) == {"pct_move"}
    assert "Liver function" in report["blocking"][0]["detail"]


def test_block_when_no_published_baseline(tmp_path, base):
    code, report, _ = run(tmp_path, None, base)
    assert code == 1 and checks(report) == {"trial_drop"}


def test_allow_large_change_waives_only_large_changes(tmp_path, base):
    cand = copy.deepcopy(base)
    o = cand["categories"]["liver"]["overall"]
    set_k(cand, "liver", o["k"] + round(0.06 * o["n"]))
    code, report, line = run(tmp_path, base, cand, "--allow-large-change", "--reason", "classifier fix")
    assert code == 0 and {p["check"] for p in report["waived"]} == {"pct_move"}
    assert "large changes allowed: classifier fix" in line

    broken = copy.deepcopy(cand)
    broken["categories"]["hiv"]["overall"]["pct"] = 101.0
    code, report, _ = run(tmp_path, base, broken, "--allow-large-change", "--reason", "classifier fix")
    assert code == 1 and checks(report) == {"sanity"}


def test_allow_large_change_requires_reason(tmp_path, base):
    with pytest.raises(SystemExit):
        run(tmp_path, base, base, "--allow-large-change")


# ------------------------------------------------- pipeline, tests, build

def test_block_pipeline_failed(tmp_path, base):
    code, report, _ = run(tmp_path, base, base, "--pipeline-failed")
    assert code == 1 and checks(report) == {"pipeline"}


def test_block_tests_fail(tmp_path, base):
    code, report, _ = run(tmp_path, base, base, "--pytest", "--pytest-cmd", FAIL)
    assert code == 1 and checks(report) == {"tests"}
    assert "1 failed" in report["blocking"][0]["detail"]


def test_block_app_build_fails(tmp_path, base):
    code, report, _ = run(tmp_path, base, base, "--app-build", str(tmp_path), "--app-build-cmd", FAIL)
    assert code == 1 and checks(report) == {"app_build"}


def test_tests_and_build_are_not_waivable(tmp_path, base):
    code, report, _ = run(tmp_path, base, base, "--pytest", "--pytest-cmd", FAIL,
                          "--allow-large-change", "--reason", "x")
    assert code == 1 and checks(report) == {"tests"}


# ------------------------------------------------------------ log output

def test_blocked_log_line_has_reasons_but_no_figures(tmp_path, base):
    cand = copy.deepcopy(base)
    o = cand["categories"]["liver"]["overall"]
    set_k(cand, "liver", o["k"] + round(0.06 * o["n"]))
    _, report, line = run(tmp_path, base, cand)
    assert line.startswith("- ") and "blocked: pct_move (heart-failure)" in line
    assert "%" not in line and "Liver" not in line


def test_log_line_format():
    when = datetime(2027, 1, 4, 6, 17, tzinfo=timezone.utc)
    assert cr.log_line([], [], None, "https://x/run/1", when) == "- 2027-01-04 06:17 UTC: published ([run](https://x/run/1))"
