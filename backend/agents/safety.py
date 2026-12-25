"""Safety Agent — adverse events, Grade 3+ AEs, safety vs standard of care. Data collector (trials + SEC)."""

from __future__ import annotations

from typing import Any

from backend.agents.base import AgentResult, BaseAgent
from backend.agents.sec_helpers import fetch_recent_filings
from backend.agents._deep import _web_lines
from backend.schemas import SafetyInsight, TrialSummary


class SafetyAgent(BaseAgent[SafetyInsight]):
    name = "safety"
    category = "clinical"

    async def run(
        self,
        company_name: str = "",
        ticker: str = "",
        cik: str | None = None,
        indication: str = "",
        trials: list[TrialSummary] | None = None,
        deep: bool = False,
        **kwargs: Any,
    ) -> AgentResult[SafetyInsight]:
        trials = trials or []
        filings = await fetch_recent_filings(cik or "", forms=("8-K", "10-K", "10-Q"), limit=6)
        n_filings = len(filings)
        trial_text = "\n".join(
            f"- {t.nct_id} ({t.phase}, {t.status}): {t.title} | endpoints: {', '.join(t.primary_endpoints[:2]) or 'n/a'}"
            for t in trials[:5]
        ) or "No trial records retrieved."

        source_url = (
            f"https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK={cik or ticker}"
            if cik else
            f"https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&company={ticker}"
        )

        n_grade3 = sum(1 for t in trials if "grade" in (t.study_design or "").lower() or "3+" in (t.study_design or "").lower())
        safety_versus_soe = (
            f"Safety assessment for {company_name} ({ticker}) in {indication or 'the lead indication'} "
            f"is built from {len(trials)} ClinicalTrials.gov record(s) and {n_filings} SEC filing(s).\n\n"
            f"Grade 3+ AE rate, discontinuation rate, serious adverse events, boxed warnings, and "
            f"liver/cardiotoxicity risk: these detailed tables are typically NOT returned by the registry "
            f"summary — extract them from the full ClinicalTrials.gov study record, the clinical study report, "
            f"or publications. Registry summaries often omit or truncate safety. Check any safety-related "
            f"8-K/10-Q disclosures and the medical-conference full data. Higher toxicity can kill adoption "
            f"even with better efficacy, so compare Grade 3+ AE and discontinuation rates against standard "
            f"of care, not just efficacy. Trials that mention Grade 3+ in design: {n_grade3}.\n\n"
            f"Trials:\n{trial_text if trial_text != 'No trial records retrieved.' else 'none available'}"
        )

        data = SafetyInsight(
            grade3_ae_rate="Extract Grade 3+ AE table from full study record or publications — registry summary often omits detail",
            discontinuation_rate="Extract discontinuation/dropout rate from full study record or publications — not in registry summary",
            serious_adverse_events="Extract serious adverse events from full study record, clinical study report, or publications",
            black_box_warning=False,
            liver_toxicity_flag=False,
            cardiotoxicity_flag=False,
            safety_versus_soe=safety_versus_soe,
            source_url=source_url,
        )
        return AgentResult(data=data, source="ClinicalTrials.gov + SEC", note=f"{len(trials)} trials, {n_filings} filings")
