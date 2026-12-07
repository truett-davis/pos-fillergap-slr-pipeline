# Manuscript-Ready Synthesis Tables

Generated deterministically from `data/audited/` and `outputs/tables/`.

## Table 1: Overview of Included Primary Studies (k = 10, N = 451 Audited Observations)

| Study | Group | Venue | Models Evaluated | Training Scale | Obs. | PoS Stance |
| --- | --- | --- | --- | --- | ---: | --- |
| Chang et al. (2025) | Group A | EMNLP 2025 | GPT-2 (5 BabyLM/WebText variants) | 10M, 100M, 40GB | 76 | Supports PoS |
| Howitt et al. (2024) | Group A | CoNLL 2024 | Gulordava LSTM (Baseline, Cleft, Topic) | 90M (+864 aug.) | 22 | Supports PoS |
| Lan et al. (2024/2026) | Group A | Linguistic Inquiry | LSTM, Transformer, GPT-2/J/3 | 8.6M–402B (+200 aug.) | 16 | Supports PoS |
| Cacioli (2026) | Group B | CDL 2026 | BabyBERTa (PCFG & Random Control) | 1.25M, 2.5M, 5M | 18 | Mixed / Nuanced |
| Madhyastha & Adamcová (2026) | Group B | Findings ACL 2026 | GPT-2-small (9 WM attention variants) | 10M, 100M | 40 | Mixed / Nuanced |
| Mita et al. (2026) | Group B | BabyLM Workshop | GPT-2-small (BL, Dyck, MS, BCC) | 33.3M/lang (100M tri.) | 19 | Mixed / Nuanced |
| Noh & Song (2026) | Group B | Findings ACL 2026 | 24 BabyLMs (MLM/CLM/Hybrid) + 4 base | 10M, 100M, >1B | 56 | Mixed / Nuanced |
| Yang et al. (2026) | Group B | arXiv Preprint | GPT-2, LSTM, 5-gram, TPT (POSH-Bench) | 10M–100M, 40GB | 180 | Mixed / Nuanced |
| Padovani et al. (2025) | Group B (Optional) | EMNLP 2025 | GPT-2 (CLM), RoBERTa (MLM) | 4.3M (CHILDES/Wiki) | 16 | Mixed / Nuanced |
| Thamma & Heilbron (2026) | Group B (Secondary) | TACL 2026 | GPT-2 13.7M (Perfect vs. Fleeting Mem.) | 10M, 100M | 8 | Mixed / Nuanced |

*Note.* Every Group A study (3/3) concludes `Supports PoS`, whereas every Group B study (7/7) concludes `Mixed / Nuanced`.

---

## Table 2: Group A FGE vs. UGE Bijectivity Asymmetry and Island Suppression (Chang et al., 2025; Howitt et al., 2024)

| Dev. Tier | Region | FGE [-gap] Pass | UGE [+gap] Pass | Full Bijectivity | Island Suppression (Full / Partial / Fail) |
| --- | --- | ---: | ---: | ---: | --- |
| Early Child (<=10M) | All | 21/32 (65.6%) | 5/28 (17.9%) | 3/32 (9.4%) | 0 / 0 / 16 (n=16) |
| Early Child (<=10M) | Local | 8/13 (61.5%) | 2/12 (16.7%) | 2/13 (15.4%) | 0 / 0 / 7 (n=7) |
| Early Child (<=10M) | Global | 13/19 (68.4%) | 3/16 (18.8%) | 1/19 (5.3%) | 0 / 0 / 9 (n=9) |
| Adolescent (51-100M) | All | 35/51 (68.6%) | 26/50 (52.0%) | 19/52 (36.5%) | 1 / 9 / 17 (n=27) |
| Adolescent (51-100M) | Local | 20/34 (58.8%) | 23/35 (65.7%) | 17/35 (48.6%) | 1 / 7 / 10 (n=18) |
| Adolescent (51-100M) | Global | 15/17 (88.2%) | 3/15 (20.0%) | 2/17 (11.8%) | 0 / 2 / 7 (n=9) |
| Superhuman (>1B) | All | 9/9 (100.0%) | 6/9 (66.7%) | 6/9 (66.7%) | 2 / 2 / 0 (n=4) |
| Superhuman (>1B) | Local | 4/4 (100.0%) | 4/4 (100.0%) | 4/4 (100.0%) | 1 / 1 / 0 (n=2) |
| Superhuman (>1B) | Global | 5/5 (100.0%) | 2/5 (40.0%) | 2/5 (40.0%) | 1 / 1 / 0 (n=2) |

*Note.* Across all 47 Group A island-suppression evaluations, only 3 (6.4%) achieve Full (Zero CI) suppression: pretrained GPT-2 in Chang et al. (2025) (`Chang2025_006`, `Chang2025_009`) and data-augmented Cleft-RNN on Wh-Object islands in Howitt et al. (2024) (`Howitt2024_012`). In Lan et al. (2024/2026), adding 200 targeted sentences to Wikipedia Transformer (90M) increased 2×2 DiD accuracy from 14.4% to 65.5% (+51.1 pp) on Parasitic Gaps and from 56.7% to 97.2% (+40.5 pp) on ATB movement.

---

## Table 3: Group B Minimal-Pair Accuracy Across Developmental Tiers and Phenomena

| Dev. Tier | Phenomenon | n (Studies) | Mean ± SD (%) | Median [Min–Max] | Sig. >50% / <50% |
| --- | --- | ---: | ---: | ---: | ---: |
| Early Child (<=10M) | Simple Filler-Gap | 27 (3) | 77.1 ± 10.0 | 79.2 [65.0–97.1] | NR |
| Early Child (<=10M) | Island Constraints | 36 (4) | 61.0 ± 10.9 | 60.6 [42.3–88.3] | 9/9 (0 <50%) |
| Early Child (<=10M) | Wanna-Contraction | 9 (1) | 57.0 ± 24.5 | 65.3 [7.6–77.7] | 5/9 (2 <50%) |
| Preschool (11-50M) | Simple Filler-Gap | 8 (1) | 51.5 ± 25.5 | 50.4 [25.1–78.3] | NR |
| Preschool (11-50M) | Island Constraints | 26 (2) | 72.0 ± 6.9 | 72.2 [56.9–82.9] | 18/18 (0 <50%) |
| Preschool (11-50M) | Wanna-Contraction | 18 (1) | 61.1 ± 19.2 | 62.5 [5.8–84.9] | 11/18 (2 <50%) |
| Adolescent (51-100M) | Simple Filler-Gap | 10 (1) | 71.9 ± 1.7 | 71.8 [68.5–74.3] | NR |
| Adolescent (51-100M) | Island Constraints | 16 (2) | 61.2 ± 12.2 | 56.3 [49.7–82.8] | 6/6 (0 <50%) |
| Adolescent (51-100M) | Wanna-Contraction | 6 (1) | 70.5 ± 15.1 | 69.7 [53.2–92.1] | 5/6 (0 <50%) |
| Superhuman (>1B) | Island Constraints | 1 (1) | 95.1 | 95.1 [95.1–95.1] | 1/1 (0 <50%) |
| Superhuman (>1B) | Wanna-Contraction | 1 (1) | 43.6 | 43.6 [43.6–43.6] | 0/1 (1 <50%) |

*Note.* Excludes plot-only rows (`Thamma2026`, `Yang2026` Exp. 3), `Noh2026` final-token surprisal *t*-statistics, and `Yang2026` fine-grained island subtypes (using `Island (Aggregate)` to prevent double-counting). Two-sided χ² tests in `Yang2026` flag significantly below-chance (<50%) accuracies as significant; `Sig. >50% / <50%` separates genuine above-chance acquisition from significantly below-chance scores.

---

## Table 4: Group B Intervention Effects Relative to Matched Baselines

| Phenomenon | Intervention Type | Study | n | Mean Δ (pp) | Range [Min, Max] |
| --- | --- | --- | ---: | ---: | ---: |
| Island Constraints | WM Attention | Madhyastha2026 | 18 | +1.26 | [-3.7, +7.7] |
| Island Constraints | Dyck Pre-Pretraining | Mita2026 | 3 | +0.70 | [-0.3, +2.6] |
| Island Constraints | UG Pre-Pretraining | Mita2026 | 6 | -0.75 | [-10.3, +5.7] |
| Island Constraints | Corpus Filtering | Yang2026 | 9 | -1.72 | [-10.6, +4.4] |
| Island Constraints | PCFG Prior | Cacioli2026 | 4 | -8.75 | [-15.0, -3.0] |
| Island Constraints | Random Grammar Control | Cacioli2026 | 4 | -10.00 | [-17.0, -3.0] |
| Simple Filler-Gap | Dyck Pre-Pretraining | Mita2026 | 2 | +5.80 | [+4.9, +6.7] |
| Simple Filler-Gap | PCFG Prior | Cacioli2026 | 4 | +5.32 | [-0.2, +11.7] |
| Simple Filler-Gap | UG Pre-Pretraining | Mita2026 | 4 | +4.20 | [+1.3, +7.5] |
| Simple Filler-Gap | WM Attention | Madhyastha2026 | 18 | +0.57 | [-3.9, +2.8] |
| Simple Filler-Gap | Random Grammar Control | Cacioli2026 | 4 | -2.85 | [-9.9, +2.9] |
| Wanna-Contraction | Corpus Filtering | Yang2026 | 9 | +12.27 | [-9.0, +68.8] |

*Note.* Positive Δ indicates higher accuracy than the study's matched baseline. Plot-only interventions (`Thamma2026` Fleeting Memory: significant gains on 2/2 Simple Filler-Gap and 1/2 Island panels; `Yang2026` Exp. 3: Tree-Planted Transformer tracks baseline while combined Dyck + Dynamic Recency selectively aids islands) are reported qualitatively in `table_6_intervention_synthesis.csv`.

---

## Table 5: PRISMA Coder 1 (Deterministic LLM) vs. Coder 2 (Human Audit) Reliability

| Dataset | Matched Rows | Added | Removed | Cells Corrected / Total | Cell Agreement |
| --- | ---: | ---: | ---: | ---: | ---: |
| Group A (Factorial Surprisal) | 114 | 0 | 0 | 55 / 2,622 | 97.90% |
| Group B (Minimal-Pair Benchmarks) | 331 | 6 | 0 | 65 / 6,620 | 99.02% |
| Combined Audited Dataset | 445 | 6 | 0 | 120 / 9,242 | 98.70% |
