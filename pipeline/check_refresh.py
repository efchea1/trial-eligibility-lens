"""Decide whether a data refresh may be published.

Compares freshly generated summaries (the candidate) with the ones currently
published (the baseline) and blocks publishing when:

- a summary is missing, is not valid JSON, or has impossible values
- the number of trials analysed or fetched drops by more than 10%
- any category's overall percentage moves by more than 5 points
- the pipeline run itself failed
- the unit tests fail
- the app build fails

Exit code 0 means publish; 1 means blocked. Writes a JSON report, a Markdown
table (for the GitHub run summary) and the one line for data/REFRESH_LOG.md.

Usage (from the repository root):
    python pipeline/check_refresh.py --baseline <dir> --candidate data/summary \
        --pytest --app-build app --report report.json --summary-md summary.md \
        --log-line logline.txt [--allow-large-change --reason "..."]
"""
from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

from leftout.classify import CATEGORIES

SLUGS = ["lung-cancer", "heart-failure", "type-2-diabetes", "alzheimers", "depression"]
MAX_TRIAL_DROP = 0.10   # block if trial counts fall by more than 10%
MAX_PCT_MOVE = 5.0      # block if any category moves by more than 5 percentage points
ROUNDING = 0.051        # summaries round to 0.1, so allow that much slack in consistency checks

REPO = Path(__file__).resolve().parent.parent


@dataclass
class Problem:
    check: str        # sanity | trial_drop | pct_move | pipeline | tests | app_build
    condition: str    # slug, or "all"
    detail: str
    overridable: bool = False   # waived by --allow-large-change


# ---------------------------------------------------------------- data checks

def load_summary(path: Path) -> tuple[dict | None, Problem | None]:
    slug = path.stem
    if not path.exists():
        return None, Problem("sanity", slug, f"{path.name} is missing")
    try:
        return json.loads(path.read_text(encoding="utf-8")), None
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        return None, Problem("sanity", slug, f"{path.name} is not valid JSON: {e}")


def _num(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def sanity_problems(slug: str, s: dict) -> list[Problem]:
    """Structural and arithmetic checks on one summary."""
    out: list[Problem] = []
    bad = lambda msg: out.append(Problem("sanity", slug, msg))
    if not isinstance(s, dict):
        bad("summary is not a JSON object")
        return out
    n_trials, n_fetched = s.get("n_trials"), s.get("n_fetched")
    if not (isinstance(n_trials, int) and n_trials > 0):
        bad(f"n_trials must be a positive integer, got {n_trials!r}")
        return out
    if not (isinstance(n_fetched, int) and n_fetched >= n_trials):
        bad(f"n_fetched must be an integer ≥ n_trials ({n_trials}), got {n_fetched!r}")
    cats = s.get("categories")
    if not isinstance(cats, dict):
        bad("categories is missing or not an object")
        return out
    missing = [c for c in CATEGORIES if c not in cats]
    if missing:
        bad(f"categories missing: {', '.join(missing)}")
    for c in CATEGORIES:
        o = (cats.get(c) or {}).get("overall") if isinstance(cats.get(c), dict) else None
        if c in missing:
            continue
        if not isinstance(o, dict):
            bad(f"{c}: overall is missing")
            continue
        k, n, pct, ci = o.get("k"), o.get("n"), o.get("pct"), o.get("ci95")
        if not (isinstance(k, int) and isinstance(n, int) and 0 <= k <= n):
            bad(f"{c}: need integers 0 ≤ k ≤ n, got k={k!r}, n={n!r}")
            continue
        if n != n_trials:
            bad(f"{c}: n={n} differs from n_trials={n_trials}")
        if not (_num(pct) and 0 <= pct <= 100):
            bad(f"{c}: pct must be between 0 and 100, got {pct!r}")
            continue
        if abs(pct - 100 * k / n) > ROUNDING:
            bad(f"{c}: pct {pct} does not match k/n = {100 * k / n:.2f}")
        if not (isinstance(ci, list) and len(ci) == 2 and all(_num(x) for x in ci)):
            bad(f"{c}: ci95 must be two numbers, got {ci!r}")
            continue
        lo, hi = ci
        if not (0 <= lo <= hi <= 100 and lo - ROUNDING <= pct <= hi + ROUNDING):
            bad(f"{c}: ci95 {ci} is not a valid interval around {pct}")
    return out


def change_problems(slug: str, base: dict, cand: dict) -> list[Problem]:
    """Large changes against the published summary (waivable with --allow-large-change)."""
    out: list[Problem] = []
    for key in ("n_trials", "n_fetched"):
        b, c = base.get(key), cand.get(key)
        if isinstance(b, int) and b > 0 and isinstance(c, int) and (b - c) / b > MAX_TRIAL_DROP:
            out.append(Problem("trial_drop", slug, f"{key} fell {b:,} → {c:,} ({(b - c) / b:.1%})", True))
    for cat in CATEGORIES:
        try:
            b = base["categories"][cat]["overall"]["pct"]
            c = cand["categories"][cat]["overall"]["pct"]
        except (KeyError, TypeError):
            continue   # a missing category is reported by the sanity check
        if _num(b) and _num(c) and abs(c - b) > MAX_PCT_MOVE:
            label = cand["categories"][cat].get("label", cat)
            out.append(Problem("pct_move", slug, f"{label}: {b}% → {c}% ({c - b:+.1f} points)", True))
    return out


def check_data(baseline_dir: Path, candidate_dir: Path, slugs: list[str]) -> tuple[list[Problem], list[dict]]:
    """All data checks for every condition. Returns problems and per-condition rows for the report."""
    problems: list[Problem] = []
    rows: list[dict] = []
    for slug in slugs:
        cand, p = load_summary(candidate_dir / f"{slug}.json")
        if p:
            problems.append(p)
            continue
        sp = sanity_problems(slug, cand)
        problems += sp
        base, bp = load_summary(baseline_dir / f"{slug}.json")
        if bp:
            problems.append(Problem("trial_drop", slug, f"no published baseline to compare with ({bp.detail})", True))
            continue
        if sp:
            continue
        problems += change_problems(slug, base, cand)
        moves = [abs(cand["categories"][c]["overall"]["pct"] - base["categories"][c]["overall"]["pct"])
                 for c in CATEGORIES if c in base.get("categories", {})]
        rows.append({"condition": slug, "n_trials_old": base.get("n_trials"), "n_trials_new": cand["n_trials"],
                     "largest_move": round(max(moves), 1) if moves else None})
    return problems, rows


# ------------------------------------------------------------ command checks

def run_check(name: str, cmd: list[str], cwd: Path) -> Problem | None:
    try:
        r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    except OSError as e:
        return Problem(name, "all", f"could not run {' '.join(cmd)}: {e}")
    if r.returncode != 0:
        tail = (r.stdout + r.stderr).strip().splitlines()[-5:]
        return Problem(name, "all", f"`{' '.join(cmd)}` exited {r.returncode}: " + " / ".join(tail))
    return None


# ------------------------------------------------------------------ reporting

def decide(problems: list[Problem], allow_large_change: bool) -> list[Problem]:
    """The problems that block publishing."""
    return [p for p in problems if not (allow_large_change and p.overridable)]


def markdown(blocking: list[Problem], waived: list[Problem], rows: list[dict], reason: str | None) -> str:
    lines = ["## Data refresh: " + ("**blocked**" if blocking else "**passed**"), ""]
    if blocking:
        lines += ["The published data was kept.", "", "| Check | Condition | Detail |", "|---|---|---|"]
        lines += [f"| {p.check} | {p.condition} | {p.detail.replace('|', '/')} |" for p in blocking]
        lines.append("")
    if waived:
        lines += [f"Large changes allowed by a manual run. Reason: {reason}", "",
                  "| Check | Condition | Detail |", "|---|---|---|"]
        lines += [f"| {p.check} | {p.condition} | {p.detail.replace('|', '/')} |" for p in waived]
        lines.append("")
    if rows:
        lines += ["| Condition | Trials analysed (old → new) | Largest move (points) |", "|---|---|---|"]
        lines += [f"| {r['condition']} | {r['n_trials_old']:,} → {r['n_trials_new']:,} | {r['largest_move']} |" for r in rows]
    return "\n".join(lines) + "\n"


def log_line(blocking: list[Problem], waived: list[Problem], reason: str | None, run_url: str | None,
             now: datetime | None = None) -> str:
    """One line for data/REFRESH_LOG.md. A blocked run records reasons only, no figures."""
    stamp = (now or datetime.now(timezone.utc)).strftime("%Y-%m-%d %H:%M UTC")
    link = f" ([run]({run_url}))" if run_url else ""
    if blocking:
        kinds = sorted({f"{p.check} ({p.condition})" for p in blocking})
        return f"- {stamp}: blocked: {'; '.join(kinds)}{link}"
    note = f"; large changes allowed: {reason}" if waived else ""
    return f"- {stamp}: published{note}{link}"


# ----------------------------------------------------------------------- main

def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--baseline", type=Path, required=True, help="directory of the published summaries")
    ap.add_argument("--candidate", type=Path, required=True, help="directory of the new summaries")
    ap.add_argument("--slugs", nargs="+", default=SLUGS)
    ap.add_argument("--pipeline-failed", action="store_true", help="the refresh run itself failed")
    ap.add_argument("--pytest", action="store_true", help="run the pipeline unit tests")
    ap.add_argument("--pytest-cmd", type=json.loads, default=[sys.executable, "-m", "pytest", "-q", "tests"],
                    help="override the test command, as a JSON list (default: python -m pytest -q tests)")
    ap.add_argument("--app-build", type=Path, help="app directory to build with `npm run build`")
    ap.add_argument("--app-build-cmd", type=json.loads, default=["npm", "run", "build"],
                    help="override the build command, as a JSON list")
    ap.add_argument("--allow-large-change", action="store_true")
    ap.add_argument("--reason", default="")
    ap.add_argument("--run-url")
    ap.add_argument("--report", type=Path)
    ap.add_argument("--summary-md", type=Path)
    ap.add_argument("--log-line", type=Path)
    a = ap.parse_args(argv)

    if a.allow_large_change and not a.reason.strip():
        ap.error("--allow-large-change needs --reason")

    problems, rows = check_data(a.baseline, a.candidate, a.slugs)
    if a.pipeline_failed:
        problems.append(Problem("pipeline", "all", "the refresh run (fetch, classify or summarize) failed; see its step log"))
    if a.pytest:
        p = run_check("tests", a.pytest_cmd, REPO / "pipeline")
        problems += [p] if p else []
    if a.app_build:
        p = run_check("app_build", a.app_build_cmd, a.app_build)
        problems += [p] if p else []

    blocking = decide(problems, a.allow_large_change)
    waived = [p for p in problems if p not in blocking]
    md = markdown(blocking, waived, rows, a.reason or None)
    line = log_line(blocking, waived, a.reason or None, a.run_url)

    if a.report:
        a.report.write_text(json.dumps({"published": not blocking, "blocking": [asdict(p) for p in blocking],
                                        "waived": [asdict(p) for p in waived], "conditions": rows},
                                       indent=1, ensure_ascii=False), encoding="utf-8")
    if a.summary_md:
        with a.summary_md.open("a", encoding="utf-8") as fh:
            fh.write(md)
    if a.log_line:
        a.log_line.write_text(line + "\n", encoding="utf-8")
    sys.stdout.write(md)
    return 1 if blocking else 0


if __name__ == "__main__":
    sys.exit(main())
