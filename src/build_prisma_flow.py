"""Generate PRISMA 2020 two-arm flow diagram and methodological quality appraisal.

Reads:
  - data/manifests/prisma_screening_log.csv
  - data/audited/study_metadata.csv
  - data/audited/group_a_factorial.csv
  - data/audited/group_b_minimal_pairs.csv

Writes:
  - outputs/figures/fig0_prisma_flow.png (300 DPI) & .pdf (vector)
  - outputs/tables/table_quality_appraisal.csv
  - outputs/manuscript/quality_appraisal.md

Usage:
    python src/build_prisma_flow.py
"""

from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

ROOT = Path(__file__).resolve().parent.parent
SCREENING_CSV = ROOT / "data" / "manifests" / "prisma_screening_log.csv"
AUDITED_DIR = ROOT / "data" / "audited"
OUT_FIGS = ROOT / "outputs" / "figures"
OUT_TABLES = ROOT / "outputs" / "tables"
OUT_MS = ROOT / "outputs" / "manuscript"

REASON_LABELS = {
    "EXC_COMP": "No filler-gap/island target (EXC_COMP)",
    "EXC_INT": "No bounded token budget (EXC_INT)",
    "EXC_OUT": "Ineligible eval metric (EXC_OUT)",
    "EXC_LIT": "Excluded literature type (EXC_LIT)",
    "EXC_DATE": "Published pre-2022 (EXC_DATE)",
    "EXC_LANG": "Non-English (EXC_LANG)",
    "EXC_POP": "No LM evaluated (EXC_POP)",
    "EXC_SRC": "Excluded source type (EXC_SRC)",
    "EXC_QA": "Failed QA threshold (EXC_QA)",
    "PENDING_REASON": "Reason pending (R009)",
}


def draw_box(
    ax: plt.Axes,
    x: float,
    y: float,
    w: float,
    h: float,
    text: str,
    facecolor: str = "#FFFFFF",
    edgecolor: str = "#2B2B2B",
    lw: float = 1.1,
    fontsize: float = 8.4,
    ha: str = "left",
    bold_first_line: bool = False,
) -> None:
    box = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle="round,pad=0.008,rounding_size=0.012",
        facecolor=facecolor,
        edgecolor=edgecolor,
        linewidth=lw,
        zorder=3,
    )
    ax.add_patch(box)

    if bold_first_line and "\n" in text:
        first, rest = text.split("\n", 1)
        tx = x + w / 2 if ha == "center" else x + 0.014
        ax.text(
            tx,
            y + h - 0.018,
            first,
            ha=ha,
            va="top",
            fontsize=fontsize + 0.2,
            fontweight="bold",
            color="#1A1A1A",
            zorder=4,
        )
        ax.text(
            tx,
            y + h - 0.046,
            rest,
            ha=ha,
            va="top",
            fontsize=fontsize - 0.2,
            color="#222222",
            linespacing=1.32,
            zorder=4,
        )
    else:
        tx = x + w / 2 if ha == "center" else x + 0.014
        ty = y + h / 2 if ha == "center" else y + h - 0.016
        va = "center" if ha == "center" else "top"
        ax.text(
            tx,
            ty,
            text,
            ha=ha,
            va=va,
            fontsize=fontsize,
            fontweight="bold" if bold_first_line else "normal",
            color="#1A1A1A",
            linespacing=1.32,
            zorder=4,
        )


def draw_arrow(ax: plt.Axes, x1: float, y1: float, x2: float, y2: float) -> None:
    ax.annotate(
        "",
        xy=(x2, y2),
        xytext=(x1, y1),
        arrowprops=dict(arrowstyle="-|>,head_width=0.28,head_length=0.45", color="#333333", lw=1.2),
        zorder=2,
    )


def build_prisma_diagram() -> dict:
    df = pd.read_csv(SCREENING_CSV, dtype=str, keep_default_na=False)
    for col in df.columns:
        df[col] = df[col].str.strip()

    # Split left arm (databases) vs right arm (other methods / snowballing)
    db = df[df["source_db"] != "Snowballing"].copy()
    oth = df[df["source_db"] == "Snowballing"].copy()

    # Left arm counts
    n_db_total = len(db)
    db_by_src = db["source_db"].value_counts().to_dict()
    n_dup = int((db["dedup_status"] == "Duplicate").sum())
    db_uniq = db[db["dedup_status"] == "Unique"]
    n_screened = len(db_uniq)
    ti_exc = db_uniq[db_uniq["ti_ab_decision"] == "Exclude"]
    n_ti_exc = len(ti_exc)
    ti_reasons = ti_exc["ti_ab_reason"].value_counts().to_dict()

    db_ft = db_uniq[db_uniq["ti_ab_decision"] == "Pass_to_FullText"]
    n_db_sought = len(db_ft)
    n_db_not_ret = int((db_ft["fulltext_retrieved"] != "Yes_PDF").sum())
    db_ass = db_ft[db_ft["fulltext_retrieved"] == "Yes_PDF"]
    n_db_assessed = len(db_ass)
    ft_exc = db_ass[db_ass["fulltext_decision"] == "Exclude"]
    n_ft_exc = len(ft_exc)
    ft_reasons = ft_exc["fulltext_reason"].value_counts().to_dict()
    db_inc = db_ass[db_ass["fulltext_decision"] == "Include"]
    n_db_inc = len(db_inc)

    # Right arm counts (citation chasing / snowballing)
    n_oth_id = len(oth)
    n_oth_not_ret = int((oth["fulltext_retrieved"] != "Yes_PDF").sum())
    oth_ass = oth[oth["fulltext_retrieved"] == "Yes_PDF"]
    n_oth_assessed = len(oth_ass)
    n_oth_exc = int((oth_ass["fulltext_decision"] == "Exclude").sum())
    n_oth_inc = int((oth_ass["fulltext_decision"] == "Include").sum())

    # Combined included
    all_inc = pd.concat([db_inc, oth_ass[oth_ass["fulltext_decision"] == "Include"]], ignore_index=True)
    n_total_inc = len(all_inc)
    n_grp_a = int((all_inc["Final Determination"] == "Group A").sum())
    n_grp_b = n_total_inc - n_grp_a

    # Sanity assertions
    assert n_db_total - n_dup == n_screened
    assert n_screened - n_ti_exc == n_db_sought
    assert n_db_sought - n_db_not_ret == n_db_assessed
    assert n_db_assessed - n_ft_exc == n_db_inc
    assert n_db_inc + n_oth_inc == n_total_inc

    # Format breakdowns
    src_lines = "\n".join(f"• {k}: n = {v}" for k, v in sorted(db_by_src.items(), key=lambda x: -x[1]))
    ti_lines = "\n".join(f"• {REASON_LABELS.get(k, k)}: n = {v}" for k, v in sorted(ti_reasons.items(), key=lambda x: -x[1]))
    ft_lines = "\n".join(f"• {REASON_LABELS.get(k, k)}: n = {v}" for k, v in sorted(ft_reasons.items(), key=lambda x: -x[1]))

    # Plot PRISMA 2020 flow diagram
    fig, ax = plt.subplots(figsize=(13.6, 9.2), dpi=150)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    # Top title & arm headers
    ax.text(
        0.525,
        0.975,
        "PRISMA 2020 Flow Diagram: Filler-Gap Dependencies & Poverty of the Stimulus in LMs",
        ha="center",
        va="center",
        fontsize=12.5,
        fontweight="bold",
        color="#1F3864",
    )

    draw_box(ax, 0.075, 0.905, 0.595, 0.042, "Identification of studies via databases and registers", facecolor="#D9E2F3", edgecolor="#1F3864", fontsize=9.2, ha="center", bold_first_line=True)
    draw_box(ax, 0.700, 0.905, 0.285, 0.042, "Identification via other methods", facecolor="#D9E2F3", edgecolor="#1F3864", fontsize=9.2, ha="center", bold_first_line=True)

    # Left vertical phase ribbons
    def draw_ribbon(y0: float, h: float, label: str, color: str) -> None:
        box = FancyBboxPatch(
            (0.015, y0),
            0.040,
            h,
            boxstyle="round,pad=0.004,rounding_size=0.01",
            facecolor=color,
            edgecolor="#1F3864",
            lw=1.0,
            zorder=3,
        )
        ax.add_patch(box)
        ax.text(0.035, y0 + h / 2, label, ha="center", va="center", rotation=90, fontsize=9.5, fontweight="bold", color="#1F3864", zorder=4)

    draw_ribbon(0.735, 0.155, "Identification", "#BDD7EE")
    draw_ribbon(0.210, 0.505, "Screening", "#FCE4D6")
    draw_ribbon(0.035, 0.155, "Included", "#E2EFDA")

    # --- ROW 1: Identification (y=0.735..0.890) ---
    draw_box(
        ax, 0.075, 0.735, 0.270, 0.155,
        f"Records from databases (n = {n_db_total}):\n{src_lines}",
        bold_first_line=True, fontsize=8.0,
    )
    draw_box(
        ax, 0.380, 0.755, 0.290, 0.115,
        f"Records removed before screening:\n• Duplicate records removed (n = {n_dup})\n• Marked ineligible by automation (n = 0)",
        facecolor="#FFF9F0", bold_first_line=True, fontsize=8.0,
    )
    draw_arrow(ax, 0.345, 0.812, 0.380, 0.812)

    draw_box(
        ax, 0.700, 0.755, 0.285, 0.115,
        f"Identified via other methods (n = {n_oth_id}):\n• Citation chasing / snowballing (n = {n_oth_id})\n  (Yang et al., 2026 — POSH-Bench)",
        bold_first_line=True, fontsize=7.9,
    )

    # --- ROW 2: Title/Abstract Screening (y=0.560..0.700) ---
    draw_box(
        ax, 0.075, 0.585, 0.270, 0.115,
        f"Records screened (Title & Abstract)\n(n = {n_screened})",
        ha="center", bold_first_line=True, fontsize=8.5,
    )
    draw_arrow(ax, 0.210, 0.735, 0.210, 0.700)

    draw_box(
        ax, 0.380, 0.560, 0.290, 0.155,
        f"Records excluded (n = {n_ti_exc}):\n{ti_lines}",
        facecolor="#FFF5F5", bold_first_line=True, fontsize=7.6,
    )
    draw_arrow(ax, 0.345, 0.642, 0.380, 0.642)

    # --- ROW 3: Retrieval (y=0.415..0.520) ---
    draw_box(
        ax, 0.075, 0.425, 0.270, 0.095,
        f"Reports sought for retrieval\n(n = {n_db_sought})",
        ha="center", bold_first_line=True, fontsize=8.5,
    )
    draw_arrow(ax, 0.210, 0.585, 0.210, 0.520)

    draw_box(
        ax, 0.380, 0.425, 0.290, 0.095,
        f"Reports not retrieved\n(n = {n_db_not_ret})",
        facecolor="#FFF9F0", ha="center", bold_first_line=True, fontsize=8.4,
    )
    draw_arrow(ax, 0.345, 0.472, 0.380, 0.472)

    draw_box(
        ax, 0.700, 0.425, 0.285, 0.095,
        f"Reports sought for retrieval (n = {n_oth_id})\nReports not retrieved (n = {n_oth_not_ret})",
        ha="center", bold_first_line=True, fontsize=8.1,
    )
    draw_arrow(ax, 0.842, 0.755, 0.842, 0.520)

    # --- ROW 4: Full-Text Eligibility (y=0.220..0.375) ---
    draw_box(
        ax, 0.075, 0.235, 0.270, 0.125,
        f"Reports assessed for eligibility\n(Full-Text PDF)\n(n = {n_db_assessed})",
        ha="center", bold_first_line=True, fontsize=8.5,
    )
    draw_arrow(ax, 0.210, 0.425, 0.210, 0.360)

    draw_box(
        ax, 0.380, 0.218, 0.290, 0.155,
        f"Reports excluded at full text (n = {n_ft_exc}):\n{ft_lines}",
        facecolor="#FFF5F5", bold_first_line=True, fontsize=7.6,
    )
    draw_arrow(ax, 0.345, 0.298, 0.380, 0.298)

    draw_box(
        ax, 0.700, 0.235, 0.285, 0.125,
        f"Reports assessed for eligibility (n = {n_oth_assessed})\nReports excluded (n = {n_oth_exc})\nReports included (n = {n_oth_inc})",
        ha="center", bold_first_line=True, fontsize=8.1,
    )
    draw_arrow(ax, 0.842, 0.425, 0.842, 0.360)

    # --- ROW 5: Final Included Box (y=0.035..0.185) ---
    draw_box(
        ax, 0.075, 0.035, 0.595, 0.150,
        f"Studies included in review (k = {n_total_inc}; N = 451 audited observations)\n"
        f"• Identified via databases: n = {n_db_inc}  |  Identified via citation chasing: n = {n_oth_inc}\n"
        f"• Group A (2×2 Factorial Regional Surprisal): k = {n_grp_a} studies (114 rows)\n"
        f"• Group B (Binary Minimal-Pair Benchmarks): k = {n_grp_b} studies (337 rows)",
        facecolor="#E2EFDA", edgecolor="#2E6B3E", lw=1.4, bold_first_line=True, fontsize=8.3,
    )
    draw_arrow(ax, 0.210, 0.235, 0.210, 0.185)

    # Right arm connector arrow down and left into Included box
    ax.plot([0.842, 0.842], [0.235, 0.110], color="#333333", lw=1.2, zorder=2)
    draw_arrow(ax, 0.842, 0.110, 0.670, 0.110)

    OUT_FIGS.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT_FIGS / "fig0_prisma_flow.png", dpi=300, bbox_inches="tight")
    fig.savefig(OUT_FIGS / "fig0_prisma_flow.pdf", bbox_inches="tight")
    plt.close(fig)

    return {
        "n_db_total": n_db_total,
        "n_dup": n_dup,
        "n_screened": n_screened,
        "n_ti_exc": n_ti_exc,
        "n_db_assessed": n_db_assessed,
        "n_ft_exc": n_ft_exc,
        "n_db_inc": n_db_inc,
        "n_oth_inc": n_oth_inc,
        "n_total_inc": n_total_inc,
    }


def build_quality_appraisal() -> pd.DataFrame:
    """Build methodological quality & reporting appraisal table from data/audited/."""
    meta = pd.read_csv(AUDITED_DIR / "study_metadata.csv", dtype=str, keep_default_na=False)
    ga = pd.read_csv(AUDITED_DIR / "group_a_factorial.csv", dtype=str, keep_default_na=False)
    gb = pd.read_csv(AUDITED_DIR / "group_b_minimal_pairs.csv", dtype=str, keep_default_na=False)

    # Seed reporting facts verified from audited study_metadata notes & CSVs
    seed_info = {
        "Chang2025": ("Single checkpoint/model (mixed-effects over items)", "Partial"),
        "Howitt2024": ("Single pretrained LSTM + fine-tuned runs (mixed-effects over items)", "Partial"),
        "Lan2024": ("Single checkpoint per architecture (item-level DiD across 6.6k–8.1k tuples)", "Partial"),
        "Cacioli2026": ("Yes (n=5 seeds real/base; n=15 runs / 3 permutations random; ±SD)", "Yes"),
        "Madhyastha2026": ("Yes (averaged over 3 seeds; per-category SD not printed)", "Partial"),
        "Mita2026": ("Yes (3 seeds; per-subtask SD not printed)", "Partial"),
        "Noh2026": ("Single checkpoint per BabyLM submission (paired t-test over 100 pairs)", "Partial"),
        "Padovani2025": ("Yes (averaged over 3 seeds; per-subtask SD not printed)", "Partial"),
        "Thamma2026": ("Yes (10 paired seeds; within-seed bootstrap t-tests)", "Yes"),
        "Yang2026": ("Yes (3 seeds for Transformers/LSTMs with ±SD; single 5-gram/GPT-2)", "Yes"),
    }

    rows = []
    for _, r in meta.sort_values(["synthesis_group", "study_id"]).iterrows():
        sid = r["study_id"]
        is_a = r["synthesis_group"] == "Group A"
        df = ga[ga["study_id"] == sid] if is_a else gb[gb["study_id"] == sid]

        open_code = "Yes" if r["code_data_url"].strip() else "No (Not Listed)"
        has_dev_budget = "Yes" if (df["dev_tier"] != "Superhuman (>1B)").any() else "No"
        has_matched_base = "Yes" if (df["intervention_type"] == "None/Baseline").any() else "Partial"

        if is_a:
            has_exact_num = (
                (df["uge_coef"] != "").any()
                or (df["fge_coef"] != "").any()
                or (df["did_accuracy_pct"] != "").any()
            )
            num_status = "Exact Tables/Labels" if has_exact_num else "Plot-Only (App. B Omitted)"
            sig_status = "Yes" if (df["p_value"] != "NR").any() else "No (Acc. Only)"
            islands_tested = sorted({x for x in df["island_type"] if x != "None (Simple)"})
        else:
            po_count = int((df["plot_only"].str.lower() == "true").sum())
            if po_count == len(df):
                num_status = "Plot-Only"
            elif po_count > 0:
                num_status = f"Exact Tables ({len(df)-po_count}) + Plot-Only ({po_count})"
            else:
                num_status = "Exact Tables/Heatmaps"
            if (df["sig_vs_chance_or_base"].isin(["Yes", "No"])).any():
                sig_status = "Yes"
            elif (df["p_value"] != "NR").any():
                sig_status = "Yes (Control Comparison)"
            else:
                sig_status = "No (Descriptive Only)"
            islands_tested = sorted({x for x in df["island_type"] if x != "None (Simple)"})

        seed_detail, seed_rating = seed_info[sid]
        rows.append(
            {
                "study_id": sid,
                "synthesis_group": r["synthesis_group"],
                "venue_type": r["venue_type"],
                "bounded_dev_budget": has_dev_budget,
                "matched_baseline": has_matched_base,
                "multi_seed_variance": seed_rating,
                "significance_tests": sig_status,
                "numeric_reporting": num_status,
                "open_code_data": open_code,
                "island_coverage": ", ".join(islands_tested) if islands_tested else "None (Wanna Only)",
                "appraisal_notes": seed_detail,
            }
        )

    qdf = pd.DataFrame(rows)
    OUT_TABLES.mkdir(parents=True, exist_ok=True)
    OUT_MS.mkdir(parents=True, exist_ok=True)
    qdf.to_csv(OUT_TABLES / "table_quality_appraisal.csv", index=False)

    # Also write clean Markdown summary table
    headers = [
        "Study", "Group", "Dev. Budget", "Matched Base", "Multi-Seed/SD",
        "Sig. Tests", "Numeric Reporting", "Open Code/Data",
    ]
    md_lines = [
        "# Methodological Quality & Reporting Appraisal (k = 10 Included Studies)",
        "",
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(["---"] * len(headers)) + " |",
    ]
    for _, qr in qdf.iterrows():
        md_lines.append(
            "| "
            + " | ".join(
                [
                    qr["study_id"],
                    qr["synthesis_group"],
                    qr["bounded_dev_budget"],
                    qr["matched_baseline"],
                    qr["multi_seed_variance"],
                    qr["significance_tests"],
                    qr["numeric_reporting"],
                    qr["open_code_data"],
                ]
            )
            + " |"
        )
    md_lines.extend(
        [
            "",
            "*Note.* Appraisal criteria reflect transparent reporting and methodological rigor relevant to developmental Poverty-of-the-Stimulus evaluations (bounded token exposure, matched baseline controls, multi-seed variance reporting, formal inferential tests, exact numeric availability vs. plot-only reporting, and public code/data links).",
        ]
    )
    (OUT_MS / "quality_appraisal.md").write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    return qdf


def main() -> None:
    counts = build_prisma_diagram()
    qdf = build_quality_appraisal()
    print("PRISMA 2020 Flow Diagram & Quality Appraisal complete!")
    print("  Counts:", counts)
    print(f"  Diagram: {OUT_FIGS / 'fig0_prisma_flow.png'} (+ .pdf)")
    print(f"  Quality: {OUT_TABLES / 'table_quality_appraisal.csv'} ({len(qdf)} studies)")


if __name__ == "__main__":
    main()
