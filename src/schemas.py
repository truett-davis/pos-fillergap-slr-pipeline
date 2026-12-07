"""Strict Pydantic v2 schemas for PRISMA-auditable systematic review extraction."""

from typing import Literal, Optional
from pydantic import BaseModel, ConfigDict, Field, model_validator

DevTier = Literal[
    "Early Child (<=10M)",
    "Preschool (11-50M)",
    "Adolescent (51-100M)",
    "Superhuman (>1B)",
]


def derive_dev_tier(token_budget_M: Optional[float], fallback: DevTier) -> DevTier:
    """Deterministically map numeric token_budget_M to DevTier to avoid LLM binning errors."""
    if token_budget_M is None:
        return fallback
    if token_budget_M <= 10.0:
        return "Early Child (<=10M)"
    if token_budget_M <= 50.0:
        return "Preschool (11-50M)"
    if token_budget_M <= 100.0:
        return "Adolescent (51-100M)"
    if token_budget_M >= 1000.0:
        return "Superhuman (>1B)"
    return fallback

PosStance = Literal["Supports PoS", "Challenges PoS", "Mixed / Nuanced"]

GroupAConstruction = Literal[
    "Wh-Object",
    "Wh-Subject",
    "Wh-PP",
    "Clefting",
    "Topicalization",
    "Topicalization (With Intro)",
    "Topicalization (Without Intro)",
    "Tough-Movement",
    "Parasitic Gap",
    "ATB",
    "Double Gaps",
]

GroupBConstruction = Literal[
    "Wh-Object",
    "Wh-Subject",
    "Relative Clause",
    "Filler-Gap (Aggregate)",
    "Wanna-Contraction",
    "Wanna-Contraction (High-Freq)",
    "Wanna-Contraction (Low-Freq)",
    "Island (Aggregate)",
    "Wh-vs-That",
]

IslandType = Literal[
    "None (Simple)",
    "Wh-Island",
    "Adjunct Island",
    "Complex NP Island",
    "Coordinate Structure",
    "Subject Island",
    "Island (Aggregate)",
]


class StudyMetadataExtraction(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    study_id: str
    primary_models: str = Field(description="Comma-separated list of evaluated models.")
    training_corpora: str = Field(description="Comma-separated list of training corpora.")
    pos_stance: PosStance
    notes: str = Field(description="Key methodological caveats (e.g., MLM vs CLM, multilingual split, plot-only data).")


class GroupAObservation(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    model_name: str
    architecture: Literal["GPT-2", "LSTM", "Llama", "Transformer (Custom)", "Other"]
    training_corpus: str
    token_budget_M: Optional[float] = Field(
        None, description="Training tokens/words in millions. Use null if unbounded/unspecified."
    )
    dev_tier: DevTier
    intervention_type: Literal[
        "None/Baseline",
        "Corpus Filtering",
        "Curriculum",
        "Phoneme Input",
        "Data Augmentation",
        "Extended Training",
    ]
    construction_family: GroupAConstruction
    island_type: IslandType
    surprisal_region: Literal[
        "Local Post-Gap",
        "Local Filled-Gap",
        "Local Critical Word",
        "Global Clausal",
    ]
    log_base: Literal["bits (log2)", "nats (ln)", "NR"]
    uge_coef: Optional[float] = Field(
        None,
        description="Unlicensed Gap Effect ([+gap] or [gap+] filler effect). Match label, not column order. Null if NR.",
    )
    uge_pass: Literal["Yes", "No", "NR"]
    fge_coef: Optional[float] = Field(
        None,
        description="Filled Gap Effect ([-gap] or [gap-] filler effect). Match label, not column order. Null if NR.",
    )
    fge_pass: Literal["Yes", "No", "NR"]
    bijectivity_pass: Literal["Yes", "No", "Partial", "NR"]
    interaction_score: Optional[float] = Field(
        None,
        description="Standardized wh-licensing / DiD interaction (positive = learned). Invert negative regression signs and set sign_inverted=true.",
    )
    sign_inverted: bool = Field(
        False, description="True if the source reported a negative interaction term that was inverted for harmonization."
    )
    did_accuracy_pct: Optional[float] = Field(
        None, description="Percentage of items where Delta_+filler > Delta_-filler (e.g., Lan et al.). Null if N/A."
    )
    island_suppression: Literal["Full (Zero CI)", "Partial Reduction", "Failed", "N/A"]
    p_value: str = Field(description="Exact p-value or threshold (e.g., '<.001', '0.052', 'n.s.', 'NR').")
    source_location: str = Field(description="Exact table, figure, or section reference.")
    evidence_quote: str = Field(description="Short verbatim quote or exact table cell values justifying this row.")

    @model_validator(mode="after")
    def _enforce_dev_tier(self) -> "GroupAObservation":
        self.dev_tier = derive_dev_tier(self.token_budget_M, self.dev_tier)
        return self


class GroupBObservation(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    model_name: str
    architecture: Literal[
        "GPT-2", "LSTM", "Llama", "BabyBERTa", "RoBERTa", "LTG-BERT", "N-gram", "Other"
    ]
    objective: Literal["CLM (Autoregressive)", "MLM (Masked)", "Hybrid"]
    training_corpus: str
    token_budget_M: Optional[float] = Field(
        None, description="Training tokens/words in millions (use English slice ~33M for multilingual 100M)."
    )
    dev_tier: DevTier
    intervention_type: Literal[
        "None/Baseline",
        "Corpus Filtering",
        "PCFG Prior",
        "Random Grammar Control",
        "WM Attention",
        "UG Pre-Pretraining",
        "Dyck Pre-Pretraining",
        "Dyck + WM Attention",
        "Tree-Planted Transformer",
        "Fleeting Memory",
    ]
    benchmark_suite: Literal["POSH-Bench", "BLiMP", "BLiMP-NL", "Zorro", "Custom/Synthetic"]
    construction_family: GroupBConstruction
    island_type: IslandType
    metric_type: Literal[
        "Whole-Sentence PPL Acc",
        "Log-Prob Acc",
        "Final-Token Surprisal t-stat",
    ]
    score_value: Optional[float] = Field(
        None, description="Exact numeric accuracy (0-100) or t-statistic. MUST be null if only shown in a bar/line plot without printed numbers."
    )
    plot_only: bool = Field(
        False, description="True if exact number is not printed in text/table and only shown visually in a figure."
    )
    sd_or_ci: str = Field("NR", description="Cross-seed SD or 95% CI (e.g., '±2.0'), or 'NR'.")
    delta_vs_baseline_pp: Optional[float] = Field(
        None, description="Percentage-point change vs. matched baseline, if reported."
    )
    sig_vs_chance_or_base: Literal["Yes", "No", "NR"]
    p_value: str = Field(description="Exact p-value or threshold (e.g., '<.001', 'n.s.', 'NR').")
    source_location: str = Field(description="Exact table, figure, or section reference.")
    evidence_quote: str = Field(description="Short verbatim quote or exact table cell values justifying this row.")

    @model_validator(mode="after")
    def _enforce_dev_tier(self) -> "GroupBObservation":
        self.dev_tier = derive_dev_tier(self.token_budget_M, self.dev_tier)
        return self


class GroupAExtraction(BaseModel):
    metadata: StudyMetadataExtraction
    observations: list[GroupAObservation]


class GroupBExtraction(BaseModel):
    metadata: StudyMetadataExtraction
    observations: list[GroupBObservation]
