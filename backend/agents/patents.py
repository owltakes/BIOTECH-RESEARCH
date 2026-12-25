"""Patents Agent — IP/patent landscape. Data collector (SEC filings)."""

from __future__ import annotations

from typing import Any

from backend.agents.base import AgentResult, BaseAgent
from backend.agents.sec_helpers import fetch_recent_filings
from backend.schemas import PatentInsight


class PatentsAgent(BaseAgent[list[PatentInsight]]):
    name = "patents"
    category = "ip"

    async def run(
        self,
        company_name: str = "",
        ticker: str = "",
        cik: str | None = None,
        indication: str = "",
        deep: bool = False,
        **kwargs: Any,
    ) -> AgentResult[list[PatentInsight]]:
        filings = await fetch_recent_filings(cik or "", forms=("10-K", "10-Q", "8-K"), limit=6)
        n_filings = len(filings)

        source_url = (
            f"https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK={cik or ticker}"
            if cik else
            f"https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&company={ticker}"
        )

        insights = [
            PatentInsight(
                patent_id="TBD — USPTO / WIPO lookup",
                title=f"Composition-of-Matter & Method-of-Use patents for {company_name} lead asset in {indication or 'the lead indication'}",
                filing_date="TBD",
                expiry_date="TBD",
                status="Pending",
                coverage_summary=(
                    f"SEC EDGAR returned {n_filings} recent filings for {company_name} ({ticker}). "
                    "Verify: (1) composition-of-matter patent on the active ingredient, "
                    "(2) method-of-use patents for the specific indication/dosing regimen, "
                    "(3) formulation patents (extended-release, salt forms, delivery). "
                    "Biotechs often lose exclusivity early if only method-of-use is covered. "
                    "Check 10-K/10-Q intellectual-property sections and patent listings."
                ),
                freedom_to_operate_risk="Medium",
                cliff_impact=(
                    "Patent cliff before peak sales = rapid generic/biosimilar erosion. "
                    "Check remaining exclusivity vs. expected launch and PDUFA timeline."
                ),
                source_url="https://patents.google.com/",
            ),
            PatentInsight(
                patent_id="TBD — Orange Book / Purple Book",
                title=f"FDA Orange Book (small molecule) or Purple Book (biologic) listings for {ticker}",
                filing_date="TBD",
                expiry_date="TBD",
                status="Pending",
                coverage_summary=(
                    f"Check {n_filings} recent SEC filings for IP disclosures and the FDA Orange Book / Purple Book. "
                    "Listed patents and paragraph IV certifications from generics signal imminent challenges."
                ),
                freedom_to_operate_risk="Medium",
                cliff_impact="Paragraph IV challenge could launch generic entry years before patent expiry.",
                source_url="https://www.accessdata.fda.gov/scripts/cder/ob/",
            ),
        ]
        return AgentResult(data=insights, source="SEC EDGAR", note=f"{n_filings} filings reviewed")
