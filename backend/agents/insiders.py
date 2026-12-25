"""Insiders Agent — insider buying/selling from Form 4 filings. Data collector (SEC)."""

from __future__ import annotations

from typing import Any

from backend.agents.base import AgentResult, BaseAgent
from backend.agents.sec_helpers import fetch_recent_filings
from backend.agents.web_search import web_search
from backend.agents._deep import _web_lines
from backend.schemas import InsiderTrading


class InsidersAgent(BaseAgent[InsiderTrading]):
    name = "insiders"
    category = "governance"

    async def run(
        self,
        company_name: str = "",
        ticker: str = "",
        cik: str | None = None,
        deep: bool = False,
        **kwargs: Any,
    ) -> AgentResult[InsiderTrading]:
        filings = await fetch_recent_filings(cik or "", forms=("4", "DEF 14A"), limit=10)
        n_filings = len(filings)
        filing_text = "\n".join(
            f"- Form 4 filed {f['date']} (accession {f['accession']})" for f in filings
        ) or "No Form 4/DEF 14A filings retrieved."

        # Web search for insider/leadership context (optional)
        web = await web_search(
            f"{company_name} ({ticker}) insider buying selling CEO stock 2026",
            num=5,
        )
        web_text = _web_lines(web, limit=5, snippet=220)

        source_url = (
            f"https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK={cik or ticker}&type=4&dateb=&owner=include&count=40"
            if cik else
            f"https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&company={ticker}&type=4"
        )

        analysis = (
            f"Insider trading analysis for {company_name} ({ticker}) is built from {n_filings} Form 4 / DEF 14A "
            f"filings and web context.\n\n"
            f"Filings: {filing_text}\n\n"
            f"Assess whether insiders are net buyers or net sellers over the last 6 months. Note notable 10b5-1 "
            f"plans, cluster buying, or selling before a readout. Check Form 4 transaction codes (P=purchase, "
            f"S=sale, A=grant, M=exercise) and amounts. Distinguish open-market purchases (P) from grants "
            f"(A) and exercises (M), which are not economically informative the same way. Cluster buying by "
            f"multiple executives is a strong positive signal; a coordinated selling program before a binary "
            f"readout is a caution. Do not infer net buying/selling without actual Form 4 amounts. "
            f"Web context:\n{web_text}"
        )

        data = InsiderTrading(
            notable_buying_signal=False,
            notable_selling_signal=False,
            analysis=analysis,
            source_url=source_url,
        )
        return AgentResult(data=data, source="SEC EDGAR Form 4", note=f"{n_filings} filings reviewed")
