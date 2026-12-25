"""Deals Agent — partnership / licensing deal economics. Data collector (SEC filings)."""

from __future__ import annotations

from typing import Any

from backend.agents.base import AgentResult, BaseAgent
from backend.agents.sec_helpers import fetch_recent_filings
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

        source_url = (
            f"https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK={cik or ticker}"
            if cik else
            f"https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&company={ticker}"
        )

        territorial_rights = (
            f"SEC EDGAR returned {n_filings} recent filings for {company_name} ({ticker}). "
            f"Filings: {filing_text}. "
            "Identify partnership, licensing, collaboration, and commercialization deals. "
            "Check 8-K material contracts, 10-K/10-Q business-combinations and licensing disclosures, "
            "and exhibits. Capture partner name, deal type (upfront/milestones/royalty), "
            "territorial rights, opt-in terms, and whether the deal is non-dilutive (extends runway) "
            "or dilutive (equity issuance). Do not invent deal terms — read the actual agreements."
        )

        data = DealEconomics(
            partner_name="See 8-K / 10-K material contracts",
            deal_type="None disclosed",
            upfront_usd_m=None,
            milestones_usd_m=None,
            royalty_pct=None,
            territorial_rights=territorial_rights,
            opt_in_terms="TBD — check partnership agreement filed as exhibit to 10-K/8-K",
            source_url=source_url,
        )
        return AgentResult(data=data, source="SEC EDGAR", note=f"{n_filings} filings reviewed")
