"""Insiders Agent — insider buying/selling from Form 4 filings."""

from __future__ import annotations

from typing import Any

from backend.agents.base import AgentResult, BaseAgent
from backend.schemas import InsiderTrading


class InsidersAgent(BaseAgent[InsiderTrading]):
    name = "insiders"
    category = "governance"

    async def run(
        self,
        company_name: str = "",
        ticker: str = "",
        deep: bool = False,
        **kwargs: Any,
    ) -> AgentResult[InsiderTrading]:
        data = InsiderTrading(
            ceo_buying_last_6m_usd=None,
            insider_buying_last_6m_usd=None,
            insider_selling_last_6m_usd=None,
            insider_ownership_pct=None,
            notable_buying_signal=False,
            notable_selling_signal=False,
            source_url=(
                "https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK="
                + ticker + "&type=4&dateb=&owner=include&count=40"
            ),
        )
        return AgentResult(data=data, source="SEC EDGAR Form 4", note="Manual verification required")
