"""Split free-text eligibility criteria into inclusion and exclusion items."""
from __future__ import annotations

import re
from dataclasses import dataclass

INCL_HEAD = re.compile(r"^\s*(key\s+)?inclusion\s+criteria\b.*$", re.I)
EXCL_HEAD = re.compile(r"^\s*(key\s+)?exclusion\s+criteria\b.*$", re.I)
BULLET = re.compile(r"^\s*(?:[*\-•●▪]|\d{1,2}[.)]|[a-zA-Z][.)]|\(?[ivx]{1,4}\))\s+")


@dataclass
class Item:
    section: str  # "inclusion", "exclusion" or "unknown"
    text: str


def split_items(raw: str | None) -> list[Item]:
    """Return one Item per bullet or line, tagged with its section."""
    if not raw:
        return []
    section = "unknown"
    items: list[Item] = []
    for line in raw.replace("\r", "").split("\n"):
        stripped = line.strip()
        if not stripped:
            continue
        if INCL_HEAD.match(stripped):
            section = "inclusion"
            continue
        if EXCL_HEAD.match(stripped):
            section = "exclusion"
            continue
        text = BULLET.sub("", stripped).strip()
        if len(text) < 3:
            continue
        items.append(Item(section, text))
    return items


def has_sections(items: list[Item]) -> bool:
    return any(i.section == "exclusion" for i in items)
