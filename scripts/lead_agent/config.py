"""Load config.yaml once."""
from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]  # project root


@lru_cache(maxsize=1)
def load(path: str | None = None) -> dict:
    cfg = yaml.safe_load(Path(path or ROOT / "config.yaml").read_text(encoding="utf-8"))
    titles = cfg["titles"]
    titles["_exclude"] = [re.compile(p, re.I) for p in titles.get("exclude", [])]
    titles["_tiers"] = [
        (int(tier), spec["department"], [re.compile(p, re.I) for p in spec["patterns"]])
        for tier, spec in sorted(titles["tiers"].items(), key=lambda kv: int(kv[0]))
    ]
    return cfg
