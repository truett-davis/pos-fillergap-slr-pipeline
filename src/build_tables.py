"""Compile raw JSON extractions into tidy CSVs and a Coder-2 auditable Excel workbook.

Usage:
    python src/build_tables.py
"""

import json
from pathlib import Path

import pandas as pd
import yaml
from openpyxl import load_workbook
from openpyxl.styles import Alignment, Font, PatternFill

ROOT = Path(__file__).resolve().parent.parent
MANIFEST_PATH = ROOT / "config" / "studies.yaml"
RAW_DIR = ROOT / "data" / "raw_extractions"
OUT_DIR = ROOT / "data" / "compiled"

AUDIT_COLUMNS = {
    "coder2_verified": "",
    "coder2_correction": "",
    "coder2_notes": "",
}


def style_workbook(xlsx_path: Path) -> None:
    wb = load_workbook(xlsx_path)
    header_fill = PatternFill("solid", fgColor="1F3864")
    header_font = Font(bold=True, color="FFFFFF")
    audit_fill = PatternFill("solid", fgColor="FFF2CC")

    for ws in wb.worksheets:
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = ws.dimensions
        for col_idx, cell in enumerate(ws[1], start=1):
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
            col_letter = cell.column_letter
            max_len = max(
                (len(str(ws.cell(row=r, column=col_idx).value or "")) for r in range(1, ws.max_row + 1)),
                default=12,
            )
            ws.column_dimensions[col_letter].width = min(max(max_len + 3, 14), 48)
            if str(cell.value).startswith("coder2_"):
                for r in range(2, ws.max_row + 1):
                    ws.cell(row=r, column=col_idx).fill = audit_fill

    wb.save(xlsx_path)


def main() -> None:
    manifest = yaml.safe_load(MANIFEST_PATH.read_text(encoding="utf-8"))
    manifest_by_id = {s["study_id"]: s for s in manifest["studies"]}

    meta_rows = []
    group_a_rows = []
    group_b_rows = []

    for json_path in sorted(RAW_DIR.glob("*.json")):
        payload = json.loads(json_path.read_text(encoding="utf-8"))
        meta = payload["metadata"]
        sid = meta["study_id"]
        m_cfg = manifest_by_id.get(sid, {})
        group = m_cfg.get("synthesis_group", "Unknown")

        meta_rows.append(
            {
                "study_id": sid,
                "synthesis_group": group,
                "venue_type": m_cfg.get("venue_type", ""),
                "citation_apa": m_cfg.get("citation_apa", ""),
                "code_data_url": m_cfg.get("code_data_url", ""),
                "primary_models": meta["primary_models"],
                "training_corpora": meta["training_corpora"],
                "pos_stance": meta["pos_stance"],
                "notes": meta["notes"],
                **AUDIT_COLUMNS,
            }
        )

        target_list = group_a_rows if group == "Group A" else group_b_rows
        for idx, obs in enumerate(payload["observations"], start=1):
            row = {"obs_id": f"{sid}_{idx:03d}", "study_id": sid, **obs, **AUDIT_COLUMNS}
            target_list.append(row)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    df_meta = pd.DataFrame(meta_rows)
    df_a = pd.DataFrame(group_a_rows)
    df_b = pd.DataFrame(group_b_rows)

    df_meta.to_csv(OUT_DIR / "study_metadata.csv", index=False)
    df_a.to_csv(OUT_DIR / "group_a_factorial.csv", index=False)
    df_b.to_csv(OUT_DIR / "group_b_minimal_pairs.csv", index=False)

    xlsx_path = OUT_DIR / "slr_extraction_master.xlsx"
    with pd.ExcelWriter(xlsx_path, engine="openpyxl") as writer:
        df_meta.to_excel(writer, sheet_name="Study_Metadata", index=False)
        df_a.to_excel(writer, sheet_name="Group_A_Factorial", index=False)
        df_b.to_excel(writer, sheet_name="Group_B_MinimalPairs", index=False)

    style_workbook(xlsx_path)
    print(f"Compiled: {len(df_meta)} studies | {len(df_a)} Group A rows | {len(df_b)} Group B rows")
    print(f"Workbook ready for Coder 2 audit: {xlsx_path}")


if __name__ == "__main__":
    main()
