"""Quantitative synthesis and publication-ready figures from data/audited/.

Reads strictly from data/audited/ (never modifying data/compiled/) and writes:
  - outputs/tables/*.csv + synthesis_summary.md
  - outputs/figures/*.png (300 DPI) and *.pdf (vector)

Usage:
    python src/analyze.py
"""

from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

ROOT = Path(__file__).resolve().parent.parent
AUDITED_DIR = ROOT / "data" / "audited"
OUT_TABLES = ROOT / "outputs" / "tables"
OUT_FIGS = ROOT / "outputs" / "figures"

TIER_ORDER = [
    "Early Child (<=10M)",
    "Preschool (11-50M)",
    "Adolescent (51-100M)",
    "Superhuman (>1B)",
]
TIER_SHORT = {
    "Early Child (<=10M)": "Early Child\n(≤10M)",
    "Preschool (11-50M)": "Preschool\n(11–50M)",
    "Adolescent (51-100M)": "Adolescent\n(51–100M)",
    "Superhuman (>1B)": "Superhuman\n(>1B)",
}

# Okabe-Ito colorblind-safe palette
C_BLUE = "#0072B2"
C_ORANGE = "#E69F00"
C_VERMILION = "#D55E00"
C_GREEN = "#009E73"
C_SKY = "#56B4E9"
C_PURPLE = "#CC79A7"
C_GRAY = "#7F7F7F"
C_DARK = "#2B2B2B"

plt.rcParams.update(
    {
        "font.family": "sans-serif",
        "font.sans-serif": ["DejaVu Sans", "Helvetica", "Arial"],
        "font.size": 10,
        "axes.titlesize": 11.5,
        "axes.titleweight": "bold",
        "axes.labelsize": 10,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.alpha": 0.25,
        "grid.linestyle": "--",
        "legend.frameon": False,
        "figure.dpi": 150,
    }
)


def save_fig(fig: plt.Figure, stem: str) -> None:
    OUT_FIGS.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT_FIGS / f"{stem}.png", dpi=300, bbox_inches="tight")
    fig.savefig(OUT_FIGS / f"{stem}.pdf", bbox_inches="tight")
    plt.close(fig)


def load_audited() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    meta = pd.read_csv(AUDITED_DIR / "study_metadata.csv", dtype=str, keep_default_na=False)
    ga = pd.read_csv(AUDITED_DIR / "group_a_factorial.csv", dtype=str, keep_default_na=False)
    gb = pd.read_csv(AUDITED_DIR / "group_b_minimal_pairs.csv", dtype=str, keep_default_na=False)

    # Strip whitespace cleanly on string columns
    for df in (meta, ga, gb):
        for col in df.columns:
            df[col] = df[col].astype(str).str.strip()

    for col in ("token_budget_M", "uge_coef", "fge_coef", "interaction_score", "did_accuracy_pct"):
        ga[col] = pd.to_numeric(ga[col], errors="coerce")
    for col in ("token_budget_M", "score_value", "delta_vs_baseline_pp"):
        gb[col] = pd.to_numeric(gb[col], errors="coerce")

    gb["plot_only_bool"] = gb["plot_only"].astype(str).str.lower() == "true"
    return meta, ga, gb


def broad_phenomenon_b(row: pd.Series) -> str:
    cf = row["construction_family"]
    if cf.startswith("Wanna-Contraction"):
        return "Wanna-Contraction"
    if cf == "Island (Aggregate)" or row["island_type"] != "None (Simple)":
        return "Island Constraints"
    return "Simple Filler-Gap"


def build_table_1_overview(meta: pd.DataFrame, ga: pd.DataFrame, gb: pd.DataFrame) -> pd.DataFrame:
    counts_a = ga.groupby("study_id").size().to_dict()
    counts_b = gb.groupby("study_id").size().to_dict()
    rows = []
    for _, r in meta.iterrows():
        sid = r["study_id"]
        n_obs = counts_a.get(sid, 0) + counts_b.get(sid, 0)
        rows.append(
            {
                "study_id": sid,
                "synthesis_group": r["synthesis_group"],
                "venue_type": r["venue_type"],
                "pos_stance": r["pos_stance"],
                "n_observations": n_obs,
                "primary_models": r["primary_models"],
                "training_corpora": r["training_corpora"],
            }
        )
    df = pd.DataFrame(rows).sort_values(["synthesis_group", "study_id"]).reset_index(drop=True)
    df.to_csv(OUT_TABLES / "table_1_study_overview.csv", index=False)
    return df


def build_table_2_group_a(ga: pd.DataFrame) -> pd.DataFrame:
    """FGE vs UGE bijectivity asymmetry and island suppression by dev_tier & region."""
    sub = ga[ga["study_id"].isin(["Chang2025", "Howitt2024"])].copy()
    sub["region_group"] = np.where(sub["surprisal_region"] == "Global Clausal", "Global", "Local")

    rows = []
    for tier in TIER_ORDER:
        tdf = sub[sub["dev_tier"] == tier]
        if tdf.empty:
            continue
        for reg in ("All", "Local", "Global"):
            rdf = tdf if reg == "All" else tdf[tdf["region_group"] == reg]
            if rdf.empty:
                continue
            fge_eval = rdf[rdf["fge_pass"].isin(["Yes", "No"])]
            uge_eval = rdf[rdf["uge_pass"].isin(["Yes", "No"])]
            bij_eval = rdf[rdf["bijectivity_pass"].isin(["Yes", "Partial", "No"])]
            isl_eval = rdf[rdf["island_suppression"].isin(["Full (Zero CI)", "Partial Reduction", "Failed"])]
            rows.append(
                {
                    "dev_tier": tier,
                    "region": reg,
                    "n_rows": len(rdf),
                    "fge_pass_n": int((fge_eval["fge_pass"] == "Yes").sum()),
                    "fge_eval_n": len(fge_eval),
                    "fge_pass_pct": round(100.0 * (fge_eval["fge_pass"] == "Yes").mean(), 1) if len(fge_eval) else np.nan,
                    "uge_pass_n": int((uge_eval["uge_pass"] == "Yes").sum()),
                    "uge_eval_n": len(uge_eval),
                    "uge_pass_pct": round(100.0 * (uge_eval["uge_pass"] == "Yes").mean(), 1) if len(uge_eval) else np.nan,
                    "bijectivity_full_n": int((bij_eval["bijectivity_pass"] == "Yes").sum()),
                    "bijectivity_eval_n": len(bij_eval),
                    "bijectivity_full_pct": round(100.0 * (bij_eval["bijectivity_pass"] == "Yes").mean(), 1) if len(bij_eval) else np.nan,
                    "island_eval_n": len(isl_eval),
                    "island_full_n": int((isl_eval["island_suppression"] == "Full (Zero CI)").sum()),
                    "island_partial_n": int((isl_eval["island_suppression"] == "Partial Reduction").sum()),
                    "island_failed_n": int((isl_eval["island_suppression"] == "Failed").sum()),
                }
            )
    df = pd.DataFrame(rows)
    df.to_csv(OUT_TABLES / "table_2_group_a_bijectivity_islands.csv", index=False)
    return df


def build_table_3_lan(ga: pd.DataFrame) -> pd.DataFrame:
    lan = ga[ga["study_id"] == "Lan2024"][
        [
            "obs_id",
            "model_name",
            "architecture",
            "training_corpus",
            "token_budget_M",
            "dev_tier",
            "intervention_type",
            "construction_family",
            "island_type",
            "did_accuracy_pct",
        ]
    ].sort_values(["construction_family", "intervention_type", "token_budget_M", "model_name"])
    lan.to_csv(OUT_TABLES / "table_3_group_a_lan_scaling.csv", index=False)
    return lan


def build_table_4_group_b_scaling(gb: pd.DataFrame) -> pd.DataFrame:
    """Group B accuracy metrics by dev_tier x phenomenon (excluding Yang2026 subtypes to prevent double-counting)."""
    gb = gb.copy()
    gb["phenomenon"] = gb.apply(broad_phenomenon_b, axis=1)

    # Accuracy rows only (exclude Noh2026 t-stats, plot_only, and null scores like Mita Dutch deltas)
    acc = gb[
        (gb["metric_type"].isin(["Whole-Sentence PPL Acc", "Log-Prob Acc"]))
        & (~gb["plot_only_bool"])
        & (gb["score_value"].notna())
    ].copy()

    # For cross-study aggregate stats, drop Yang2026 fine-grained island subtypes so each Yang model x corpus x scale contributes 1 Island row
    is_yang_subtype = (
        (acc["study_id"] == "Yang2026")
        & (acc["phenomenon"] == "Island Constraints")
        & (acc["island_type"] != "Island (Aggregate)")
    )
    acc_dedup = acc[~is_yang_subtype].copy()

    rows = []
    for tier in TIER_ORDER:
        for phen in ("Simple Filler-Gap", "Island Constraints", "Wanna-Contraction"):
            sub = acc_dedup[(acc_dedup["dev_tier"] == tier) & (acc_dedup["phenomenon"] == phen)]
            if sub.empty:
                continue
            tested = sub[sub["sig_vs_chance_or_base"].isin(["Yes", "No"])]
            sig_above = tested[(tested["sig_vs_chance_or_base"] == "Yes") & (tested["score_value"] > 50.0)]
            sig_below = tested[(tested["sig_vs_chance_or_base"] == "Yes") & (tested["score_value"] < 50.0)]
            rows.append(
                {
                    "dev_tier": tier,
                    "phenomenon": phen,
                    "n_obs": len(sub),
                    "n_studies": sub["study_id"].nunique(),
                    "studies": ", ".join(sorted(sub["study_id"].unique())),
                    "mean_acc": round(sub["score_value"].mean(), 2),
                    "sd_acc": round(sub["score_value"].std(ddof=1), 2) if len(sub) > 1 else np.nan,
                    "median_acc": round(sub["score_value"].median(), 2),
                    "min_acc": round(sub["score_value"].min(), 2),
                    "max_acc": round(sub["score_value"].max(), 2),
                    "n_sig_tested": len(tested),
                    "n_sig_above_50": len(sig_above),
                    "n_sig_below_50": len(sig_below),
                }
            )
    df = pd.DataFrame(rows)
    df.to_csv(OUT_TABLES / "table_4_group_b_dev_scaling.csv", index=False)
    return df


def build_table_5_objective_split(gb: pd.DataFrame) -> pd.DataFrame:
    """MLM vs CLM vs Hybrid breakdown in Noh2026 (t-stat significance) and Padovani2025 (Zorro accuracy)."""
    rows = []
    noh = gb[gb["study_id"] == "Noh2026"].copy()
    noh["track"] = np.where(
        noh["dev_tier"] == "Superhuman (>1B)",
        "Pretrained Baseline (>1B)",
        np.where(noh["token_budget_M"] == 100.0, "BabyLM Strict (100M)", "BabyLM Strict-Small (10M)"),
    )
    noh["freq"] = np.where(noh["construction_family"].str.contains("High-Freq"), "High-Freq", "Low-Freq")

    for (track, obj, freq), g in noh.groupby(["track", "objective", "freq"]):
        n_sig = int((g["sig_vs_chance_or_base"] == "Yes").sum())
        rows.append(
            {
                "study_id": "Noh2026",
                "subset": f"{track} | {freq}",
                "objective": obj,
                "metric": "Sig. Wanna t-stat (%)",
                "n_obs": len(g),
                "n_sig_or_above": n_sig,
                "rate_or_mean": round(100.0 * n_sig / len(g), 1),
            }
        )

    pad = gb[gb["study_id"] == "Padovani2025"].copy()
    pad["phenomenon"] = pad.apply(broad_phenomenon_b, axis=1)
    for (corpus, obj, phen), g in pad.groupby(["training_corpus", "objective", "phenomenon"]):
        rows.append(
            {
                "study_id": "Padovani2025",
                "subset": f"{corpus} | {phen}",
                "objective": obj,
                "metric": "Mean Zorro Acc (%)",
                "n_obs": len(g),
                "n_sig_or_above": np.nan,
                "rate_or_mean": round(g["score_value"].mean(), 2),
            }
        )

    df = pd.DataFrame(rows)
    df.to_csv(OUT_TABLES / "table_5_group_b_objective_split.csv", index=False)
    return df


def compute_matched_group_b_deltas(gb: pd.DataFrame) -> pd.DataFrame:
    """Compute baseline-matched deltas (intervention - matched baseline) across Group B studies."""
    gb = gb.copy()
    gb["phenomenon"] = gb.apply(broad_phenomenon_b, axis=1)
    records = []

    # 1. Cacioli2026: compare each intervention against Baseline 100% (Cacioli2026_001 FG=79.2, Cacioli2026_010 Island=74.0)
    cac = gb[gb["study_id"] == "Cacioli2026"]
    cac_base = cac[cac["intervention_type"] == "None/Baseline"].set_index("phenomenon")["score_value"].to_dict()
    for _, r in cac[cac["intervention_type"] != "None/Baseline"].iterrows():
        base_val = cac_base.get(r["phenomenon"])
        delta = r["delta_vs_baseline_pp"] if pd.notna(r["delta_vs_baseline_pp"]) else (r["score_value"] - base_val)
        records.append(
            {
                "study_id": "Cacioli2026",
                "obs_id": r["obs_id"],
                "intervention_type": r["intervention_type"],
                "phenomenon": r["phenomenon"],
                "dev_tier": r["dev_tier"],
                "delta_pp": round(float(delta), 2),
                "delta_source": "Author-reported" if pd.notna(r["delta_vs_baseline_pp"]) else "Derived vs. Baseline",
            }
        )

    # 2. Madhyastha2026: compare each WM Attention row vs matched scale Baseline (10M or 100M)
    mad = gb[gb["study_id"] == "Madhyastha2026"]
    mad_base = (
        mad[mad["intervention_type"] == "None/Baseline"]
        .set_index(["token_budget_M", "phenomenon"])["score_value"]
        .to_dict()
    )
    for _, r in mad[mad["intervention_type"] != "None/Baseline"].iterrows():
        base_val = mad_base[(r["token_budget_M"], r["phenomenon"])]
        records.append(
            {
                "study_id": "Madhyastha2026",
                "obs_id": r["obs_id"],
                "intervention_type": r["intervention_type"],
                "phenomenon": r["phenomenon"],
                "dev_tier": r["dev_tier"],
                "delta_pp": round(float(r["score_value"] - base_val), 2),
                "delta_source": "Derived vs. Matched Baseline",
            }
        )

    # 3. Mita2026: author-reported delta_vs_baseline_pp directly (English & Dutch)
    mita = gb[(gb["study_id"] == "Mita2026") & (gb["intervention_type"] != "None/Baseline")]
    for _, r in mita.iterrows():
        if pd.notna(r["delta_vs_baseline_pp"]):
            records.append(
                {
                    "study_id": "Mita2026",
                    "obs_id": r["obs_id"],
                    "intervention_type": r["intervention_type"],
                    "phenomenon": r["phenomenon"],
                    "dev_tier": r["dev_tier"],
                    "delta_pp": round(float(r["delta_vs_baseline_pp"]), 2),
                    "delta_source": "Author-reported",
                }
            )

    # 4. Yang2026 Corpus Filtering: BABY_filtered vs matched BABY+ (same architecture, scale, construction, island_type)
    yang = gb[(gb["study_id"] == "Yang2026") & (gb["score_value"].notna())]
    # Use aggregate Island + Wanna (exclude fine-grained island subtypes so no double counting)
    yang_agg = yang[
        (yang["phenomenon"] == "Wanna-Contraction")
        | ((yang["phenomenon"] == "Island Constraints") & (yang["island_type"] == "Island (Aggregate)"))
    ]
    yang_base = (
        yang_agg[yang_agg["training_corpus"] == "BABY+"]
        .set_index(["architecture", "token_budget_M", "phenomenon"])["score_value"]
        .to_dict()
    )
    for _, r in yang_agg[yang_agg["training_corpus"] == "BABY_filtered"].iterrows():
        key = (r["architecture"], r["token_budget_M"], r["phenomenon"])
        if key in yang_base:
            records.append(
                {
                    "study_id": "Yang2026",
                    "obs_id": r["obs_id"],
                    "intervention_type": "Corpus Filtering",
                    "phenomenon": r["phenomenon"],
                    "dev_tier": r["dev_tier"],
                    "delta_pp": round(float(r["score_value"] - yang_base[key]), 2),
                    "delta_source": "Derived (BABY_filtered vs. BABY+)",
                }
            )

    return pd.DataFrame(records)


def build_table_6_interventions(ga: pd.DataFrame, gb: pd.DataFrame, deltas_b: pd.DataFrame) -> pd.DataFrame:
    rows = []
    # Group A interventions
    for itype, g in ga[ga["intervention_type"] != "None/Baseline"].groupby("intervention_type"):
        studies = ", ".join(sorted(g["study_id"].unique()))
        isl = g[g["island_suppression"].isin(["Full (Zero CI)", "Partial Reduction", "Failed"])]
        isl_summary = (
            f"Full={int((isl['island_suppression']=='Full (Zero CI)').sum())}, "
            f"Partial={int((isl['island_suppression']=='Partial Reduction').sum())}, "
            f"Failed={int((isl['island_suppression']=='Failed').sum())}"
            if len(isl)
            else "N/A"
        )
        rows.append(
            {
                "synthesis_group": "Group A",
                "intervention_type": itype,
                "studies": studies,
                "n_rows": len(g),
                "phenomenon": "All Group A",
                "mean_delta_pp": np.nan,
                "min_delta_pp": np.nan,
                "max_delta_pp": np.nan,
                "qualitative_or_island_summary": isl_summary,
            }
        )

    # Group B numeric deltas
    for (itype, phen), g in deltas_b.groupby(["intervention_type", "phenomenon"]):
        rows.append(
            {
                "synthesis_group": "Group B",
                "intervention_type": itype,
                "studies": ", ".join(sorted(g["study_id"].unique())),
                "n_rows": len(g),
                "phenomenon": phen,
                "mean_delta_pp": round(g["delta_pp"].mean(), 2),
                "min_delta_pp": round(g["delta_pp"].min(), 2),
                "max_delta_pp": round(g["delta_pp"].max(), 2),
                "qualitative_or_island_summary": f"Median {g['delta_pp'].median():+.2f} pp (n={len(g)})",
            }
        )

    # Group B plot-only interventions (Thamma Fleeting Memory, Yang Exp. 3 TPT / Dyck+WM)
    gb_po = gb[(gb["plot_only_bool"]) & (gb["intervention_type"] != "None/Baseline")].copy()
    gb_po["phenomenon"] = gb_po.apply(broad_phenomenon_b, axis=1)
    for (itype, phen), g in gb_po.groupby(["intervention_type", "phenomenon"]):
        if itype in ("Corpus Filtering", "Dyck Pre-Pretraining", "WM Attention") and set(g["study_id"]) == {"Yang2026"}:
            # Also add plot-only note row for Yang Exp 3
            pass
        sig_n = int((g["sig_vs_chance_or_base"] == "Yes").sum())
        rows.append(
            {
                "synthesis_group": "Group B (Plot-Only)",
                "intervention_type": itype,
                "studies": ", ".join(sorted(g["study_id"].unique())),
                "n_rows": len(g),
                "phenomenon": phen,
                "mean_delta_pp": np.nan,
                "min_delta_pp": np.nan,
                "max_delta_pp": np.nan,
                "qualitative_or_island_summary": f"Plot-only ({sig_n}/{len(g)} marked sig. > baseline)",
            }
        )

    df = pd.DataFrame(rows)
    df.to_csv(OUT_TABLES / "table_6_intervention_synthesis.csv", index=False)
    return df


# --- FIGURES ---

def make_fig1_group_a(t2: pd.DataFrame) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.6), constrained_layout=True)

    # Panel A: FGE vs UGE vs Full Bijectivity pass rates by DevTier (All regions)
    all_t = t2[t2["region"] == "All"].set_index("dev_tier")
    tiers = [t for t in TIER_ORDER if t in all_t.index]
    x = np.arange(len(tiers))
    w = 0.25

    fge_vals = [all_t.loc[t, "fge_pass_pct"] for t in tiers]
    uge_vals = [all_t.loc[t, "uge_pass_pct"] for t in tiers]
    bij_vals = [all_t.loc[t, "bijectivity_full_pct"] for t in tiers]

    b1 = ax1.bar(x - w, fge_vals, w, label="FGE [-gap] Pass", color=C_BLUE)
    b2 = ax1.bar(x, uge_vals, w, label="UGE [+gap] Pass", color=C_ORANGE)
    b3 = ax1.bar(x + w, bij_vals, w, label="Full Bijectivity", color=C_GREEN)

    for bars in (b1, b2, b3):
        for bar in bars:
            h = bar.get_height()
            ax1.text(bar.get_x() + bar.get_width() / 2, h + 1.8, f"{h:.0f}%", ha="center", va="bottom", fontsize=8.5)

    ax1.set_xticks(x)
    ax1.set_xticklabels([TIER_SHORT[t] for t in tiers])
    ax1.set_ylim(0, 108)
    ax1.set_ylabel("Pass Rate (% of Evaluated Conditions)")
    ax1.set_title("A. FGE vs. UGE Bijectivity Asymmetry\n(Chang2025 & Howitt2024)")
    ax1.legend(loc="upper left", fontsize=9)

    # Panel B: Stacked bar of Island Suppression outcomes by DevTier
    full_n = np.array([all_t.loc[t, "island_full_n"] for t in tiers])
    part_n = np.array([all_t.loc[t, "island_partial_n"] for t in tiers])
    fail_n = np.array([all_t.loc[t, "island_failed_n"] for t in tiers])
    tot_n = full_n + part_n + fail_n

    full_p = 100.0 * full_n / tot_n
    part_p = 100.0 * part_n / tot_n
    fail_p = 100.0 * fail_n / tot_n

    ax2.bar(x, full_p, 0.52, label="Full (Zero CI)", color=C_GREEN)
    ax2.bar(x, part_p, 0.52, bottom=full_p, label="Partial Reduction", color=C_ORANGE)
    ax2.bar(x, fail_p, 0.52, bottom=full_p + part_p, label="Failed", color=C_VERMILION)

    for i in range(len(tiers)):
        ax2.text(x[i], 102, f"n={tot_n[i]}", ha="center", va="bottom", fontsize=8.5, color=C_DARK)
        if full_n[i] > 0:
            ax2.text(
                x[i],
                max(full_p[i] / 2, 2.2),
                f"{full_n[i]}",
                ha="center",
                va="center",
                color="white",
                fontweight="bold",
                fontsize=8.5,
            )
        if part_p[i] >= 8:
            ax2.text(x[i], full_p[i] + part_p[i] / 2, f"{part_n[i]}", ha="center", va="center", color="white", fontweight="bold", fontsize=9)
        if fail_p[i] >= 8:
            ax2.text(x[i], full_p[i] + part_p[i] + fail_p[i] / 2, f"{fail_n[i]}", ha="center", va="center", color="white", fontweight="bold", fontsize=9)

    ax2.set_xticks(x)
    ax2.set_xticklabels([TIER_SHORT[t] for t in tiers])
    ax2.set_ylim(0, 122)
    ax2.set_ylabel("Share of Island Evaluations (%)")
    ax2.set_title("B. Island Suppression Outcomes\n(Only 3/47 Achieve Full Zero-CI Suppression)")
    ax2.legend(loc="upper center", ncol=3, fontsize=8.2, columnspacing=1.0, handletextpad=0.4)

    save_fig(fig, "fig1_group_a_asymmetry_and_islands")


def make_fig2_lan2024(lan: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(8.2, 4.8), constrained_layout=True)

    base = lan[lan["intervention_type"] == "None/Baseline"]
    aug = lan[lan["intervention_type"] == "Data Augmentation"]

    styles = {
        "Parasitic Gap": {"color": C_BLUE, "marker": "o", "label": "Parasitic Gap (Subject Island)"},
        "ATB": {"color": C_VERMILION, "marker": "s", "label": "ATB Movement (Coordinate Structure)"},
    }

    for cf, st in styles.items():
        sub = base[base["construction_family"] == cf].sort_values("token_budget_M")
        # Plot LSTM vs Transformer/GPT points and connect mean per scale
        ax.scatter(
            sub["token_budget_M"],
            sub["did_accuracy_pct"],
            color=st["color"],
            marker=st["marker"],
            s=65,
            zorder=4,
            label=st["label"],
        )
        # Connect Transformer/GPT scaling trajectory (excluding LSTMs for line)
        tr = sub[sub["architecture"] != "LSTM"].sort_values("token_budget_M")
        ax.plot(tr["token_budget_M"], tr["did_accuracy_pct"], color=st["color"], lw=1.8, alpha=0.8, zorder=3)

        # Annotate selected model points cleanly
        for _, r in sub.iterrows():
            m = r["model_name"]
            dx, dy, ha = 0, 5, "center"
            if m == "CHILDES LSTM" and cf == "Parasitic Gap":
                dy = 7
            elif m == "CHILDES Transformer" and cf == "Parasitic Gap":
                dx, dy, ha = 8, 2, "left"
            elif m == "CHILDES LSTM" and cf == "ATB":
                dy = -13
            elif m == "Wikipedia LSTM" and cf == "Parasitic Gap":
                dx, dy, ha = -8, 2, "right"
            elif m == "Wikipedia Transformer" and cf == "Parasitic Gap":
                dy = -13
            elif m == "Wikipedia Transformer" and cf == "ATB":
                dx, dy, ha = -10, 4, "right"
            elif m == "Wikipedia LSTM" and cf == "ATB":
                dx, dy, ha = -8, -4, "right"
            elif m == "GPT-2" and cf == "Parasitic Gap":
                dy = -13
            elif m == "GPT-3" and cf == "Parasitic Gap":
                dy = -13
            elif m == "GPT-j" and cf == "ATB":
                dy = -13
            ax.annotate(
                m.replace("Wikipedia ", "Wiki ").replace("CHILDES ", "CH "),
                (r["token_budget_M"], r["did_accuracy_pct"]),
                xytext=(dx, dy),
                textcoords="offset points",
                fontsize=7.5,
                ha=ha,
                color=C_DARK,
            )

    # Plot Data Augmentation jumps at 90M
    for _, r in aug.iterrows():
        cf = r["construction_family"]
        st = styles[cf]
        b_val = base[(base["construction_family"] == cf) & (base["model_name"] == "Wikipedia Transformer")]["did_accuracy_pct"].iloc[0]
        a_val = r["did_accuracy_pct"]
        x_aug = 125.0 if cf == "Parasitic Gap" else 175.0
        ax.scatter([x_aug], [a_val], color=st["color"], marker="*", s=180, edgecolor=C_DARK, lw=0.7, zorder=6)
        ax.annotate(
            "",
            xy=(x_aug, a_val - 1.5),
            xytext=(90.0, b_val + 1.5),
            arrowprops=dict(arrowstyle="->", color=st["color"], lw=1.6, ls="--"),
            zorder=5,
        )
        delta = a_val - b_val
        lbl = f"+200 {'PG' if cf == 'Parasitic Gap' else 'ATB'}\n(+{delta:.1f} pp)"
        ax.annotate(
            lbl,
            (x_aug, a_val),
            xytext=(8, -4 if cf == "Parasitic Gap" else -8),
            textcoords="offset points",
            fontsize=8.2,
            fontweight="bold",
            color=st["color"],
        )

    ax.axhline(50.0, color=C_GRAY, ls=":", lw=1.1, label="50% Chance")
    ax.set_xscale("log")
    ax.set_xlim(5, 800000)
    ax.set_ylim(0, 108)
    ax.set_xlabel("Training Token Budget (Millions, log scale)")
    ax.set_ylabel("2×2 Difference-in-Differences Accuracy (%)")
    ax.set_title("Lan et al. (2024/2026): Scaling vs. Targeted Data Augmentation (+200 Sentences)")
    star_handle = plt.Line2D([], [], color=C_DARK, marker="*", linestyle="None", markersize=10, label="Wiki Transformer + 200 Target Sentences")
    handles, labels = ax.get_legend_handles_labels()
    handles.append(star_handle)
    labels.append("Wiki Transformer + 200 Target Sentences")
    ax.legend(handles=handles, labels=labels, loc="lower right", fontsize=8.5)

    save_fig(fig, "fig2_lan2024_scaling_and_augmentation")


def make_fig3_group_b_scaling(gb: pd.DataFrame) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.8), constrained_layout=True)

    gb = gb.copy()
    gb["phenomenon"] = gb.apply(broad_phenomenon_b, axis=1)
    acc = gb[
        (gb["metric_type"].isin(["Whole-Sentence PPL Acc", "Log-Prob Acc"]))
        & (~gb["plot_only_bool"])
        & (gb["score_value"].notna())
    ].copy()
    is_yang_subtype = (
        (acc["study_id"] == "Yang2026")
        & (acc["phenomenon"] == "Island Constraints")
        & (acc["island_type"] != "Island (Aggregate)")
    )
    acc_dedup = acc[~is_yang_subtype].copy()

    # Panel A: Grouped mean ± SD + jittered observations by DevTier x Phenomenon
    phen_styles = [
        ("Simple Filler-Gap", C_BLUE, -0.22),
        ("Island Constraints", C_VERMILION, 0.0),
        ("Wanna-Contraction", C_GREEN, 0.22),
    ]
    rng = np.random.default_rng(42)
    x_pos = np.arange(len(TIER_ORDER))

    for phen, color, offset in phen_styles:
        means, sds, xs = [], [], []
        for idx, tier in enumerate(TIER_ORDER):
            vals = acc_dedup[(acc_dedup["dev_tier"] == tier) & (acc_dedup["phenomenon"] == phen)]["score_value"]
            if len(vals) == 0:
                continue
            jitter = rng.uniform(-0.06, 0.06, size=len(vals))
            ax1.scatter(np.full(len(vals), idx + offset) + jitter, vals, color=color, alpha=0.35, s=22, zorder=2)
            means.append(vals.mean())
            sds.append(vals.std(ddof=1) if len(vals) > 1 else 0.0)
            xs.append(idx + offset)
        ax1.errorbar(
            xs,
            means,
            yerr=sds,
            fmt="o-",
            color=color,
            ecolor=color,
            elinewidth=1.4,
            capsize=3.5,
            markersize=6.5,
            lw=1.8,
            label=phen,
            zorder=4,
        )

    ax1.axhline(50.0, color=C_GRAY, ls=":", lw=1.2, label="50% Chance")
    ax1.set_xticks(x_pos)
    ax1.set_xticklabels([TIER_SHORT[t] for t in TIER_ORDER])
    ax1.set_ylim(0, 105)
    ax1.set_ylabel("Minimal-Pair Accuracy (%)")
    ax1.set_title("A. Group B Accuracy Across Developmental Tiers\n(Mean ± SD & Individual Observations; Excl. Plot-Only/t-stats)")
    ax1.legend(loc="lower right", fontsize=8.5)

    # Panel B: Yang2026 POSH-Bench controlled scaling (10M -> 100M) by Architecture on BABY+ vs BABY_filtered
    yang = acc_dedup[(acc_dedup["study_id"] == "Yang2026") & (acc_dedup["token_budget_M"].isin([10.0, 30.0, 50.0, 100.0]))]
    arch_colors = {"GPT-2": C_BLUE, "LSTM": C_ORANGE, "N-gram": C_GRAY}
    phen_ls = {"Island Constraints": "-", "Wanna-Contraction": "--"}
    phen_mk = {"Island Constraints": "o", "Wanna-Contraction": "^"}

    for arch in ("GPT-2", "LSTM", "N-gram"):
        for phen in ("Island Constraints", "Wanna-Contraction"):
            sub = (
                yang[(yang["architecture"] == arch) & (yang["phenomenon"] == phen) & (yang["training_corpus"] == "BABY+")]
                .sort_values("token_budget_M")
            )
            if sub.empty:
                continue
            lbl = f"{arch} ({'Islands' if phen == 'Island Constraints' else 'Wanna'})"
            ax2.plot(
                sub["token_budget_M"],
                sub["score_value"],
                color=arch_colors[arch],
                linestyle=phen_ls[phen],
                marker=phen_mk[phen],
                markersize=6,
                lw=1.8,
                label=lbl,
            )

    ax2.axhline(50.0, color=C_GRAY, ls=":", lw=1.1)
    ax2.set_xticks([10, 30, 50, 100])
    ax2.set_xticklabels(["10M", "30M", "50M", "100M"])
    ax2.set_ylim(0, 105)
    ax2.set_xlabel("Training Corpus Size (BABY+ Words)")
    ax2.set_ylabel("POSH-Bench PPL Accuracy (%)")
    ax2.set_title("B. Yang2026 Controlled Scaling (BABY+)\n(Solid = Island Constraints; Dashed = Wanna-Contraction)")
    ax2.legend(loc="lower right", fontsize=8, ncol=2)

    save_fig(fig, "fig3_group_b_scaling_by_phenomenon")


def make_fig4_objective_and_interventions(gb: pd.DataFrame, deltas_b: pd.DataFrame) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.8), constrained_layout=True)

    # Panel A: Noh2026 BabyLM (10M + 100M) Wanna significance by Objective x Frequency
    noh = gb[(gb["study_id"] == "Noh2026") & (gb["dev_tier"] != "Superhuman (>1B)")].copy()
    noh["freq"] = np.where(noh["construction_family"].str.contains("High-Freq"), "High-Freq", "Low-Freq")
    objs = ["MLM (Masked)", "CLM (Autoregressive)", "Hybrid"]
    obj_labels = ["Encoder\n(MLM)", "Decoder\n(CLM)", "Hybrid\n(NTP+MLM)"]
    x = np.arange(len(objs))
    w = 0.34

    hi_rates, lo_rates, hi_lbls, lo_lbls = [], [], [], []
    for obj in objs:
        g_hi = noh[(noh["objective"] == obj) & (noh["freq"] == "High-Freq")]
        g_lo = noh[(noh["objective"] == obj) & (noh["freq"] == "Low-Freq")]
        hi_sig = int((g_hi["sig_vs_chance_or_base"] == "Yes").sum())
        lo_sig = int((g_lo["sig_vs_chance_or_base"] == "Yes").sum())
        hi_rates.append(100.0 * hi_sig / len(g_hi) if len(g_hi) else 0.0)
        lo_rates.append(100.0 * lo_sig / len(g_lo) if len(g_lo) else 0.0)
        hi_lbls.append(f"{hi_sig}/{len(g_hi)}")
        lo_lbls.append(f"{lo_sig}/{len(g_lo)}")

    b1 = ax1.bar(x - w / 2, hi_rates, w, label="High-Freq Verbs", color=C_BLUE)
    b2 = ax1.bar(x + w / 2, lo_rates, w, label="Low-Freq Verbs", color=C_SKY)
    for bars, lbls in ((b1, hi_lbls), (b2, lo_lbls)):
        for bar, lbl in zip(bars, lbls):
            h = bar.get_height()
            ax1.text(bar.get_x() + bar.get_width() / 2, h + 2.0, lbl, ha="center", va="bottom", fontsize=8.5, fontweight="bold")

    n_dec_models = len(noh[(noh["objective"] == "CLM (Autoregressive)") & (noh["freq"] == "High-Freq")])
    n_dec_sig = int((noh[noh["objective"] == "CLM (Autoregressive)"]["sig_vs_chance_or_base"] == "Yes").sum())
    ax1.set_xticks(x)
    ax1.set_xticklabels(obj_labels)
    ax1.set_ylim(0, 72)
    ax1.set_ylabel("BabyLMs Reaching Significance (%)")
    ax1.set_title(f"A. Noh2026 Objective Split (10M + 100M BabyLMs)\n({n_dec_sig}/{n_dec_models * 2} Decoder Runs Reach Significance on Wanna)")
    ax1.legend(loc="upper right", fontsize=9)

    # Panel B: Intervention deltas (pp vs matched baseline) for Simple Filler-Gap vs Island Constraints
    order = [
        "PCFG Prior",
        "Dyck Pre-Pretraining",
        "UG Pre-Pretraining",
        "WM Attention",
        "Corpus Filtering",
        "Random Grammar Control",
    ]
    sub_d = deltas_b[deltas_b["phenomenon"].isin(["Simple Filler-Gap", "Island Constraints"])]
    y = np.arange(len(order))
    h = 0.35

    fg_means = [sub_d[(sub_d["intervention_type"] == it) & (sub_d["phenomenon"] == "Simple Filler-Gap")]["delta_pp"].mean() for it in order]
    is_means = [sub_d[(sub_d["intervention_type"] == it) & (sub_d["phenomenon"] == "Island Constraints")]["delta_pp"].mean() for it in order]

    for i, it in enumerate(order):
        if pd.notna(fg_means[i]):
            ax2.barh(y[i] - h / 2, fg_means[i], h, color=C_BLUE, label="Simple Filler-Gap" if i == 0 else "")
            ax2.text(
                fg_means[i] + (0.35 if fg_means[i] >= 0 else -0.35),
                y[i] - h / 2,
                f"{fg_means[i]:+.1f}",
                va="center",
                ha="left" if fg_means[i] >= 0 else "right",
                fontsize=8,
            )
        if pd.notna(is_means[i]):
            ax2.barh(y[i] + h / 2, is_means[i], h, color=C_VERMILION, label="Island Constraints" if i == 0 else "")
            ax2.text(
                is_means[i] + (0.35 if is_means[i] >= 0 else -0.35),
                y[i] + h / 2,
                f"{is_means[i]:+.1f}",
                va="center",
                ha="left" if is_means[i] >= 0 else "right",
                fontsize=8,
            )

    ax2.axvline(0.0, color=C_DARK, lw=1.0)
    ax2.set_yticks(y)
    ax2.set_yticklabels(order)
    ax2.invert_yaxis()
    ax2.set_xlim(-13.5, 11.5)
    ax2.set_xlabel("Mean Accuracy Change vs. Matched Baseline (pp)")
    ax2.set_title("B. Group B Intervention Effects: Simple FG vs. Islands\n(Inductive Biases Boost Simple FG More Than Islands)")
    ax2.legend(loc="lower right", fontsize=8.5)

    save_fig(fig, "fig4_objective_and_interventions")


def write_markdown_summary(
    meta: pd.DataFrame,
    t1: pd.DataFrame,
    t2: pd.DataFrame,
    t3: pd.DataFrame,
    t4: pd.DataFrame,
    t5: pd.DataFrame,
    t6: pd.DataFrame,
    ga: pd.DataFrame,
    gb: pd.DataFrame,
) -> None:
    ga_stance = meta[meta["synthesis_group"] == "Group A"]["pos_stance"].value_counts().to_dict()
    gb_stance = meta[meta["synthesis_group"] != "Group A"]["pos_stance"].value_counts().to_dict()

    # Exact Group A island suppression counts
    isl = ga[ga["island_suppression"].isin(["Full (Zero CI)", "Partial Reduction", "Failed"])]
    full_rows = isl[isl["island_suppression"] == "Full (Zero CI)"]

    # Exact Lan2024 augmentation deltas
    pg_base = t3[(t3["model_name"] == "Wikipedia Transformer") & (t3["construction_family"] == "Parasitic Gap")]["did_accuracy_pct"].iloc[0]
    pg_aug = t3[(t3["model_name"] == "Wikipedia Transformer + PG")]["did_accuracy_pct"].iloc[0]
    atb_base = t3[(t3["model_name"] == "Wikipedia Transformer") & (t3["construction_family"] == "ATB")]["did_accuracy_pct"].iloc[0]
    atb_aug = t3[(t3["model_name"] == "Wikipedia Transformer + ATB")]["did_accuracy_pct"].iloc[0]

    # Below-chance significant rows in Group B (accuracy metrics only, excluding Noh2026 negative t-stats)
    below_50 = gb[
        (gb["metric_type"].isin(["Whole-Sentence PPL Acc", "Log-Prob Acc"]))
        & (gb["sig_vs_chance_or_base"] == "Yes")
        & (gb["score_value"].notna())
        & (gb["score_value"] < 50.0)
    ]

    # Dynamic Noh2026 BabyLM objective split
    noh_blm = gb[(gb["study_id"] == "Noh2026") & (gb["dev_tier"] != "Superhuman (>1B)")].copy()
    noh_blm["freq"] = np.where(noh_blm["construction_family"].str.contains("High-Freq"), "High-Freq", "Low-Freq")

    def noh_stat(obj: str, freq: str) -> str:
        g = noh_blm[(noh_blm["objective"] == obj) & (noh_blm["freq"] == freq)]
        s = int((g["sig_vs_chance_or_base"] == "Yes").sum())
        return f"{s}/{len(g)} ({100.0 * s / len(g):.1f}%)" if len(g) else "0/0"

    md = f"""# Quantitative Synthesis Summary (Audited Dataset)

Generated deterministically from `data/audited/` (**{len(meta)} studies**, **{len(ga)} Group A rows**, **{len(gb)} Group B rows**, **{len(ga) + len(gb)} total audited observations**).

## 1. Headline Methodological Split (Group A vs. Group B)
- **Group A (2×2 Factorial Regional Surprisal, n = 3 studies)**: `{ga_stance}` — **3/3 (100%) conclude `Supports PoS`**.
- **Group B (Binary Minimal-Pair Benchmarks, n = 7 studies)**: `{gb_stance}` — **7/7 (100%) conclude `Mixed / Nuanced`**.
- **Implication**: Stricter regional factorial licensing tests (requiring simultaneous `[-gap]` FGE, `[+gap]` UGE, and island suppression) consistently expose deficits that aggregate whole-sentence minimal-pair accuracies partially obscure.

## 2. Group A Synthesis: FGE vs. UGE Asymmetry & Island Suppression
- Across `Chang2025` & `Howitt2024`, child- and adolescent-scale models frequently acquire the **Filled-Gap Effect (`[-gap]`)** while failing the **Unlicensed-Gap Effect (`[+gap]`)** and **island suppression**.
- Across all **{len(isl)}** Group A island-suppression evaluations:
  - **Full (Zero CI)**: **{len(full_rows)} / {len(isl)} ({100.0 * len(full_rows) / len(isl):.1f}%)** — only `{", ".join(full_rows["obs_id"].tolist())}` (Superhuman `GPT-2` in `Chang2025` and data-augmented `Cleft-RNN` on Wh-Object in `Howitt2024`).
  - **Partial Reduction**: **{int((isl["island_suppression"] == "Partial Reduction").sum())} / {len(isl)}**.
  - **Failed**: **{int((isl["island_suppression"] == "Failed").sum())} / {len(isl)} ({100.0 * (isl["island_suppression"] == "Failed").mean():.1f}%)**.
- **`Lan2024` Data Augmentation Jump**: Adding just 200 targeted sentences to 90M-token Wikipedia Transformer raised 2×2 DiD accuracy from **{pg_base:.1f}% → {pg_aug:.1f}% (+{pg_aug - pg_base:.1f} pp)** on Parasitic Gaps and **{atb_base:.1f}% → {atb_aug:.1f}% (+{atb_aug - atb_base:.1f} pp)** on ATB movement.

## 3. Group B Synthesis: Developmental Scaling, Objective Split & Interventions
- **Two-sided significance safeguard**: **{len(below_50)}** Group B accuracy rows (all in `Yang2026`, excluding `Noh2026` negative t-statistics) have `sig_vs_chance_or_base = Yes` with `score_value < 50%` (significantly *below* chance); all positive acquisition counts in `table_4_group_b_dev_scaling.csv` explicitly separate `n_sig_above_50` from `n_sig_below_50`.
- **Objective split (`Noh2026`, 24 BabyLMs across 10M + 100M tracks)**:
  - **Encoders (MLM)**: {noh_stat("MLM (Masked)", "High-Freq")} significant on High-Freq, {noh_stat("MLM (Masked)", "Low-Freq")} on Low-Freq.
  - **Decoders (CLM)**: **{noh_stat("CLM (Autoregressive)", "High-Freq")}** significant on High-Freq, **{noh_stat("CLM (Autoregressive)", "Low-Freq")}** on Low-Freq.
  - **Hybrid (NTP+MLM)**: {noh_stat("Hybrid", "High-Freq")} on High-Freq, {noh_stat("Hybrid", "Low-Freq")} on Low-Freq.
- **Inductive bias dissociation**: Structural priors (`PCFG Prior`, `Dyck Pre-Pretraining`, `UG Pre-Pretraining`) and working-memory constraints (`WM Attention`, `Fleeting Memory`) reliably boost **Simple Filler-Gap** accuracy over baselines, whereas **Island Constraints** show weak, flat, or negative mean deltas (e.g., `Cacioli2026` PCFG Prior drops islands by -5 to -15 pp; `Mita2026` English-centric UG PPT drops `wh_island` by -10.3 pp).

## 4. Generated Outputs
- **Tables (`outputs/tables/`)**:
  - `table_1_study_overview.csv`
  - `table_2_group_a_bijectivity_islands.csv`
  - `table_3_group_a_lan_scaling.csv`
  - `table_4_group_b_dev_scaling.csv`
  - `table_5_group_b_objective_split.csv`
  - `table_6_intervention_synthesis.csv`
- **Figures (`outputs/figures/`, PNG 300 DPI + vector PDF)**:
  - `fig1_group_a_asymmetry_and_islands`
  - `fig2_lan2024_scaling_and_augmentation`
  - `fig3_group_b_scaling_by_phenomenon`
  - `fig4_objective_and_interventions`
"""
    (OUT_TABLES / "synthesis_summary.md").write_text(md, encoding="utf-8")


def main() -> None:
    OUT_TABLES.mkdir(parents=True, exist_ok=True)
    OUT_FIGS.mkdir(parents=True, exist_ok=True)

    meta, ga, gb = load_audited()
    t1 = build_table_1_overview(meta, ga, gb)
    t2 = build_table_2_group_a(ga)
    t3 = build_table_3_lan(ga)
    t4 = build_table_4_group_b_scaling(gb)
    t5 = build_table_5_objective_split(gb)
    deltas_b = compute_matched_group_b_deltas(gb)
    t6 = build_table_6_interventions(ga, gb, deltas_b)

    make_fig1_group_a(t2)
    make_fig2_lan2024(t3)
    make_fig3_group_b_scaling(gb)
    make_fig4_objective_and_interventions(gb, deltas_b)

    write_markdown_summary(meta, t1, t2, t3, t4, t5, t6, ga, gb)

    print("Synthesis complete!")
    print(f"  Tables written to:  {OUT_TABLES}")
    print(f"  Figures written to: {OUT_FIGS}")


if __name__ == "__main__":
    main()
