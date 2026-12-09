"""The app's validation file must be an exact copy of the scored results it shows."""
import json
from pathlib import Path

from leftout.classify import CATEGORIES

ROOT = Path(__file__).resolve().parents[2]
COPIES = {
    # app file: source file
    "app/public/data/validation/lung-cancer.json": "data/validation/lung-cancer-v2_results.json",
}


def test_app_validation_files_match_their_source_byte_for_byte():
    for app, src in COPIES.items():
        assert (ROOT / app).read_bytes() == (ROOT / src).read_bytes(), f"{app} differs from {src}"


def test_app_validation_files_have_every_category_and_the_fields_the_app_reads():
    for app in COPIES:
        data = json.loads((ROOT / app).read_text(encoding="utf-8"))
        assert set(data) == set(CATEGORIES)
        for r in data.values():
            for key in ("label", "n_labelled", "tp", "fn", "precision", "precision_ci95", "recall", "recall_ci95"):
                assert key in r
