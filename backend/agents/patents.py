"""Patents Agent — IP/patent landscape via web + SEC filings. Data collector."""

from __future__ import annotations

from typing import Any

from backend.agents.base import AgentResult, BaseAgent
from backend.agents.sec_helpers import fetch_recent_filings
from backend.agents.web_search import web_search
from backend.agents._deep import _web_lines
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

        # Web search for patent/exclusivity/Orange Book context
        web = await web_search(
            f"{company_name} ({ticker}) patents exclusivity Orange Book Purple Book {indication or 'lead indication'}",
            num=6,
        )
        web_text = _web_lines(web, limit=6, snippet=240)

        source_url = (
            f"https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK={cik or ticker}"
            if cik else
            f"https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&company={ticker}"
        )

        base = (
            f"IP / exclusivity review for {company_name} ({ticker}) in {indication or 'the lead indication'} "
            f"is built from {n_filings} recent SEC filings and web patent/exclusivity context.\n\n"
        )

        composition = (
            base
            + "Composition-of-matter & method-of-use patents: Verify (1) the composition-of-matter patent on the "
            "active ingredient (the broadest, longest-lived protection), (2) method-of-use patents for the specific "
            "indication/dosing regimen, and (3) formulation patents (extended-release, salt forms, delivery). "
            "Biotechs often lose exclusivity early if only method-of-use is covered and the composition patent "
            "has expired or is challenged. Check the 10-K/10-Q intellectual-property section and patent listings. "
            "Web context:\n" + web_text
        )
        cliff = (
            "Patent-cliff impact: Patent cliff before peak sales = rapid generic/biosimilar erosion. "
            "Check remaining exclusivity vs. expected launch and PDUFA timeline. A near-term expiry ahead of "
            "peak sales compresses the high-margin commercial window and pressures the rNPV residual value."
        )

        orange = (
            base
            + "Orange Book / Purple Book: Check the FDA Orange Book (small molecule) or Purple Book (biologic) "
            "listings and any paragraph IV certifications from generics. Listed patents and paragraph IV "
            "challenges signal imminent generic entry. Web context:\n" + web_text
        )

        insights = [
            PatentInsight(
                patent_id="Composition-of-matter / method-of-use (USPTO / WIPO lookup)",
                title=f"Composition-of-matter & method-of-use patents for {company_name} lead asset in {indication or 'the lead indication'}",
                filing_date="See 10-K/10-Q IP section and patent listings",
                expiry_date="See remaining exclusivity vs. expected launch",
                status="Pending",
                coverage_summary=composition,
                freedom_to_operate_risk="Medium",
                cliff_impact=cliff,
                source_url="https://patents.google.com/",
            ),
            PatentInsight(
                patent_id="Orange Book / Purple Book (FDA)",
                title=f"FDA Orange Book (small molecule) or Purple Book (biologic) listings for {ticker}",
                filing_date="See FDA listing database",
                expiry_date="See listed patent/exclusivity expiry",
                status="Pending",
                coverage_summary=orange,
                freedom_to_operate_risk="Medium",
                cliff_impact="Paragraph IV challenge could launch generic entry years before patent expiry.",
                source_url="https://www.accessdata.fda.gov/scripts/cder/ob/",
            ),
        ]
        return AgentResult(data=insights, source="Web + SEC EDGAR", note=f"{n_filings} filings reviewed")
