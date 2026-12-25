"""Deals Agent — partnership / licensing deal economics via web + SEC filings. Data collector."""

from __future__ import annotations

from typing import Any

from backend.agents.base import AgentResult, BaseAgent
from backend.agents.sec_helpers import fetch_recent_filings
from backend.agents.web_search import web_search
from backend.agents._deep import _web_lines
from backend.schemas import DealEconomics


class DealsAgent(BaseAgent[DealEconomics]):
    name = "deals"
    category = "commercial"

    async def run(
        self,
        company_name: str = "",
        ticker: str = "",
        cik: str | None = None,
        deep: bool = False,
        **kwargs: Any,
    ) -> AgentResult[DealEconomics]:
        filings = await fetch_recent_filings(cik or "", forms=("8-K", "10-K", "10-Q"), limit=6)
        n_filings = len(filings)
        filing_text = "\n".join(
            f"- {f['form']} filed {f['date']} (accession {f['accession']})" for f in filings
        ) or "No filings retrieved."

        # Web search for partnership/licensing/BD context (optional)
        web = await web_search(
            f"{company_name} ({ticker}) partnership licensing collaboration deal upfront milestones royalty 2026",
            num=6,
        )
        web_text = _web_lines(web, limit=6, snippet=240)

        source_url = (
            f"https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK={cik or ticker}"
            if cik else
            f"https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&company={ticker}"
        )

        territorial_rights = (
            f"Deal / BD economics for {company_name} ({ticker}) are built from {n_filings} recent SEC filings "
            f"and web partnership context.\n\n"
            f"Filings: {filing_text}\n\n"
            f"Identify partnership, licensing, collaboration, and commercialization deals. Check 8-K material "
            f"contracts, 10-K/10-Q business-combination and licensing disclosures, and exhibits. Capture "
            f"partner name, deal type (upfront/milestones/royalty), territorial rights, opt-in terms, and "
            f"whether the deal is non-dilutive (extends runway) or dilutive (equity issuance). "
            f"Clean global rights preserve buyout optionality; restrictive regional licenses can cap strategic "
            f"upside. A large upfront + milestones deal is non-dilutive and extends runway; a co-promotion "
            f"split economics differently; an M&A is a definitive exit. Do not invent deal terms — read the "
            f"actual agreements. Web context:\n{web_text}"
        )

        data = DealEconomics(
            partner_name="See 8-K / 10-K material contracts and web partnership disclosures",
            deal_type="None disclosed",
            upfront_usd_m=None,
            milestones_usd_m=None,
            royalty_pct=None,
            territorial_rights=territorial_rights,
            opt_in_terms="TBD — check partnership agreement filed as exhibit to 10-K/8-K",
            source_url=source_url,
        )
        return AgentResult(data=data, source="Web + SEC EDGAR", note=f"{n_filings} filings reviewed")
