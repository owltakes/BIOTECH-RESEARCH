"""Runway Agent — cash runway vs catalyst timing, financing risk."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from backend.agents.base import AgentResult, BaseAgent
from backend.schemas import CatalystEvent, NumericFinancials, RunwayVsCatalyst


class RunwayAgent(BaseAgent[RunwayVsCatalyst]):
    name = "runway"
    category = "financials"

    async def run(
        self,
        financials: NumericFinancials | None = None,
        catalyst_calendar: list[CatalystEvent] | None = None,
        **kwargs: Any,
    ) -> AgentResult[RunwayVsCatalyst]:
        catalyst_calendar = catalyst_calendar or []
        result = RunwayVsCatalyst()

        if not financials or financials.cash_runway_months is None:
            result.financing_risk = "Medium"
            result.note = "No cash runway data available; financing risk assessed as Medium by default."
            return AgentResult(data=result, source="internal", note=result.note)

        result.cash_runway_months = financials.cash_runway_months

        now = datetime.now(timezone.utc)
        next_catalyst_date = None
        next_catalyst = None
        for c in catalyst_calendar:
            if not c.date:
                continue
            try:
                d = datetime.strptime(c.date, "%Y-%m-%d").replace(tzinfo=timezone.utc)
            except ValueError:
                continue
            if d >= now and (next_catalyst_date is None or d < next_catalyst_date):
                next_catalyst_date = d
                next_catalyst = c

        if next_catalyst_date and next_catalyst:
            months_to = (next_catalyst_date - now).days / 30.44
            result.months_to_next_catalyst = round(months_to, 1)
            runway = financials.cash_runway_months or 0.0

            if runway <= 3:
                result.financing_risk = "Critical"
            elif runway <= 6:
                result.financing_risk = "High"
            elif runway <= 12:
                result.financing_risk = "Medium"
            else:
                result.financing_risk = "Low"

            result.likely_raise_before_catalyst = runway < months_to

            if result.likely_raise_before_catalyst:
                gap_months = max(0, months_to - runway + 6)
                burn_per_month = (financials.quarterly_burn_usd_m / 3) if financials.quarterly_burn_usd_m else (10.0 / 3)
                result.raise_size_hint_usd_m = round(gap_months * burn_per_month, 1)
                result.note = (
                    f"Runway ({runway} months) ends before next catalyst "
                    f"({next_catalyst.event_type}: {next_catalyst.description}) in ~{months_to:.1f} months. "
                    "Expect a capital raise before the readout, diluting existing shareholders."
                )
            else:
                result.note = (
                    f"Runway ({runway} months) covers the next catalyst "
                    f"({next_catalyst.event_type}) in ~{months_to:.1f} months with cushion. "
                    "No immediate financing expected."
                )
        else:
            result.financing_risk = "Medium"
            result.note = "No dated catalyst found; runway assessed against operating plan only."

        return AgentResult(data=result, source="internal")
