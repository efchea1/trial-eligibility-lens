"""Turn per-trial classifications into the summary numbers the app shows."""
from __future__ import annotations

import math
from collections import defaultdict

from .classify import CATEGORIES, LABELS


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Wilson score 95% interval for a proportion."""
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def _share(rows: list[dict], cat: str) -> dict:
    n = len(rows)
    k = sum(1 for r in rows if r["findings"][cat]["present"])
    lo, hi = wilson(k, n)
    return {"k": k, "n": n, "pct": round(100 * k / n, 1) if n else None,
            "ci95": [round(100 * lo, 1), round(100 * hi, 1)]}


def summarize(rows: list[dict], meta: dict[str, dict]) -> dict:
    """rows: classify_trial outputs; meta: nct_id -> {start_year, phase, sponsor_class, status}."""
    rows = [r for r in rows if r["has_sections"]]
    out: dict = {"n_trials": len(rows), "categories": {}}
    for cat in CATEGORIES:
        entry = {"label": LABELS[cat], "overall": _share(rows, cat)}
        present = [r for r in rows if r["findings"][cat]["present"]]
        if cat in ("kidney", "liver") and present:
            vague = sum(1 for r in present if r["findings"][cat]["vague"])
            entry["vague_share_of_excluding"] = round(100 * vague / len(present), 1)
        if present:
            strict = sum(1 for r in present if not r["findings"][cat]["conditional_only"])
            entry["unconditional_share_of_excluding"] = round(100 * strict / len(present), 1)
        for key in ("phase", "sponsor_class", "start_period", "status_group"):
            groups: dict[str, list] = defaultdict(list)
            for r in rows:
                groups[meta[r["nct_id"]][key]].append(r)
            entry[f"by_{key}"] = {g: _share(v, cat) for g, v in sorted(groups.items())}
        out["categories"][cat] = entry
    return out


def trial_meta(study: dict) -> dict:
    ps = study.get("protocolSection", {})
    phases = ps.get("designModule", {}).get("phases", []) or []
    phase = "Phase 3" if "PHASE3" in phases else "Phase 2" if "PHASE2" in phases else "Other"
    start = ps.get("statusModule", {}).get("startDateStruct", {}).get("date", "")
    year = int(start[:4]) if start[:4].isdigit() else None
    period = ("2015-2017" if year and year <= 2017 else "2018-2020" if year and year <= 2020
              else "2021-2023" if year and year <= 2023 else "2024+" if year else "Unknown")
    status = ps.get("statusModule", {}).get("overallStatus", "")
    status_group = ("Recruiting" if status in ("RECRUITING", "NOT_YET_RECRUITING", "ENROLLING_BY_INVITATION")
                    else "Completed or closed")
    sponsor = ps.get("sponsorCollaboratorsModule", {}).get("leadSponsor", {}).get("class", "OTHER")
    sponsor = "Industry" if sponsor == "INDUSTRY" else "Government" if sponsor in ("NIH", "FED", "OTHER_GOV") else "Academic or other"
    return {"phase": phase, "start_year": year, "start_period": period,
            "status": status, "status_group": status_group, "sponsor_class": sponsor,
            "title": ps.get("identificationModule", {}).get("briefTitle")}
