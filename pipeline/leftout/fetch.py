"""Fetch trial records from the ClinicalTrials.gov API v2.

Only public registry data is requested. No API key is needed.
"""
from __future__ import annotations

import gzip
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

API = "https://clinicaltrials.gov/api/v2/studies"

FIELDS = ",".join([
    "NCTId",
    "BriefTitle",
    "OverallStatus",
    "StartDate",
    "Phase",
    "StudyType",
    "LeadSponsor",
    "InterventionType",
    "Condition",
    "EligibilityModule",
])


def build_filter(start_from: str = "2015-01-01",
                 phases: tuple[str, ...] = ("PHASE2", "PHASE3")) -> str:
    """Essie filter: interventional drug/biologic trials in the given phases."""
    phase_expr = " OR ".join(phases)
    return (
        "AREA[StudyType]INTERVENTIONAL"
        f" AND AREA[Phase]({phase_expr})"
        " AND AREA[InterventionType](DRUG OR BIOLOGICAL)"
        f" AND AREA[StartDate]RANGE[{start_from},MAX]"
    )


def fetch_studies(condition: str, *, advanced_filter: str | None = None,
                  page_size: int = 1000, pause: float = 0.3) -> list[dict]:
    """Return every study matching the condition and filter (all pages)."""
    params = {
        "query.cond": condition,
        "filter.advanced": advanced_filter or build_filter(),
        "fields": FIELDS,
        "pageSize": str(page_size),
        "countTotal": "true",
        "format": "json",
    }
    studies: list[dict] = []
    token = None
    while True:
        if token:
            params["pageToken"] = token
        url = f"{API}?{urllib.parse.urlencode(params)}"
        with urllib.request.urlopen(url, timeout=60) as resp:
            data = json.load(resp)
        studies.extend(data.get("studies", []))
        token = data.get("nextPageToken")
        if not token:
            break
        time.sleep(pause)
    return studies


def save(studies: list[dict], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "wt", encoding="utf-8") as f:
        json.dump(studies, f)


def load(path: Path) -> list[dict]:
    with gzip.open(path, "rt", encoding="utf-8") as f:
        return json.load(f)
