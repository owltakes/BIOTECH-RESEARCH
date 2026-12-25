"""Valuation Agent — rNPV, sensitivity analysis, residual value, bull/base/bear scenarios."""

from __future__ import annotations

from typing import Any

from backend.agents.base import AgentResult, BaseAgent
from backend.agents.web_search import web_search
from backend.models.pos import get_pos_by_phase
from backend.schemas import NumericFinancials, ValuationModel
from backend.scenarios import compute_valuation_scenarios


class ValuationAgent(BaseAgent[ValuationModel]):
    name = "valuation"
    category = "valuation"

    async def run(
        self,
        company_name: str = "",
        financials: NumericFinancials | None = None,
        indication: str = "",
        therapeutic_area: str = "General / Specialty",
        phase: str = "",
        **kwargs: Any,
    ) -> AgentResult[ValuationModel]:
        cash = financials.cash_usd_m if financials and financials.cash_usd_m is not None else 150.0
        debt = financials.total_debt_usd_m if financials and financials.total_debt_usd_m is not None else 25.0
        shares = financials.basic_shares_m if financials and financials.basic_shares_m is not None else 50.0

        pos_pct = get_pos_by_phase(phase, therapeutic_area)

        # Web context for TAM / share / multiple calibration (optional)
        web = await web_search(
            f"{indication or 'biotech'} market size TAM peak sales comparable biotech valuation peak sales multiple 2026",
            num=5,
        )
        web_text = "\n".join(
            f"- {w['title']} — {(w.get('snippet', '') or '')[:220]} ({w.get('link', '')})" for w in web
        ) or "No web results (search not configured)."

        vm = ValuationModel(
            tam_usd_m=2000.0,
            market_share_pct=15.0,
            peak_sales_multiple=4.0,
            pos_pct=pos_pct,
            pos_base_rate_note=(
                f"PoS {pos_pct}% = industry base rate for {phase or 'unknown'} phase "
                f"in {therapeutic_area} (P1 ~7.9%, P2 ~15.1%, P3 ~52.4%, adjusted by therapeutic area)."
            ),
            discount_factor=0.75,
            cash_usd_m=cash,
            debt_usd_m=debt,
            fully_diluted_shares_m=shares,
            rationale=(
                f"Editable rNPV and multiples valuation model for {company_name}. Cash/debt/share counts "
                f"{'were pulled from the latest SEC 10-Q/10-K XBRL.' if financials else 'are defaults; override with exact 10-Q/10-K figures.'} "
                f"Phase '{phase or 'unknown'}' in '{therapeutic_area}' implies a base PoS of {pos_pct}%. "
                f"Calibrate TAM, peak share, and peak-sales multiple to the indication and comparable comps; "
                f"the editable defaults are a starting point, not a forecast. Web market context:\n{web_text}"
            ),
            line_explanations=[
                "Peak Sales = TAM × Market Share (%). Estimates annual revenue if the drug succeeds and reaches commercial maturity.",
                "Unadjusted Drug Value = Peak Sales × EV/Peak Sales Multiple. Biotech buyouts/peers commonly trade at 3x–6x peak sales.",
                "Risk-Adjusted Drug Value (rNPV) = Unadjusted Drug Value × PoS (%) × Discount Factor. Reflects clinical failure probability and time value of money.",
                "Net Cash = Cash & Marketable Securities − Total Debt. Value cushion or drag independent of the drug.",
                "Implied Equity Value = rNPV + Cash − Debt, divided by Fully Diluted Shares to produce Implied Fair Share Price.",
            ],
        )
        return _with_scenarios(vm, cash, debt, shares)


def _with_scenarios(vm: ValuationModel, cash: float, debt: float, shares: float) -> AgentResult[ValuationModel]:
    """Add residual value, sensitivity ranges, and bull/base/bear case scenarios."""
    net_cash = cash - debt
    vm.residual_value_on_failure_usd_m = round(net_cash, 1)

    vm.sensitivity = {
        "pos_low_pct": round(max(0.0, vm.pos_pct - 15.0), 1),
        "pos_high_pct": round(min(100.0, vm.pos_pct + 15.0), 1),
        "multiple_low": round(max(1.0, vm.peak_sales_multiple - 1.0), 1),
        "multiple_high": round(vm.peak_sales_multiple + 1.0, 1),
        "discount_low": round(max(0.5, vm.discount_factor - 0.15), 2),
        "discount_high": round(min(1.0, vm.discount_factor + 0.15), 2),
    }

    scenarios = compute_valuation_scenarios(
        tam_usd_m=vm.tam_usd_m,
        market_share_pct=vm.market_share_pct,
        peak_sales_multiple=vm.peak_sales_multiple,
        pos_pct=vm.pos_pct,
        discount_factor=vm.discount_factor,
        cash_usd_m=cash,
        debt_usd_m=debt,
        fully_diluted_shares_m=shares,
    )
    vm.bull_case = scenarios["bull_case"]
    vm.base_case = scenarios["base_case"]
    vm.bear_case = scenarios["bear_case"]

    return AgentResult(data=vm, source="internal")
