"""Catalyst Agent — forward-looking catalyst calendar."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from backend.agents.base import AgentResult, BaseAgent
from backend.schemas import CatalystEvent, TrialSummary


class CatalystAgent(BaseAgent[list[CatalystEvent]]):
    name = "catalyst"
    category = "catalysts"

    async def run(
        self,
        ticker: str = "",
        company_name: str = "",
        trials: list[TrialSummary] | None = None,
        indication: str = "",
        **kwargs: Any,
    ) -> AgentResult[list[CatalystEvent]]:
        trials = trials or []
        now = datetime.now(timezone.utc)
        catalysts: list[CatalystEvent] = []

        for t in trials:
            if t.completion_date:
                try:
                    comp_date = datetime.strptime(t.completion_date, "%Y-%m-%d").replace(tzinfo=timezone.utc)
                except ValueError:
                    continue
                if comp_date >= now:
                    catalysts.append(
                        CatalystEvent(
                            date=t.completion_date,
                            event_type="Primary Readout",
                            description=f"{t.nct_id} — {t.title} primary endpoint readout ({t.phase})",
                            importance="High",
                            source_url=t.url,
                        )
                    )

        catalysts.append(
            CatalystEvent(
                date="Next quarterly earnings",
                event_type="Earnings",
                description=f"{company_name} ({ticker}) — quarterly cash runway, enrollment updates, guidance shifts; date set by IR calendar",
                importance="Medium",
                source_url="",
            )
        )
        catalysts.append(
            CatalystEvent(
                date="Annual stockholder meeting",
                event_type="Earnings",
                description=f"{company_name} — governance, executive compensation, say-on-pay, potential equity plan changes; date set by proxy/DEF 14A",
                importance="Low",
                source_url="",
            )
        )

        catalysts.sort(key=lambda c: c.date or "9999-12-31")
        return AgentResult(data=catalysts[:10], source="ClinicalTrials.gov + internal")
