"""Generate manuscript-ready Markdown & LaTeX (booktabs) tables and PRISMA Methods text.

Reads strictly from data/audited/, data/compiled/, data/manifests/extraction_log.jsonl,
and outputs/tables/ to produce:
  - outputs/manuscript/prisma_methods_audit.md
  - outputs/manuscript/manuscript_tables.md
  - outputs/manuscript/manuscript_tables.tex

Usage:
    python src/export_manuscript.py
"""

import json
from pathlib import Path
import pandas as pd

from audit_diff import normalize_cell

ROOT = Path(__file__).resolve().parent.parent
COMPILED_DIR = ROOT / "data" / "compiled"
AUDITED_DIR = ROOT / "data" / "audited"
TABLES_DIR = ROOT / "outputs" / "tables"
MANIFEST_LOG = ROOT / "data" / "manifests" / "extraction_log.jsonl"
OUT_DIR = ROOT / "outputs" / "manuscript"

# Concise manuscript-friendly study labels for Table 1
STUDY_SHORT_LABELS = {
    "Chang2025": ("Chang et al. (2025)", "EMNLP 2025", "GPT-2 (5 BabyLM/WebText variants)", "10M, 100M, 40GB"),
    "Howitt2024": ("Howitt et al. (2024)", "CoNLL 2024", "Gulordava LSTM (Baseline, Cleft, Topic)", "90M (+864 aug.)"),
    "Lan2024": ("Lan et al. (2024/2026)", "Linguistic Inquiry", "LSTM, Transformer, GPT-2/J/3", "8.6M–402B (+200 aug.)"),
    "Cacioli2026": ("Cacioli (2026)", "CDL 2026", "BabyBERTa (PCFG & Random Control)", "1.25M, 2.5M, 5M"),
    "Madhyastha2026": ("Madhyastha & Adamcová (2026)", "Findings ACL 2026", "GPT-2-small (9 WM attention variants)", "10M, 100M"),
    "Mita2026": ("Mita et al. (2026)", "BabyLM Workshop", "GPT-2-small (BL, Dyck, MS, BCC)", "33.3M/lang (100M tri.)"),
    "Noh2026": ("Noh & Song (2026)", "Findings ACL 2026", "24 BabyLMs (MLM/CLM/Hybrid) + 4 base", "10M, 100M, >1B"),
    "Padovani2025": ("Padovani et al. (2025)", "EMNLP 2025", "GPT-2 (CLM), RoBERTa (MLM)", "4.3M (CHILDES/Wiki)"),
    "Thamma2026": ("Thamma & Heilbron (2026)", "TACL 2026", "GPT-2 13.7M (Perfect vs. Fleeting Mem.)", "10M, 100M"),
    "Yang2026": ("Yang et al. (2026)", "arXiv Preprint", "GPT-2, LSTM, 5-gram, TPT (POSH-Bench)", "10M–100M, 40GB"),
}


def tex_escape(val: object) -> str:
    s = str(val)
    replacements = [
        ("\\", r"\textbackslash{}"),
        ("&", r"\&"),
        ("%", r"\%"),
        ("$", r"\$"),
        ("#", r"\#"),
        ("_", r"\_"),
        ("{", r"\{"),
        ("}", r"\}"),
        ("~", r"\textasciitilde{}"),
        ("^", r"\textasciicircum{}"),
        ("≤", r"$\le$"),
        ("<=", r"$\le$"),
        ("–", "--"),
        ("—", "---"),
        ("±", r"$\pm$"),
        ("→", r"$\rightarrow$"),
        ("×", r"$\times$"),
        ("Δ", r"$\Delta$"),
        ("á", r"\'{a}"),
    ]
    for old, new in replacements:
        s = s.replace(old, new)
    return s


def md_table(headers: list[str], rows: list[list[str]], align: list[str] | None = None) -> str:
    if align is None:
        align = ["l"] * len(headers)
    sep = []
    for a in align:
        if a == "r":
            sep.append("---:")
        elif a == "c":
            sep.append(":---:")
        else:
            sep.append("---")
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(sep) + " |",
    ]
    for r in rows:
        lines.append("| " + " | ".join(str(x) for x in r) + " |")
    return "\n".join(lines)


def tex_table(
    caption: str,
    label: str,
    colspec: str,
    headers: list[str],
    rows: list[list[str]],
    notes: str = "",
    wide: bool = True,
) -> str:
    env = "table*" if wide else "table"
    lines = [
        f"\\begin{{{env}}}[t]",
        "\\centering",
        "\\small",
        f"\\caption{{{caption}}}",
        f"\\label{{{label}}}",
        f"\\begin{{tabular}}{{{colspec}}}",
        "\\toprule",
        " & ".join(f"\\textbf{{{tex_escape(h)}}}" for h in headers) + r" \\",
        "\\midrule",
    ]
    for r in rows:
        if r == ["__MIDRULE__"]:
            lines.append("\\midrule")
        else:
            lines.append(" & ".join(tex_escape(x) for x in r) + r" \\")
    lines.extend(
        [
            "\\bottomrule",
            "\\end{tabular}",
        ]
    )
    if notes:
        lines.append(f"\\\\[4pt]\\raggedright\\footnotesize\\textit{{Note.}} {tex_escape(notes)}")
    lines.append(f"\\end{{{env}}}")
    return "\n".join(lines)


def compute_audit_stats() -> dict:
    stats = {}
    tot_matched = tot_added = tot_removed = tot_diffs = tot_cells = 0
    for key, fname in [("group_a", "group_a_factorial.csv"), ("group_b", "group_b_minimal_pairs.csv")]:
        df1 = pd.read_csv(COMPILED_DIR / fname, dtype=str, keep_default_na=False)
        df2 = pd.read_csv(AUDITED_DIR / fname, dtype=str, keep_default_na=False)
        compare_cols = [c for c in df1.columns if c in df2.columns and not c.startswith("coder2_")]
        merged = df1.merge(df2, on="obs_id", how="outer", suffixes=("_c1", "_c2"), indicator=True)
        added = int((merged["_merge"] == "right_only").sum())
        removed = int((merged["_merge"] == "left_only").sum())
        both = merged[merged["_merge"] == "both"]

        col_counts: dict[str, int] = {}
        n_diffs = 0
        n_cells = len(both) * (len(compare_cols) - 1)
        for col in compare_cols:
            if col == "obs_id":
                continue
            m = both[both[f"{col}_c1"].map(normalize_cell) != both[f"{col}_c2"].map(normalize_cell)]
            if len(m):
                col_counts[col] = len(m)
                n_diffs += len(m)

        agree = 100.0 * (1.0 - n_diffs / n_cells) if n_cells else 100.0
        stats[key] = {
            "matched": len(both),
            "added": added,
            "removed": removed,
            "final_rows": len(df2),
            "diffs": n_diffs,
            "cells": n_cells,
            "agreement_pct": agree,
            "col_counts": col_counts,
        }
        tot_matched += len(both)
        tot_added += added
        tot_removed += removed
        tot_diffs += n_diffs
        tot_cells += n_cells

    stats["combined"] = {
        "matched": tot_matched,
        "added": tot_added,
        "removed": tot_removed,
        "final_rows": stats["group_a"]["final_rows"] + stats["group_b"]["final_rows"],
        "diffs": tot_diffs,
        "cells": tot_cells,
        "agreement_pct": 100.0 * (1.0 - tot_diffs / tot_cells) if tot_cells else 100.0,
    }

    # Read latest extraction log per study
    latest_runs = {}
    if MANIFEST_LOG.exists():
        for line in MANIFEST_LOG.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            rec = json.loads(line)
            latest_runs[rec["study_id"]] = rec
    stats["latest_runs"] = latest_runs
    return stats


def build_all() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    t1 = pd.read_csv(TABLES_DIR / "table_1_study_overview.csv", keep_default_na=False)
    t2 = pd.read_csv(TABLES_DIR / "table_2_group_a_bijectivity_islands.csv", keep_default_na=False)
    t3 = pd.read_csv(TABLES_DIR / "table_3_group_a_lan_scaling.csv", keep_default_na=False)
    t4 = pd.read_csv(TABLES_DIR / "table_4_group_b_dev_scaling.csv", keep_default_na=False)
    t5 = pd.read_csv(TABLES_DIR / "table_5_group_b_objective_split.csv", keep_default_na=False)
    t6 = pd.read_csv(TABLES_DIR / "table_6_intervention_synthesis.csv", keep_default_na=False)
    audit = compute_audit_stats()

    # --- TABLE 1: Study Overview ---
    t1_headers = ["Study", "Group", "Venue", "Models Evaluated", "Training Scale", "Obs.", "PoS Stance"]
    t1_rows = []
    for _, r in t1.iterrows():
        sid = r["study_id"]
        cite, venue, models, scale = STUDY_SHORT_LABELS[sid]
        t1_rows.append([cite, r["synthesis_group"], venue, models, scale, str(r["n_observations"]), r["pos_stance"]])

    # --- TABLE 2: Group A Factorial Synthesis ---
    t2_headers = [
        "Dev. Tier",
        "Region",
        "FGE [-gap] Pass",
        "UGE [+gap] Pass",
        "Full Bijectivity",
        "Island Suppression (Full / Partial / Fail)",
    ]
    t2_rows = []
    for _, r in t2.iterrows():
        fge_s = f"{r['fge_pass_n']}/{r['fge_eval_n']} ({float(r['fge_pass_pct']):.1f}%)"
        uge_s = f"{r['uge_pass_n']}/{r['uge_eval_n']} ({float(r['uge_pass_pct']):.1f}%)"
        bij_s = f"{r['bijectivity_full_n']}/{r['bijectivity_eval_n']} ({float(r['bijectivity_full_pct']):.1f}%)"
        isl_s = f"{r['island_full_n']} / {r['island_partial_n']} / {r['island_failed_n']} (n={r['island_eval_n']})"
        t2_rows.append([r["dev_tier"], r["region"], fge_s, uge_s, bij_s, isl_s])

    # --- TABLE 3: Group B Scaling by Phenomenon ---
    t4_headers = [
        "Dev. Tier",
        "Phenomenon",
        "n (Studies)",
        "Mean ± SD (%)",
        "Median [Min–Max]",
        "Sig. >50% / <50%",
    ]
    t4_rows = []
    for _, r in t4.iterrows():
        mean_sd = f"{float(r['mean_acc']):.1f} ± {float(r['sd_acc']):.1f}" if str(r["sd_acc"]) != "" else f"{float(r['mean_acc']):.1f}"
        med_rng = f"{float(r['median_acc']):.1f} [{float(r['min_acc']):.1f}–{float(r['max_acc']):.1f}]"
        sig_s = f"{r['n_sig_above_50']}/{r['n_sig_tested']} ({r['n_sig_below_50']} <50%)" if int(r["n_sig_tested"]) > 0 else "NR"
        t4_rows.append([r["dev_tier"], r["phenomenon"], f"{r['n_obs']} ({r['n_studies']})", mean_sd, med_rng, sig_s])

    # --- TABLE 4: Group B Intervention Deltas ---
    t6_num = t6[t6["synthesis_group"] == "Group B"].copy()
    t6_num["mean_delta_num"] = pd.to_numeric(t6_num["mean_delta_pp"], errors="coerce")
    t6_num = t6_num.sort_values(["phenomenon", "mean_delta_num"], ascending=[True, False])
    t6_headers = ["Phenomenon", "Intervention Type", "Study", "n", "Mean Δ (pp)", "Range [Min, Max]"]
    t6_rows = []
    for _, r in t6_num.iterrows():
        t6_rows.append(
            [
                r["phenomenon"],
                r["intervention_type"],
                r["studies"],
                str(r["n_rows"]),
                f"{float(r['mean_delta_pp']):+.2f}",
                f"[{float(r['min_delta_pp']):+.1f}, {float(r['max_delta_pp']):+.1f}]",
            ]
        )

    # --- TABLE 5: PRISMA Inter-Coder Reliability ---
    ga_a, gb_a, cb_a = audit["group_a"], audit["group_b"], audit["combined"]
    t5_headers = ["Dataset", "Matched Rows", "Added", "Removed", "Cells Corrected / Total", "Cell Agreement"]
    t5_rows = [
        [
            "Group A (Factorial Surprisal)",
            str(ga_a["matched"]),
            str(ga_a["added"]),
            str(ga_a["removed"]),
            f"{ga_a['diffs']} / {ga_a['cells']:,}",
            f"{ga_a['agreement_pct']:.2f}%",
        ],
        [
            "Group B (Minimal-Pair Benchmarks)",
            str(gb_a["matched"]),
            str(gb_a["added"]),
            str(gb_a["removed"]),
            f"{gb_a['diffs']} / {gb_a['cells']:,}",
            f"{gb_a['agreement_pct']:.2f}%",
        ],
        [
            "Combined Audited Dataset",
            str(cb_a["matched"]),
            str(cb_a["added"]),
            str(cb_a["removed"]),
            f"{cb_a['diffs']} / {cb_a['cells']:,}",
            f"{cb_a['agreement_pct']:.2f}%",
        ],
    ]

    # --- Write manuscript_tables.md ---
    md_doc = f"""# Manuscript-Ready Synthesis Tables

Generated deterministically from `data/audited/` and `outputs/tables/`.

## Table 1: Overview of Included Primary Studies (k = {len(t1)}, N = {cb_a['final_rows']} Audited Observations)

{md_table(t1_headers, t1_rows, ['l', 'l', 'l', 'l', 'l', 'r', 'l'])}

*Note.* Every Group A study (3/3) concludes `Supports PoS`, whereas every Group B study (7/7) concludes `Mixed / Nuanced`.

---

## Table 2: Group A FGE vs. UGE Bijectivity Asymmetry and Island Suppression (Chang et al., 2025; Howitt et al., 2024)

{md_table(t2_headers, t2_rows, ['l', 'l', 'r', 'r', 'r', 'l'])}

*Note.* Across all 47 Group A island-suppression evaluations, only 3 (6.4%) achieve Full (Zero CI) suppression: pretrained GPT-2 in Chang et al. (2025) (`Chang2025_006`, `Chang2025_009`) and data-augmented Cleft-RNN on Wh-Object islands in Howitt et al. (2024) (`Howitt2024_012`). In Lan et al. (2024/2026), adding 200 targeted sentences to Wikipedia Transformer (90M) increased 2×2 DiD accuracy from 14.4% to 65.5% (+51.1 pp) on Parasitic Gaps and from 56.7% to 97.2% (+40.5 pp) on ATB movement.

---

## Table 3: Group B Minimal-Pair Accuracy Across Developmental Tiers and Phenomena

{md_table(t4_headers, t4_rows, ['l', 'l', 'r', 'r', 'r', 'r'])}

*Note.* Excludes plot-only rows (`Thamma2026`, `Yang2026` Exp. 3), `Noh2026` final-token surprisal *t*-statistics, and `Yang2026` fine-grained island subtypes (using `Island (Aggregate)` to prevent double-counting). Two-sided χ² tests in `Yang2026` flag significantly below-chance (<50%) accuracies as significant; `Sig. >50% / <50%` separates genuine above-chance acquisition from significantly below-chance scores.

---

## Table 4: Group B Intervention Effects Relative to Matched Baselines

{md_table(t6_headers, t6_rows, ['l', 'l', 'l', 'r', 'r', 'r'])}

*Note.* Positive Δ indicates higher accuracy than the study's matched baseline. Plot-only interventions (`Thamma2026` Fleeting Memory: significant gains on 2/2 Simple Filler-Gap and 1/2 Island panels; `Yang2026` Exp. 3: Tree-Planted Transformer tracks baseline while combined Dyck + Dynamic Recency selectively aids islands) are reported qualitatively in `table_6_intervention_synthesis.csv`.

---

## Table 5: PRISMA Coder 1 (Deterministic LLM) vs. Coder 2 (Human Audit) Reliability

{md_table(t5_headers, t5_rows, ['l', 'r', 'r', 'r', 'r', 'r'])}
"""
    (OUT_DIR / "manuscript_tables.md").write_text(md_doc, encoding="utf-8")

    # --- Write manuscript_tables.tex ---
    tex_blocks = [
        "% Auto-generated by src/export_manuscript.py from data/audited/",
        "% Requires: \\usepackage{booktabs}",
        "",
        tex_table(
            caption=f"Overview of included primary studies ($k = {len(t1)}$, $N = {cb_a['final_rows']}$ audited observations).",
            label="tab:study-overview",
            colspec="lllllr l".replace(" ", ""),
            headers=t1_headers,
            rows=t1_rows,
            notes="All Group A (factorial regional surprisal) studies (3/3) conclude Supports PoS, whereas all Group B (minimal-pair benchmark) studies (7/7) conclude Mixed / Nuanced.",
            wide=True,
        ),
        "",
        tex_table(
            caption="Group A FGE vs. UGE bijectivity pass rates and island suppression outcomes (Chang et al., 2025; Howitt et al., 2024).",
            label="tab:group-a-synthesis",
            colspec="llrrrl",
            headers=t2_headers,
            rows=t2_rows,
            notes="Only 3/47 (6.4%) Group A island evaluations achieve Full (Zero CI) suppression: pretrained GPT-2 in Chang et al. (2025) and data-augmented Cleft-RNN on Wh-Object islands in Howitt et al. (2024).",
            wide=True,
        ),
        "",
        tex_table(
            caption="Group B minimal-pair benchmark accuracy across developmental tiers and phenomena.",
            label="tab:group-b-scaling",
            colspec="llrrrr",
            headers=t4_headers,
            rows=t4_rows,
            notes="Excludes plot-only rows, Noh & Song (2026) t-statistics, and Yang et al. (2026) fine-grained island subtypes to avoid double-counting. Sig. >50% / <50% separates above-chance acquisition from significantly below-chance two-sided chi-squared results.",
            wide=True,
        ),
        "",
        tex_table(
            caption="Group B intervention accuracy changes relative to matched baselines (percentage points).",
            label="tab:group-b-interventions",
            colspec="lllrrr",
            headers=t6_headers,
            rows=t6_rows,
            notes="Derived from author-reported deltas (Mita et al., 2026; Cacioli, 2026 prose) and matched-baseline differences (Cacioli, 2026 Fig. 5; Madhyastha & Adamcova, 2026 Fig. 2; Yang et al., 2026 BABY_filtered vs. BABY+).",
            wide=True,
        ),
        "",
        tex_table(
            caption="PRISMA Coder 1 (deterministic LLM) vs. Coder 2 (human) inter-coder audit summary.",
            label="tab:prisma-audit",
            colspec="lrrrrr",
            headers=t5_headers,
            rows=t5_rows[:-1] + [["__MIDRULE__"], t5_rows[-1]],
            notes="Cell agreement is computed across all matched non-audit columns after whitespace, float, and boolean-case normalization (src/audit_diff.py).",
            wide=True,
        ),
    ]
    (OUT_DIR / "manuscript_tables.tex").write_text("\n".join(tex_blocks) + "\n", encoding="utf-8")

    # --- Write prisma_methods_audit.md ---
    models_used = sorted({r.get("model", "unknown") for r in audit["latest_runs"].values()})
    prompt_versions = sorted({r.get("prompt_version", "unknown") for r in audit["latest_runs"].values()})

    ga_cols_str = ", ".join(f"`{k}` ({v})" for k, v in sorted(ga_a["col_counts"].items(), key=lambda x: -x[1]))
    gb_cols_str = ", ".join(f"`{k}` ({v})" for k, v in sorted(gb_a["col_counts"].items(), key=lambda x: -x[1]))

    prisma_md = f"""# PRISMA Methods: Data Extraction & Dual-Coder Audit Protocol

*(Ready-to-paste draft for your Methods section; all metrics are computed deterministically from `data/compiled/`, `data/audited/`, and `data/manifests/extraction_log.jsonl`.)*

## Structured Data Extraction and Verification

To ensure reproducible, auditable extraction across heterogeneous experimental designs, we implemented a two-stage dual-coder pipeline following PRISMA reporting guidelines. Each included primary source ($k = {len(t1)}$; 3 Group A factorial regional surprisal studies and 7 Group B minimal-pair benchmark studies) was SHA-256 hashed and logged alongside model identifiers, prompt hashes, and token counts in an immutable extraction manifest (`data/manifests/extraction_log.jsonl`).

**Coder 1 (Deterministic Schema-Constrained Extraction).** Initial extraction was performed at `temperature = 0.0` using `{", ".join(models_used)}` (`PROMPT_VERSION`: `{", ".join(prompt_versions)}`) constrained to strict Pydantic v2 JSON schemas (`src/schemas.py`) with controlled vocabularies for architectures, training objectives, developmental tiers (deterministically binned from numeric `token_budget_M`), interventions, constructions, and island types. Extraction rules explicitly prohibited visually estimating numeric values from unlabelled bar or line plots (enforcing `score_value = null` and `plot_only = true`), required separate rows for local versus global surprisal and for each island condition, and required an exact `source_location` and verbatim `evidence_quote` on every observation row. Post-extraction validation checks (`src/build_tables.py`) automatically verified label alignment (`[gap+]` $\\rightarrow$ `uge_coef`, `[gap-]` $\\rightarrow$ `fge_coef`) and developmental-tier boundaries before freezing the unedited Coder 1 baseline (`data/compiled/`).

**Coder 2 (100% Human Audit and Automated Diff Logging).** A human reviewer (Coder 2) independently audited 100% of extracted metadata rows ($k = {len(t1)}$) and observation rows ($N = {cb_a['matched']}$ Coder 1 rows) directly against the source PDFs, verifying numeric transcription, sign conventions, statistical test attribution, and structural key uniqueness, and recording verification status and rationale on every row (`data/audited/`). Automated cell-level comparison (`src/audit_diff.py`) between the frozen Coder 1 baseline and the finalized Coder 2 dataset yielded an overall cell-level agreement of **{cb_a['agreement_pct']:.2f}%** ({cb_a['diffs']} / {cb_a['cells']:,} matched cells revised; {cb_a['added']} rows added; {cb_a['removed']} rows removed; final audited dataset $N = {cb_a['final_rows']}$ observations):

- **Group A (Factorial Regional Surprisal):** {ga_a['matched']} matched rows, {ga_a['added']} added, {ga_a['removed']} removed; **{ga_a['agreement_pct']:.2f}%** cell-level agreement ({ga_a['diffs']} / {ga_a['cells']:,} cells revised across {ga_cols_str}). Revisions primarily reflected schema refinements (distinguishing Appendix D `Corpus Filtering` ablations from full-corpus baselines in Chang et al., 2025; separating `Topicalization (With Intro)` vs. `Topicalization (Without Intro)` in Howitt et al., 2024; standardizing multi-metric `p_value` notation and augmented model names) plus 3 sign corrections on non-significant coefficients in Chang et al. (2025) Table 3.
- **Group B (Binary Minimal-Pair Benchmarks):** {gb_a['matched']} matched rows, **{gb_a['added']} added** (`Yang2026_175`–`180`, capturing Experiment 3 plot-only conditions for Tree-Planted Transformer, combined Dyck + Dynamic Recency, and the 10-epoch vanilla baseline), {gb_a['removed']} removed; **{gb_a['agreement_pct']:.2f}%** cell-level agreement ({gb_a['diffs']} / {gb_a['cells']:,} cells revised across {gb_cols_str}). Revisions primarily reflected disaggregating High-Frequency vs. Low-Frequency wanna-contraction rows in Noh & Song (2026), distinguishing Dutch `BLiMP-NL` from English `BLiMP` in Mita et al. (2026), qualifying Real-vs.-Random control $p$-values in Cacioli (2026), and correcting single- vs. combined-bias quote attribution in Yang et al. (2026).

All frozen Coder 1 outputs, finalized Coder 2 CSVs, cell-level discrepancy logs (`audit_diff_*.csv`), and deterministic synthesis scripts (`src/analyze.py`, `src/export_manuscript.py`) are version-controlled in the accompanying repository for full auditability.
"""
    (OUT_DIR / "prisma_methods_audit.md").write_text(prisma_md, encoding="utf-8")

    print("Manuscript assets generated!")
    print(f"  - {OUT_DIR / 'prisma_methods_audit.md'}")
    print(f"  - {OUT_DIR / 'manuscript_tables.md'}")
    print(f"  - {OUT_DIR / 'manuscript_tables.tex'}")


if __name__ == "__main__":
    build_all()
