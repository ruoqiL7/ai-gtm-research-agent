"""Combine one search's outputs into a formatted Excel workbook.

Usage:
    python scripts/export_excel.py <search_id>

Reads  output/<search_id>_{outreach,contacts,brands,channels}.csv and _summary.json (any that exist)
Writes output/<search_id>_leads.xlsx with one sheet each, wrapped text, filters, frozen headers,
and colour by email status.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Alignment, Font, PatternFill

OUT = Path(__file__).resolve().parents[1] / "output"

SHEETS = [  # (csv suffix, sheet name, preferred column order)
    ("outreach", "Email Drafts", ["brand", "contact_name", "contact_title", "email",
                                  "email_verification_status", "status", "language",
                                  "company_hq_country", "subject", "body", "notes"]),
    ("contacts", "Contacts", ["brand_key", "full_name", "job_title", "relevance", "email",
                              "email_verification_status", "linkedin_url", "issues",
                              "review_status", "outreach_status"]),
    ("brands", "Brands", ["brand_name", "company_name", "entity_type", "category", "website",
                          "main_products", "existing_marketplaces", "qualification_reason", "issues"]),
    ("channels", "Company Channels", ["brand_key", "channel_type", "value", "verification_status",
                                      "sources"]),
]

STATUS_FILL = {
    "Provider Verified": "C6EFCE",
    "Published on Official Website": "C6EFCE",
    "Unverified": "FFEB9C",
    "Needs Manual Review": "FFC7CE",
    "Conflicting Information": "FFC7CE",
    "Not Found": "EDEDED",
}
WIDE = {"body": 70, "subject": 40, "qualification_reason": 50, "issues": 45, "notes": 35,
        "main_products": 35, "sources": 45, "linkedin_url": 35, "value": 40}


def ordered(df: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    first = [c for c in cols if c in df.columns]
    return df[first + [c for c in df.columns if c not in first]]


def main(search_id: str) -> None:
    target = OUT / f"{search_id}_leads.xlsx"
    written = []
    with pd.ExcelWriter(target, engine="openpyxl") as xw:
        for suffix, sheet, cols in SHEETS:
            f = OUT / f"{search_id}_{suffix}.csv"
            if f.exists():
                ordered(pd.read_csv(f, encoding="utf-8-sig"), cols).to_excel(xw, sheet_name=sheet, index=False)
                written.append(sheet)
        s = OUT / f"{search_id}_summary.json"
        if s.exists():
            data = json.loads(s.read_text(encoding="utf-8"))
            data.pop("files", None)
            rows = [(k, json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v)
                    for k, v in data.items()]
            pd.DataFrame(rows, columns=["metric", "value"]).to_excel(xw, sheet_name="Summary", index=False)
            written.append("Summary")
    if not written:
        sys.exit(f"No output files found for '{search_id}' in {OUT}")

    wb = load_workbook(target)
    for ws in wb.worksheets:
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = ws.dimensions
        headers = [c.value for c in ws[1]]
        for cell in ws[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="305496")
        for i, h in enumerate(headers, start=1):
            col = ws.cell(row=1, column=i).column_letter
            ws.column_dimensions[col].width = WIDE.get(h, 20)
        status_cols = [i for i, h in enumerate(headers, start=1)
                       if h in ("email_verification_status", "verification_status")]
        for row in ws.iter_rows(min_row=2):
            for cell in row:
                cell.alignment = Alignment(wrap_text=True, vertical="top")
            for i in status_cols:
                fill = STATUS_FILL.get(str(row[i - 1].value))
                if fill:
                    row[i - 1].fill = PatternFill("solid", fgColor=fill)
    wb.save(target)
    print(f"Wrote {target} with sheets: {', '.join(written)}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
