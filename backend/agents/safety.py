"""Safety Agent — adverse events, Grade 3+ AEs, safety vs standard of care."""

from __future__ import annotations

from typing import Any

from backend.agents.base import AgentResult, BaseAgent
from backend.schemas import SafetyInsight


class SafetyAgent(BaseAgent[SafetyInsight]):
    name = "safety"
    category = "clinical"

    async def run(
        self,
        company_name: str = "",
        ticker: str = "",
        indication: str = "",
        trials: list | None = None,
        deep: bool = False,
        **kwargs: Any,
    ) -> AgentResult[SafetyInsight]:
        trials = trials or []
        grade3_ae_rate = ""
        serious_ae = ""

        if trials:
            grade3_ae_rate = "TBD — extract Grade 3+ AE table from ClinicalTrials.gov full study record or publications"
            serious_ae = "TBD — serious adverse events not returned by registry summary; review clinical study report"

        data = SafetyInsight(
            grade3_ae_rate=grade3_ae_rate,
            discontinuation_rate="TBD — discontinuation/dropout rate not in registry summary",
            serious_adverse_events=serious_ae,
            black_box_warning=False,
            liver_toxicity_flag=False,
            cardiotoxicity_flag=False,
            safety_versus_soe=(
                "Compare Grade 3+ AE rate, discontinuations, and serious AEs against standard-of-care "
                "comparator in the same indication. Higher toxicity can kill adoption even with better efficacy."
            ),
            source_url="",
        )
        return AgentResult(data=data, source="ClinicalTrials.gov", note="Manual verification required")
