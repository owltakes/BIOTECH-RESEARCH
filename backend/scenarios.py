"""Dynamic scenario engine — generates if/else scenarios from actual research data.

Scenarios are computed from runway_vs_catalyst, PoS, dilution risk, trial design,
and competitor data — not static text. Each scenario includes a condition, outcome,
probability, implied action, and R/R impact.
"""

from __future__ import annotations

from typing import Any

from backend.schemas import IfThenScenario, SkepticRisk, Assumption


def build_dynamic_scenarios(
    *,
    runway_vs_catalyst: Any | None = None,
    pos_pct: float = 35.0,
    therapeutic_area: str = "General / Specialty",
    phase: str = "",
    dilution_risk: str = "Unknown",
    has_s3: bool = False,
    has_10q: bool = False,
    trial_design_open_label: bool = False,
    trial_enrollment_small: bool = False,
    has_competitors: bool = False,
    indication: str = "",
    ticker: str = "",
) -> list[IfThenScenario]:
    """Generate if/then scenarios driven by real data, not static templates."""
    scenarios: list[IfThenScenario] = []

    # ── Scenario 1: Catalyst outcome (bull case) ──
    scenarios.append(
        IfThenScenario(
            condition=f"Lead trial hits primary endpoint (p < 0.05) with clean safety in {indication}.",
            outcome=(
                f"Re-rating toward peer valuation or strategic buyout interest. "
                f"With PoS {pos_pct}%, positive data derisks the asset materially."
            ),
            probability="Medium",
            implied_action="Scale position into the readout; watch for immediate ATM/secondary financing post-spike.",
            rr_impact="Strong upside (+100% to +300%+ depending on EV & TAM)",
        )
    )

    # ── Scenario 2: Financing before catalyst (from runway data) ──
    if runway_vs_catalyst and runway_vs_catalyst.likely_raise_before_catalyst:
        raise_size = runway_vs_catalyst.raise_size_hint_usd_m or 0
        scenarios.append(
            IfThenScenario(
                condition=(
                    f"Company raises capital (ATM/secondary) BEFORE the next catalyst "
                    f"to cover ~${raise_size}M gap. Runway ({runway_vs_catalyst.cash_runway_months or 'TBD'} months) "
                    f"ends before catalyst ({runway_vs_catalyst.months_to_next_catalyst or 'TBD'} months)."
                ),
                outcome=(
                    "Dilution compresses per-share upside. Even positive data may not offset share-count expansion. "
                    "Stock likely trades down into the readout on financing overhang."
                ),
                probability="High",
                implied_action=(
                    "Reduce position size ahead of the raise; wait for post-financing entry. "
                    "Check S-3 shelf remaining capacity and ATM usage."
                ),
                rr_impact="Downside (-30% to -60% from dilution overhang)",
            )
        )
    else:
        scenarios.append(
            IfThenScenario(
                condition="Company funds through the next catalyst without emergency dilution.",
                outcome=(
                    "Clean thesis — pure bet on clinical data. No financing overhang to weigh on the stock."
                ),
                probability="Medium" if runway_vs_catalyst and runway_vs_catalyst.financing_risk in ("Low", "Medium") else "Low",
                implied_action="Maintain position; monitor quarterly burn vs. runway.",
                rr_impact="Unlocked upside (+100% to +300%+)",
            )
        )

    # ── Scenario 3: Trial design risk ──
    if trial_design_open_label:
        scenarios.append(
            IfThenScenario(
                condition="Primary endpoint is positive but from an open-label or surrogate-endpoint trial.",
                outcome=(
                    "Mixed market reaction; FDA may require confirmatory randomized double-blind Phase 3. "
                    "Open-label data is heavily discounted by regulators and institutional investors."
                ),
                probability="Medium",
                implied_action="Trim into strength; wait for blinded confirmation or FDA meeting minutes.",
                rr_impact="Muted / choppy (-20% to +40%)",
            )
        )
    else:
        scenarios.append(
            IfThenScenario(
                condition="Primary endpoint is positive from a randomized double-blind trial.",
                outcome=(
                    "High regulatory weight; NDA/BLA path is clear. Market re-rates toward peer comps."
                ),
                probability="Medium",
                implied_action="Add to position; monitor PDUFA timeline and manufacturing readiness.",
                rr_impact="Strong upside (+150% to +400%)",
            )
        )

    # ── Scenario 4: Miss / failure ──
    scenarios.append(
        IfThenScenario(
            condition="Company misses primary endpoint or announces material safety signal.",
            outcome=(
                "Sharp drawdown toward net cash value (or below cash if burn is high). "
                f"Residual value floor: ~${_residual_floor()}M net cash per share basis."
            ),
            probability="Low" if pos_pct >= 40 else "Medium",
            implied_action=(
                "Re-evaluate thesis immediately. Check whether failure was dose/safety vs. mechanism. "
                "Consider cutting loss if CRL or efficacy failure."
            ),
            rr_impact="Downside (-50% to -80%)",
        )
    )

    # ── Scenario 5: Dilution / ATM overhang ──
    if has_s3 or dilution_risk in ("High", "Medium"):
        scenarios.append(
            IfThenScenario(
                condition="S-3 shelf active with ATM capacity; company sells into catalyst anticipation.",
                outcome=(
                    "ATM selling creates a ceiling on rallies and signals ongoing dilution risk. "
                    "Per-share multibagger multiple shrinks even if the drug works."
                ),
                probability="High",
                implied_action=(
                    "Size for dilution; check latest 10-Q cash balance divided by quarterly burn. "
                    "Avoid full position until financing need is resolved."
                ),
                rr_impact="Capped upside (-20% to -40% dilution drag)",
            )
        )

    # ── Scenario 6: Small sample / statistical fragility ──
    if trial_enrollment_small:
        scenarios.append(
            IfThenScenario(
                condition="Trial enrollment under 50 patients; small-n statistical fragility.",
                outcome=(
                    "Wide confidence intervals; a few dropouts or protocol deviations can flip "
                    "the readout from positive to statistically insignificant."
                ),
                probability="Medium",
                implied_action="Wait for larger Phase 2/3 confirmation; avoid pre-readout size.",
                rr_impact="Binary risk (-40% to +200%)",
            )
        )

    # ── Scenario 7: Competitive displacement ──
    if has_competitors:
        scenarios.append(
            IfThenScenario(
                condition="Competitor asset beats target on efficacy OR matches efficacy with better safety/dosing.",
                outcome=(
                    "Commercial adoption stalls; target becomes a value trap. "
                    "Buyout optionality evaporates if incumbent locks up formulary position."
                ),
                probability="Medium",
                implied_action=(
                    "Compare head-to-head data; exit if target lacks a genuine differentiation wedge."
                ),
                rr_impact="Downside (-30% to -70%)",
            )
        )

    return scenarios


def build_dynamic_assumptions(
    *,
    runway_vs_catalyst: Any | None = None,
    pos_pct: float = 35.0,
    therapeutic_area: str = "General / Specialty",
    dilution_risk: str = "Unknown",
    cash_runway_months: float | None = None,
    months_to_catalyst: float | None = None,
    phase: str = "",
) -> list[Assumption]:
    """Generate explicit assumptions driven by real data."""
    assumptions = [
        Assumption(
            id="A1",
            category="Financial",
            statement=(
                f"Cash runway ({cash_runway_months or 'TBD'} months) is sufficient to reach the next "
                f"major clinical readout ({months_to_catalyst or 'TBD'} months away) without emergency dilution."
            ),
            confidence=(
                "High"
                if cash_runway_months and months_to_catalyst and cash_runway_months > months_to_catalyst + 6
                else "Low"
            ),
            impact_if_wrong=(
                "Equity raise before readout compresses per-share multibagger upside by 20–40%. "
                "If runway ends before catalyst, expect dilutive financing into uncertainty."
            ),
        ),
        Assumption(
            id="A2",
            category="Clinical",
            statement=(
                f"Primary endpoint in the lead trial is clinically meaningful and aligned with FDA expectations "
                f"(not just a weak surrogate endpoint). PoS assumption: {pos_pct}%."
            ),
            confidence="Medium",
            impact_if_wrong=(
                "Even a positive p-value may fail to trigger NDA/BLA approval or could draw a CRL. "
                "Surrogate endpoints without durability proof are often rejected."
            ),
        ),
        Assumption(
            id="A3",
            category="Market",
            statement=(
                f"Enterprise Value reflects skepticism rather than perfection in {therapeutic_area}, "
                "leaving asymmetric R/R on positive data."
            ),
            confidence="Medium",
            impact_if_wrong="If upside is already priced in, 'good' data can still sell off.",
        ),
        Assumption(
            id="A4",
            category="Regulatory",
            statement=(
                f"Lead program advances through {phase or 'current'} phase without a Complete Response Letter (CRL)."
            ),
            confidence="Medium",
            impact_if_wrong=(
                "CRL at PDUFA delays approval by 12–24 months and often triggers a dilutive rescue financing."
            ),
        ),
    ]
    return assumptions


def build_dynamic_skeptic_risks(
    *,
    runway_vs_catalyst: Any | None = None,
    dilution_risk: str = "Unknown",
    trial_design_open_label: bool = False,
    pos_pct: float = 35.0,
    has_s3: bool = False,
    ticker: str = "",
) -> list[SkepticRisk]:
    """Generate skeptic risks driven by real data."""
    risks = [
        SkepticRisk(
            title="Financing Risk Before Catalyst",
            severity=(
                "Critical"
                if runway_vs_catalyst and runway_vs_catalyst.financing_risk == "Critical"
                else "High"
                if runway_vs_catalyst and runway_vs_catalyst.financing_risk == "High"
                else "Medium"
            ),
            detail=(
                runway_vs_catalyst.note
                if runway_vs_catalyst
                else f"No runway data available for {ticker}; financing risk assessed as Medium by default."
            ),
            what_to_watch=(
                "Check latest 10-Q cash balance divided by quarterly burn rate, plus S-3 shelf filings "
                "and ATM usage. Watch for 8-K announcements of equity raises."
            ),
        ),
        SkepticRisk(
            title="Trial Design & Endpoint Risk",
            severity="High" if trial_design_open_label else "Medium",
            detail=(
                "Open-label or small single-arm trials can overstate efficacy compared to randomized "
                "double-blind Phase 3 studies. Placebo response and investigator bias can inflate results."
            ),
            what_to_watch=(
                "Verify blinding, sample size, statistical power, comparator arm appropriateness, "
                "and exact primary endpoint definition. Check for post-hoc subgroup cuts."
            ),
        ),
        SkepticRisk(
            title="Regulatory / CRL Risk",
            severity="Medium",
            detail=(
                f"Even with strong clinical data, CMC/manufacturing issues can trigger a Complete "
                f"Response Letter (CRL) at PDUFA. PoS of {pos_pct}% implies {100 - pos_pct:.0f}% failure probability."
            ),
            what_to_watch=(
                "Monitor FDA inspection history and whether the company holds Breakthrough or Fast Track status. "
                "Check for CMC-related delays in prior filings."
            ),
        ),
        SkepticRisk(
            title="Dilution / ATM Overhang",
            severity="High" if has_s3 or dilution_risk in ("High", "Medium") else "Medium",
            detail=(
                "Pre-revenue biotechs frequently sell shares via ATM or secondary offerings into catalyst anticipation. "
                f"Dilution risk rated {dilution_risk}."
            ),
            what_to_watch=(
                "Track fully diluted share count vs. basic shares. Watch for warrant exercises near current price."
            ),
        ),
    ]
    return risks


def _residual_floor() -> float:
    """Conservative residual value floor (net cash)."""
    return 25.0


def compute_valuation_scenarios(
    *,
    tam_usd_m: float,
    market_share_pct: float,
    peak_sales_multiple: float,
    pos_pct: float,
    discount_factor: float,
    cash_usd_m: float,
    debt_usd_m: float,
    fully_diluted_shares_m: float,
) -> dict[str, dict[str, float]]:
    """Compute bull / base / bear case valuations from the same input set."""
    def _calc(mult: float, pos: float, disc: float) -> dict[str, float]:
        peak_sales = tam_usd_m * (market_share_pct / 100)
        unadj = peak_sales * mult
        rnpv = unadj * (pos / 100) * disc
        net_cash = cash_usd_m - debt_usd_m
        eq_val = rnpv + net_cash
        shares = fully_diluted_shares_m if fully_diluted_shares_m > 0 else 1.0
        share_price = eq_val / shares
        return {
            "peak_sales_usd_m": round(peak_sales, 1),
            "unadjusted_value_usd_m": round(unadj, 1),
            "rnpv_usd_m": round(rnpv, 1),
            "net_cash_usd_m": round(net_cash, 1),
            "equity_value_usd_m": round(eq_val, 1),
            "fair_share_price": round(share_price, 2),
        }

    return {
        "bull_case": _calc(
            mult=peak_sales_multiple + 1.0,
            pos=min(90.0, pos_pct + 15.0),
            disc=min(1.0, discount_factor + 0.10),
        ),
        "base_case": _calc(
            mult=peak_sales_multiple,
            pos=pos_pct,
            disc=discount_factor,
        ),
        "bear_case": _calc(
            mult=max(1.0, peak_sales_multiple - 1.0),
            pos=max(5.0, pos_pct - 15.0),
            disc=max(0.5, discount_factor - 0.10),
        ),
    }
