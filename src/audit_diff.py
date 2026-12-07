"""Compare Coder 1 (compiled LLM extraction) vs. Coder 2 (human-audited CSVs).

Generates a transparent inter-coder / correction audit report for your PRISMA Methods section.

Usage:
    python src/audit_diff.py
"""

from decimal import Decimal, InvalidOperation
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
COMPILED_DIR = ROOT / "data" / "compiled"
AUDITED_DIR = ROOT / "data" / "audited"

FILES = [
    ("Group_A_Factorial", "group_a_factorial.csv", "obs_id"),
    ("Group_B_MinimalPairs", "group_b_minimal_pairs.csv", "obs_id"),
]


def normalize_cell(val: object) -> str:
    """Normalize whitespace, numeric formatting (10.0 vs 10), and Excel booleans (TRUE vs True)."""
    s = str(val).strip()
    if not s:
        return ""
    if s.lower() in ("true", "false"):
        return s.capitalize()
    try:
        d = Decimal(s)
        if d.is_finite():
            norm = format(d.normalize(), "f")
            return "0" if norm == "-0" else norm
    except InvalidOperation:
        pass
    return s


def audit_pair(label: str, filename: str, key: str) -> None:
    c1_path = COMPILED_DIR / filename
    c2_path = AUDITED_DIR / filename
    if not c1_path.exists() or not c2_path.exists():
        print(f"[SKIP] {label}: place human-audited copy at {c2_path}")
        return

    df1 = pd.read_csv(c1_path, dtype=str, keep_default_na=False)
    df2 = pd.read_csv(c2_path, dtype=str, keep_default_na=False)

    compare_cols = [c for c in df1.columns if c in df2.columns and not c.startswith("coder2_")]
    merged = df1.merge(df2, on=key, how="outer", suffixes=("_c1", "_c2"), indicator=True)

    added = (merged["_merge"] == "right_only").sum()
    removed = (merged["_merge"] == "left_only").sum()
    both = merged[merged["_merge"] == "both"]

    diffs = []
    total_cells = len(both) * (len(compare_cols) - 1)
    for col in compare_cols:
        if col == key:
            continue
        c1_norm = both[f"{col}_c1"].map(normalize_cell)
        c2_norm = both[f"{col}_c2"].map(normalize_cell)
        mismatches = both[c1_norm != c2_norm]
        for _, row in mismatches.iterrows():
            diffs.append(
                {
                    key: row[key],
                    "column": col,
                    "coder1_llm": row[f"{col}_c1"],
                    "coder2_human": row[f"{col}_c2"],
                }
            )

    agreement_pct = 100.0 * (1 - len(diffs) / total_cells) if total_cells else 100.0
    print(f"=== {label} ===")
    print(f"Rows matched: {len(both)} | Added by Coder 2: {added} | Removed by Coder 2: {removed}")
    print(f"Cell-level agreement: {agreement_pct:.2f}% ({len(diffs)} / {total_cells} cells corrected)\n")

    if diffs:
        out_diff = AUDITED_DIR / f"audit_diff_{filename}"
        pd.DataFrame(diffs).to_csv(out_diff, index=False)
        print(f"Detailed discrepancy log saved to: {out_diff}\n")


def main() -> None:
    for label, filename, key in FILES:
        audit_pair(label, filename, key)


if __name__ == "__main__":
    main()
