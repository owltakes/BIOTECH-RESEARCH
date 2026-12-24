"""Deals Agent — partnership / licensing deal economics."""

from __future__ import annotations

from typing import Any

from backend.agents.base import AgentResult, BaseAgent
from backend.schemas import DealEconomics


class DealsAgent(BaseAgent[DealEconomics]):
    name = "deals"
    category = "commercial"

    async def run(
        self,
        company_name: str = "",
        ticker: str = "",
        deep: bool = False,
        **kwargs: Any,
    ) -> AgentResult[DealEconomics]:
        data = DealEconomics(
            partner_name="TBD — check 8-K / 10-K material contracts and licensing disclosures",
            deal_type="None disclosed",
            upfront_usd_m=None,
            milestones_usd_m=None,
            royalty_pct=None,
            territorial_rights=(
                "Verify: upfront cash, development milestones, sales milestones, royalty rates, "
                "opt-in rights, and geographic scope. Non-dilutive deal economics extend runway without equity issuance."
            ),
            opt_in_terms="TBD — check partnership agreement filed as exhibit to 10-K/8-K",
            source_url="https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=" + ticker,
        )
        return AgentResult(data=data, source="SEC EDGAR", note="Manual verification required")
