"""Classify a job title into the priority tiers from config.yaml."""
from __future__ import annotations

from dataclasses import dataclass

from . import config
from .normalize import clean_text


@dataclass(frozen=True)
class TitleMatch:
    tier: int | None          # 1, 2, 3 or None (not a target role)
    department: str | None


def classify(title: str | None) -> TitleMatch:
    t = clean_text(title)
    if not t:
        return TitleMatch(None, None)
    rules = config.load()["titles"]
    if any(p.search(t) for p in rules["_exclude"]):
        return TitleMatch(None, None)
    for tier, dept, patterns in rules["_tiers"]:
        if any(p.search(t) for p in patterns):
            return TitleMatch(tier, dept)
    return TitleMatch(None, None)
