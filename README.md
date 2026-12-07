# Filler-Gap Dependencies & Poverty of the Stimulus — Systematic Review Extraction Pipeline

Auditable, PRISMA-aligned extraction pipeline (Coder 1: deterministic LLM with strict Pydantic JSON schemas; Coder 2: human verification with automated diff logging).

## Repository Layout
```text
pos-fillergap-slr-pipeline/
├── config/
│   └── studies.yaml              # Declarative manifest of Group A & Group B papers
├── papers/                       # Local PDFs (gitignored; SHA-256 hashed in manifests)
├── src/
│   ├── schemas.py                # Strict Pydantic v2 schemas & controlled vocabularies
│   ├── prompts.py                # Versioned extraction prompts (PROMPT_VERSION)
│   ├── extract.py                # Deterministic (temp=0.0) Gemini extraction + audit log
│   ├── build_tables.py           # Compiles JSON -> tidy CSVs + formatted 3-tab XLSX + sanity checks
│   ├── audit_diff.py             # Coder 1 vs. Coder 2 cell-level agreement & diff report
│   ├── analyze.py                # Quantitative synthesis tables & 300-DPI/vector figures
│   └── export_manuscript.py      # Manuscript-ready Markdown/LaTeX tables & PRISMA Methods text
├── data/
│   ├── raw_extractions/          # Per-paper JSON outputs (commit to git)
│   ├── manifests/                # extraction_log.jsonl (PDF hashes, model, prompt hash)
│   ├── compiled/                 # Frozen Coder 1 CSVs & slr_extraction_master.xlsx
│   └── audited/                  # Coder 2 verified CSVs & audit_diff_*.csv
└── outputs/
    ├── tables/                   # Tidy synthesis CSVs & synthesis_summary.md
    ├── figures/                  # Publication figures (300-DPI PNG + vector PDF)
    └── manuscript/               # PRISMA Methods draft, Markdown & booktabs LaTeX tables
```

## Quick Start

1. **Initialize Git & Python environment:**
   ```bash
   git init
   python -m venv .venv && source .venv/bin/activate
   pip install -r requirements.txt
   cp .env.example .env  # add your GEMINI_API_KEY
   ```

2. **Place included PDFs into `papers/`** matching the filenames in `config/studies.yaml`.

3. **Run Coder 1 extraction (deterministic, `temperature=0.0`):**
   ```bash
   python src/extract.py --all --model gemini-4-neon
   ```
   Or test on a single paper first:
   ```bash
   python src/extract.py --study Chang2025
   ```

4. **Compile into tidy CSVs + 3-tab Excel workbook:**
   ```bash
   python src/build_tables.py
   git add data/raw_extractions data/manifests data/compiled
   git commit -m "Coder 1: initial deterministic LLM extraction"
   ```

5. **Perform Coder 2 human audit:**
   - Open `data/compiled/slr_extraction_master.xlsx` (save a working copy in `data/audited/`).
   - Verify each row against its `source_location` and `evidence_quote`, filling `coder2_verified`, `coder2_correction`, and `coder2_notes`.
   - Export audited sheets as UTF-8 CSVs to `data/audited/group_a_factorial.csv`, `data/audited/group_b_minimal_pairs.csv`, and `data/audited/study_metadata.csv`.

6. **Generate the PRISMA inter-coder audit report:**
   ```bash
   python src/audit_diff.py
   git add data/audited
   git commit -m "Coder 2: completed human audit and generated diff log"
   ```

7. **Run quantitative synthesis and export manuscript tables/figures:**
   ```bash
   python src/analyze.py
   python src/export_manuscript.py
   ```

## Completed Audit Snapshot (`v1.0-audited`)
- **Studies**: 10 primary sources (3 Group A factorial regional surprisal; 7 Group B minimal-pair benchmarks).
- **Audited dataset**: 451 total observations (114 Group A; 337 Group B).
- **PRISMA Inter-Coder Agreement**: **98.70%** overall cell-level agreement (Group A: 97.90%, 55/2,622 cells revised; Group B: 99.02%, 65/6,620 cells revised, 6 rows added, 0 removed).
