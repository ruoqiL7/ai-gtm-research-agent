"""Validate a mapped run and write the output tables.

Usage:
    python scripts/process_run.py research/<search_id>/run.json

Writes:
    output/<search_id>_brands.csv
    output/<search_id>_contacts.csv     (individual decision-makers)
    output/<search_id>_channels.csv     (company channels: partnership emails, inquiry forms)
    output/<search_id>_summary.json     (counts used by the analytics stage)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from lead_agent.pipeline import load_run, process  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "output"


def main(path: str) -> None:
    run = load_run(path)
    r = process(run)
    OUT.mkdir(exist_ok=True)
    files = {}
    for name, df in [("brands", r.brands), ("contacts", r.contacts), ("channels", r.channels)]:
        f = OUT / f"{r.search_id}_{name}.csv"
        df.to_csv(f, index=False, encoding="utf-8-sig")  # BOM so Excel shows Chinese text correctly
        files[name] = str(f)

    c = r.contacts
    status_counts = c.email_verification_status.value_counts().to_dict() if len(c) else {}
    summary = {
        "search_id": r.search_id, "mode": run.task.mode.value, "marketplace": run.task.marketplace,
        **r.stats,
        "unique_brands": len(r.brands),
        "unique_contacts": len(c),
        "company_channels": len(r.channels),
        "email_status_counts": status_counts,
        "records_needing_review": int(r.brands.needs_review.sum() + (c.needs_review.sum() if len(c) else 0)),
        "credits_used": run.credits_used, "started_at": run.started_at, "finished_at": run.finished_at,
        "files": files,
    }
    (OUT / f"{r.search_id}_summary.json").write_text(json.dumps(summary, indent=2, default=str),
                                                     encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k != "files"}, indent=2, default=str))
    print("\n".join(f"→ {v}" for v in files.values()))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
