"""Safety Agent — adverse events, Grade 3+ AEs, safety vs standard of care. Data collector (trials + SEC)."""

from __future__ import annotations

from typing import Any

from backend.agents.base import AgentResult, BaseAgent
from backend.agents.sec_helpers import fetch_recent_filings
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

        safety_versus_soe = (
            f"Review {len(trials)} ClinicalTrials.gov record(s) and {n_filings} SEC filing(s) for "
            f"{company_name} ({ticker}) in {indication or 'the lead indication'}. "
            f"Trials: {trial_text if trial_text != 'No trial records retrieved.' else 'none available'}. "
            "Assess Grade 3+ AE rates, discontinuation rates, serious adverse events, boxed warnings, "
            "liver/cardiotoxicity risk, and safety vs standard of care. "
            "Extract AE tables from the full ClinicalTrials.gov study record or publications; "
            "registry summaries often omit detailed safety. Check the clinical study report and "
            "any safety-related 8-K/10-Q disclosures. Higher toxicity can kill adoption even with better efficacy."
        )

        data = SafetyInsight(
            grade3_ae_rate="TBD — extract Grade 3+ AE table from full study record or publications",
            discontinuation_rate="TBD — discontinuation/dropout rate not in registry summary",
            serious_adverse_events="TBD — serious adverse events not returned by registry summary; review clinical study report",
            black_box_warning=False,
            liver_toxicity_flag=False,
            cardiotoxicity_flag=False,
            safety_versus_soe=safety_versus_soe,
            source_url=source_url,
        )
        return AgentResult(data=data, source="ClinicalTrials.gov + SEC", note=f"{len(trials)} trials, {n_filings} filings")
