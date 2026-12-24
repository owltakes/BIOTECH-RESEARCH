"""Patents Agent — IP/patent landscape verification items."""

from __future__ import annotations

from typing import Any

from backend.agents.base import AgentResult, BaseAgent
from backend.schemas import PatentInsight


class PatentsAgent(BaseAgent[list[PatentInsight]]):
    name = "patents"
    category = "ip"

    async def run(
        self,
        company_name: str = "",
        ticker: str = "",
        indication: str = "",
        deep: bool = False,
        **kwargs: Any,
    ) -> AgentResult[list[PatentInsight]]:
        insights = [
            PatentInsight(
                patent_id="TBD — USPTO / WIPO lookup",
                title=f"Composition-of-Matter & Method-of-Use patents for {company_name} lead asset in {indication}",
                filing_date="TBD",
                expiry_date="TBD",
                status="Pending",
                coverage_summary=(
                    "Verify: (1) composition-of-matter patent on the active ingredient, "
                    "(2) method-of-use patents for the specific indication/dosing regimen, "
                    "(3) formulation patents (extended-release, salt forms, delivery). "
                    "Biotechs often lose exclusivity early if only method-of-use is covered."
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
                    "Check listed patents in the FDA Orange Book / Purple Book. "
                    "Paragraph IV certifications from generics signal imminent patent challenges."
                ),
                freedom_to_operate_risk="Medium",
                cliff_impact=("Paragraph IV challenge could launch generic entry years before patent expiry."),
                source_url="https://www.accessdata.fda.gov/scripts/cder/ob/",
            ),
        ]
        return AgentResult(data=insights, source="USPTO / FDA Orange Book", note="Manual verification required")
