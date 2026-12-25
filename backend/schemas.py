"""Pydantic data models for the biotech research engine."""

from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, Field


class SourceLink(BaseModel):
    label: str
    url: str
    category: Literal["SEC", "ClinicalTrials", "PubMed", "FDA", "IR", "Web"] = "Web"


class JargonTerm(BaseModel):
    term: str
    plain_english: str
    why_it_matters: str


class Assumption(BaseModel):
    id: str
    category: Literal["Financial", "Clinical", "Regulatory", "Market", "Valuation"]
    statement: str
    confidence: Literal["Low", "Medium", "High"] = "Medium"
    impact_if_wrong: str


class IfThenScenario(BaseModel):
    condition: str
    outcome: str
    probability: Literal["Low", "Medium", "High"] = "Medium"
    implied_action: str
    rr_impact: str


class TrialSummary(BaseModel):
    nct_id: str
    title: str
    phase: str
    status: str
    conditions: list[str] = Field(default_factory=list)
    interventions: list[str] = Field(default_factory=list)
    enrollment: int | None = None
    primary_endpoints: list[str] = Field(default_factory=list)
    completion_date: str | None = None
    study_design: str = "Not specified"
    url: str = ""


class BalanceSheetAnalysis(BaseModel):
    ticker: str
    company_name: str
    cik: str | None = None
    recent_filings: list[SourceLink] = Field(default_factory=list)
    cash_runway_note: str
    dilution_risk: Literal["Low", "Medium", "High", "Unknown"] = "Unknown"
    basic_shares: str = "Verify in latest 10-Q/10-K cover page"
    fully_diluted_shares: str = "Basic + pre-funded warrants + options + RSUs + warrants"
    pre_funded_warrants: str = "Check latest 10-Q equity footnote & recent 424B5/8-K"
    warrants_summary: str = "Check strike prices, expiry dates, and cashless exercise terms"
    free_float: str = "Check Yahoo Finance / Nasdaq / 13D/G insider holdings"
    short_interest: str = "Check FINRA / Exchange short interest report (% of float & days to cover)"
    financing_options_availed: list[str] = Field(default_factory=list)
    key_observations: list[str] = Field(default_factory=list)


class ClinicalAnalysis(BaseModel):
    trials: list[TrialSummary] = Field(default_factory=list)
    design_quality_notes: list[str] = Field(default_factory=list)
    endpoint_analysis: list[str] = Field(default_factory=list)
    trial_risk_analysis: list[str] = Field(default_factory=list)
    key_takeaway: str = ""


class SkepticRisk(BaseModel):
    title: str
    severity: Literal["Low", "Medium", "High"] = "Medium"
    detail: str
    what_to_watch: str


class CompetitorProfile(BaseModel):
    name: str
    asset_and_phase: str
    dosing_and_route: str
    key_trial_results: str
    upper_hand_vs_target: str
    if_then_vs_competitor: str
    source_url: str = ""


class DeepIntelInsight(BaseModel):
    category: Literal[
        "Conference Call",
        "Medical Conference",
        "Management / Governance",
        "BD / Partnership",
        "IP / Patent",
        "CMC / Manufacturing",
        "Commercial / Payer",
        "Regulatory",
        "Other",
    ] = "Other"
    headline: str
    full_analysis: str
    why_it_matters: str
    source_url: str = ""


class AuditEvaluation(BaseModel):
    stance: Literal["Neutral-Skeptical", "Cautious Bull", "Pass / Avoid", "High Conviction"] = "Neutral-Skeptical"
    story_arc: str
    independent_risk_analysis: str
    independent_rr_verdict: str
    conviction_score: int = Field(default=50, ge=0, le=100)
    what_would_change_my_mind: str


class ValuationModel(BaseModel):
    tam_usd_m: float = 2000.0
    market_share_pct: float = 15.0
    peak_sales_multiple: float = 4.0
    pos_pct: float = 35.0
    pos_base_rate_note: str = "Default 35%; adjust by phase & disease area (P1 ~7.9%, P2 ~15.1%, P3 ~52.4%)"
    discount_factor: float = 0.75
    cash_usd_m: float = 150.0
    debt_usd_m: float = 25.0
    fully_diluted_shares_m: float = 50.0
    rationale: str = ""
    line_explanations: list[str] = Field(default_factory=list)
    sensitivity: dict[str, float] = Field(default_factory=dict)
    residual_value_on_failure_usd_m: float = 0.0
    # Scenario-based valuations
    bull_case: dict[str, float] | None = None
    base_case: dict[str, float] | None = None
    bear_case: dict[str, float] | None = None


class ScreenerResult(BaseModel):
    ticker: str
    company_name: str
    rr_rating: Literal["Strong R/R", "Moderate R/R", "Asymmetric Spec", "Weak / Wait", "Needs Data"] = "Needs Data"
    multibagger_score: int = Field(default=50, ge=0, le=100)
    next_catalyst: str = "TBD"
    one_liner: str = ""
    has_active_trials: bool = False
    trial_count: int = 0


class NumericFinancials(BaseModel):
    cash_usd_m: float | None = None
    marketable_securities_usd_m: float | None = None
    total_debt_usd_m: float | None = None
    quarterly_burn_usd_m: float | None = None
    cash_runway_months: float | None = None
    basic_shares_m: float | None = None
    fully_diluted_shares_m: float | None = None
    pre_funded_warrants_count: int | None = None
    standard_warrants_count: int | None = None
    source_filing: str = ""
    source_filing_date: str = ""
    extraction_note: str = ""


class CompetitorAnalysis(BaseModel):
    name: str
    asset_name: str
    phase: str
    indication: str
    dosing_and_route: str
    key_trial_results: str
    hazard_ratio: str | None = None
    orr: str | None = None
    pfs: str | None = None
    os: str | None = None
    grade3_ae_rate: str | None = None
    upper_hand_vs_target: str
    if_then_vs_target: str
    source_url: str = ""
    category: Literal["Direct Competitor", "Standard of Care", "Emerging", "Big Pharma Incumbent"] = "Direct Competitor"


class PatentInsight(BaseModel):
    patent_id: str
    title: str
    filing_date: str
    expiry_date: str
    status: Literal["Granted", "Pending", "Expired", "Abandoned"] = "Pending"
    coverage_summary: str
    freedom_to_operate_risk: Literal["Low", "Medium", "High"] = "Medium"
    cliff_impact: str = ""
    source_url: str = ""


class ManagementInsight(BaseModel):
    ceo_name: str = ""
    ceo_track_record: str = ""
    key_person_risk: Literal["Low", "Medium", "High"] = "Medium"
    insider_buying_last_6m: str = ""
    insider_selling_last_6m: str = ""
    governance_flags: list[str] = Field(default_factory=list)
    board_independence: str = ""
    source_url: str = ""


class CommercialInsight(BaseModel):
    reimbursement_status: str = ""
    payer_coverage: str = ""
    pricing_strategy: str = ""
    market_access_barriers: str = ""
    commercial_readiness: Literal["Pre-commercial", "Launch Ready", "Commercial"] = "Pre-commercial"
    peak_sales_estimate_usd_m: float | None = None
    source_url: str = ""


class SafetyInsight(BaseModel):
    grade3_ae_rate: str = ""
    discontinuation_rate: str = ""
    serious_adverse_events: str = ""
    black_box_warning: bool = False
    liver_toxicity_flag: bool = False
    cardiotoxicity_flag: bool = False
    safety_versus_soe: str = ""
    source_url: str = ""


class CatalystEvent(BaseModel):
    date: str
    event_type: Literal["PDUFA", "Primary Readout", "FDA Meeting", "Conference Presentation", "Earnings", "8-K Filing", "Patent Expiry"] = "Primary Readout"
    description: str
    importance: Literal["Low", "Medium", "High", "Critical"] = "Medium"
    source_url: str = ""


class DealEconomics(BaseModel):
    partner_name: str = ""
    deal_type: Literal["License", "Co-development", "Co-promotion", "M&A", "None disclosed"] = "None disclosed"
    upfront_usd_m: float | None = None
    milestones_usd_m: float | None = None
    royalty_pct: float | None = None
    territorial_rights: str = ""
    opt_in_terms: str = ""
    source_url: str = ""


class InsiderTrading(BaseModel):
    ceo_buying_last_6m_usd: float | None = None
    insider_buying_last_6m_usd: float | None = None
    insider_selling_last_6m_usd: float | None = None
    insider_ownership_pct: float | None = None
    notable_buying_signal: bool = False
    notable_selling_signal: bool = False
    analysis: str = ""
    source_url: str = ""


class CashQuality(BaseModel):
    cash_usd_m: float | None = None
    restricted_cash_usd_m: float | None = None
    marketable_securities_usd_m: float | None = None
    available_liquidity_usd_m: float | None = None
    pledged_cash_usd_m: float | None = None
    cash_quality_note: str = ""


class RunwayVsCatalyst(BaseModel):
    cash_runway_months: float | None = None
    months_to_next_catalyst: float | None = None
    financing_risk: Literal["Low", "Medium", "High", "Critical"] = "Medium"
    likely_raise_before_catalyst: bool = False
    raise_size_hint_usd_m: float | None = None
    dilution_impact_pct: float | None = None
    note: str = ""


class Dossier(BaseModel):
    ticker: str
    company_name: str
    mode: Literal["deep_dive", "quick_screen"] = "deep_dive"
    generated_at: str
    llm_provider: str = "heuristic"
    executive_summary: str
    rr_rating: Literal["Strong R/R", "Moderate R/R", "Asymmetric Spec", "Weak / Wait", "Needs Data"] = "Needs Data"
    multibagger_score: int = Field(default=50, ge=0, le=100)
    next_catalyst: str = "TBD"
    balance_sheet: BalanceSheetAnalysis
    clinical: ClinicalAnalysis
    assumptions: list[Assumption] = Field(default_factory=list)
    if_then_scenarios: list[IfThenScenario] = Field(default_factory=list)
    competitors: list[CompetitorProfile] = Field(default_factory=list)
    deep_intel: list[DeepIntelInsight] = Field(default_factory=list)
    skeptic_risks: list[SkepticRisk] = Field(default_factory=list)
    audit: AuditEvaluation | None = None
    valuation: ValuationModel | None = None
    open_questions: list[str] = Field(default_factory=list)
    jargon_used: list[JargonTerm] = Field(default_factory=list)
    sources: list[SourceLink] = Field(default_factory=list)
    numeric_financials: NumericFinancials | None = None
    competitor_analysis: list[CompetitorAnalysis] = Field(default_factory=list)
    patents: list[PatentInsight] = Field(default_factory=list)
    management: ManagementInsight | None = None
    commercial: CommercialInsight | None = None
    safety: SafetyInsight | None = None
    catalyst_calendar: list[CatalystEvent] = Field(default_factory=list)
    deal_economics: DealEconomics | None = None
    insider_trading: InsiderTrading | None = None
    cash_quality: CashQuality | None = None
    runway_vs_catalyst: RunwayVsCatalyst | None = None


class RunRequest(BaseModel):
    tickers: list[str]
    mode: Literal["deep_dive", "quick_screen"] = "deep_dive"


class FollowUpRequest(BaseModel):
    ticker: str
    question: str
    dossier: Dossier


class FollowUpResponse(BaseModel):
    answer: str
    updated_assumptions: list[str] = Field(default_factory=list)
    follow_up_if_then: list[IfThenScenario] = Field(default_factory=list)
