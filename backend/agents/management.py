"""Management Agent — CEO track record, insider trading, governance."""

from __future__ import annotations

from typing import Any

from backend.agents.base import AgentResult, BaseAgent
from backend.schemas import ManagementInsight


class ManagementAgent(BaseAgent[ManagementInsight]):
    name = "management"
    category = "governance"

    async def run(
        self,
        company_name: str = "",
        ticker: str = "",
        deep: bool = False,
        **kwargs: Any,
    ) -> AgentResult[ManagementInsight]:
        data = ManagementInsight(
            ceo_name="TBD — DEF 14A / 10-K cover page",
            ceo_track_record=(
                f"Verify CEO and executive team track record: prior biotech exits, FDA approvals "
                f"on their watch, and capital-raising history. C-suite turnover before a readout is a red flag."
            ),
            key_person_risk="Medium",
            insider_buying_last_6m="TBD — Form 4 filings on SEC EDGAR",
            insider_selling_last_6m="TBD — Form 4 filings on SEC EDGAR",
            governance_flags=[
                "Check related-party transactions in 10-K/DEF 14A.",
                "Verify board independence and audit committee financial expertise.",
                "Check for pledges of founder shares as collateral (margin-call risk).",
            ],
            board_independence="TBD — DEF 14A",
            source_url="https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=" + ticker,
        )
        return AgentResult(data=data, source="SEC EDGAR", note="Manual verification required")
