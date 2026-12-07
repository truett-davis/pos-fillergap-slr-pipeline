# Quantitative Synthesis Summary (Audited Dataset)

Generated deterministically from `data/audited/` (**10 studies**, **114 Group A rows**, **337 Group B rows**, **451 total audited observations**).

## 1. Headline Methodological Split (Group A vs. Group B)
- **Group A (2×2 Factorial Regional Surprisal, n = 3 studies)**: `{'Supports PoS': 3}` — **3/3 (100%) conclude `Supports PoS`**.
- **Group B (Binary Minimal-Pair Benchmarks, n = 7 studies)**: `{'Mixed / Nuanced': 7}` — **7/7 (100%) conclude `Mixed / Nuanced`**.
- **Implication**: Stricter regional factorial licensing tests (requiring simultaneous `[-gap]` FGE, `[+gap]` UGE, and island suppression) consistently expose deficits that aggregate whole-sentence minimal-pair accuracies partially obscure.

## 2. Group A Synthesis: FGE vs. UGE Asymmetry & Island Suppression
- Across `Chang2025` & `Howitt2024`, child- and adolescent-scale models frequently acquire the **Filled-Gap Effect (`[-gap]`)** while failing the **Unlicensed-Gap Effect (`[+gap]`)** and **island suppression**.
- Across all **47** Group A island-suppression evaluations:
  - **Full (Zero CI)**: **3 / 47 (6.4%)** — only `Chang2025_006, Chang2025_009, Howitt2024_012` (Superhuman `GPT-2` in `Chang2025` and data-augmented `Cleft-RNN` on Wh-Object in `Howitt2024`).
  - **Partial Reduction**: **11 / 47**.
  - **Failed**: **33 / 47 (70.2%)**.
- **`Lan2024` Data Augmentation Jump**: Adding just 200 targeted sentences to 90M-token Wikipedia Transformer raised 2×2 DiD accuracy from **14.4% → 65.5% (+51.1 pp)** on Parasitic Gaps and **56.7% → 97.2% (+40.5 pp)** on ATB movement.

## 3. Group B Synthesis: Developmental Scaling, Objective Split & Interventions
- **Two-sided significance safeguard**: **12** Group B accuracy rows (all in `Yang2026`, excluding `Noh2026` negative t-statistics) have `sig_vs_chance_or_base = Yes` with `score_value < 50%` (significantly *below* chance); all positive acquisition counts in `table_4_group_b_dev_scaling.csv` explicitly separate `n_sig_above_50` from `n_sig_below_50`.
- **Objective split (`Noh2026`, 24 BabyLMs across 10M + 100M tracks)**:
  - **Encoders (MLM)**: 8/15 (53.3%) significant on High-Freq, 4/15 (26.7%) on Low-Freq.
  - **Decoders (CLM)**: **0/7 (0.0%)** significant on High-Freq, **0/7 (0.0%)** on Low-Freq.
  - **Hybrid (NTP+MLM)**: 0/2 (0.0%) on High-Freq, 0/2 (0.0%) on Low-Freq.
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
