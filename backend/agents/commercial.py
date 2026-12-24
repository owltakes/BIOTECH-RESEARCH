"""Commercial Agent — reimbursement, payer coverage, market access."""

from __future__ import annotations

from typing import Any

from backend.agents.base import AgentResult, BaseAgent
from backend.schemas import CommercialInsight


class CommercialAgent(BaseAgent[CommercialInsight]):
    name = "commercial"
    category = "commercial"

    async def run(
        self,
        company_name: str = "",
        ticker: str = "",
        indication: str = "",
        deep: bool = False,
        **kwargs: Any,
    ) -> AgentResult[CommercialInsight]:
        data = CommercialInsight(
            reimbursement_status="TBD — payer policy & ICD/CPT code verification",
            payer_coverage=(
                f"Check commercial and government (Medicare/Medicaid) coverage policies for {indication}. "
                "Prior authorization requirements and step-therapy rules directly affect peak sales."
            ),
            pricing_strategy=(
                "Verify pricing benchmark vs. incumbent therapies. Orphan drug / rare disease pricing "
                "can support premium; crowded indications face payer pushback."
            ),
            market_access_barriers=(
                "Formulary placement, payer contracts, specialty-pharmacy distribution, and "
                "patient-assistance programs determine real-world uptake."
            ),
            commercial_readiness="Pre-commercial",
            peak_sales_estimate_usd_m=None,
            source_url="",
        )
        return AgentResult(data=data, source="internal", note="Manual verification required")
