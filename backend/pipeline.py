"""Research pipeline — orchestrates all specialist agents into a biotech equity research dossier."""

from __future__ import annotations

import asyncio
import json
import os
from datetime import datetime, timezone
from typing import Any

import httpx

from backend.agents import (
    BalanceSheetAgent,
    ClinicalAgent,
    CompetitorAgent,
    DeepIntelAgent,
    DealsAgent,
    FinancialsAgent,
    InsidersAgent,
    ManagementAgent,
    PatentsAgent,
    CommercialAgent,
    SafetyAgent,
    CatalystAgent,
    RunwayAgent,
    ValuationAgent,
)
from backend.llm import call_llm_json
from backend.scenarios import (
    build_dynamic_assumptions,
    build_dynamic_scenarios,
    build_dynamic_skeptic_risks,
)
from backend.schemas import (
    Assumption,
    AuditEvaluation,
    CompetitorProfile,
    DeepIntelInsight,
    Dossier,
    FollowUpResponse,
    IfThenScenario,
    SkepticRisk,
    SourceLink,
    CashQuality,
)
from backend.utils import with_playbook, detect_jargon


class ResearchPipeline:
    """Orchestrates SEC + ClinicalTrials connectors and all specialist agents."""

    def __init__(self) -> None:
        self.balance_sheet = BalanceSheetAgent()
        self.clinical = ClinicalAgent()
        self.financials = FinancialsAgent()
        self.cash_quality = FinancialsAgent()  # reuses XBRL fetch for cash quality
        self.competitors = CompetitorAgent()
        self.patents = PatentsAgent()
        self.management = ManagementAgent()
        self.commercial = CommercialAgent()
        self.safety = SafetyAgent()
        self.catalyst = CatalystAgent()
        self.deals = DealsAgent()
        self.insiders = InsidersAgent()
        self.runway = RunwayAgent()
        self.valuation = ValuationAgent()
        self.deep_intel = DeepIntelAgent()

    async def run(self, ticker: str, mode: str = "deep_dive") -> Dossier:
        """Run the full research pipeline for a single ticker."""
        ticker_clean = ticker.upper().strip()

        # 1. Parallel data fetching: SEC + ClinicalTrials
        from backend.connectors import fetch_clinical_trials, fetch_sec_company_and_filings

        sec_data, trials = await asyncio.gather(
            fetch_sec_company_and_filings(ticker_clean),
            fetch_clinical_trials(ticker_clean, max_results=5 if mode == "deep_dive" else 2),
        )

        if not trials and sec_data.get("company_name") != ticker_clean:
            trials = await fetch_clinical_trials(
                sec_data.get("company_name", ticker_clean),
                max_results=5 if mode == "deep_dive" else 2,
            )

        # 2. Run specialist agents
        bs_result = await self.balance_sheet.run(sec_data=sec_data)
        clin_result = await self.clinical.run(trials=trials)

        cik = sec_data.get("cik")
        fin_result = await self.financials.run(cik=cik) if cik else None

        # Cash quality from same XBRL fetch
        cash_quality_result = None
        if cik:
            cash_quality_result = await _extract_cash_quality(cik)

        indication = (
            clin_result.data.trials[0].conditions[0]
            if clin_result.data.trials and clin_result.data.trials[0].conditions
            else "the lead indication"
        )
        therapeutic_area, _ = _detect_therapeutic_lens(
            clin_result.data.trials[0].conditions
        ) if clin_result.data.trials and clin_result.data.trials[0].conditions else ("General / Specialty", "")
        target_asset = (
            clin_result.data.trials[0].interventions[0]
            if clin_result.data.trials and clin_result.data.trials[0].interventions
            else ""
        )
        target_phase = clin_result.data.trials[0].phase if clin_result.data.trials else ""

        comp_result = await self.competitors.run(
            indication=indication,
            target_asset=target_asset,
            target_phase=target_phase,
        )
        pat_result = await self.patents.run(
            company_name=sec_data.get("company_name", ticker_clean),
            ticker=ticker_clean,
            cik=cik,
            indication=indication,
            deep=True,
        )
        mgmt_result = await self.management.run(
            company_name=sec_data.get("company_name", ticker_clean),
            ticker=ticker_clean,
            cik=cik,
            deep=True,
        )
        comm_result = await self.commercial.run(
            company_name=sec_data.get("company_name", ticker_clean),
            ticker=ticker_clean,
            cik=cik,
            indication=indication,
            deep=True,
        )
        safety_result = await self.safety.run(
            company_name=sec_data.get("company_name", ticker_clean),
            ticker=ticker_clean,
            cik=cik,
            indication=indication,
            trials=trials,
            deep=True,
        )
        cat_result = await self.catalyst.run(
            ticker=ticker_clean,
            company_name=sec_data.get("company_name", ticker_clean),
            cik=cik,
            trials=trials,
            indication=indication,
        )
        deal_result = await self.deals.run(
            company_name=sec_data.get("company_name", ticker_clean),
            ticker=ticker_clean,
            cik=cik,
            deep=True,
        )
        ins_result = await self.insiders.run(
            company_name=sec_data.get("company_name", ticker_clean),
            ticker=ticker_clean,
            cik=cik,
            deep=True,
        )
        runway_result = await self.runway.run(
            financials=fin_result.data if fin_result else None,
            catalyst_calendar=cat_result.data,
        )
        val_result = await self.valuation.run(
            company_name=sec_data.get("company_name", ticker_clean),
            financials=fin_result.data if fin_result else None,
            indication=indication,
            therapeutic_area=therapeutic_area,
            phase=target_phase,
        )
        deep_result = await self.deep_intel.run(
            ticker=ticker_clean,
            company_name=sec_data.get("company_name", ticker_clean),
            indication=indication,
        )

        # 3. Build sources
        sources: list[SourceLink] = list(bs_result.data.recent_filings)
        for t in clin_result.data.trials:
            if t.url:
                sources.append(SourceLink(label=f"{t.nct_id} ({t.phase})", url=t.url, category="ClinicalTrials"))

        # 4. Build heuristic synthesis (fallback + LLM override)
        dossier = self._build_heuristic_synthesis(
            ticker=ticker_clean,
            company_name=sec_data.get("company_name", ticker_clean),
            mode=mode,
            bs=bs_result.data,
            clin=clin_result.data,
            sources=sources,
            numeric_financials=fin_result.data if fin_result else None,
            competitors=comp_result.data,
            deep_intel=deep_result.data,
            valuation=val_result.data,
            patents=pat_result.data,
            management=mgmt_result.data,
            commercial=comm_result.data,
            safety=safety_result.data,
            catalyst_calendar=cat_result.data,
            cash_quality=cash_quality_result,
            insider_trading=ins_result.data,
            deal_economics=deal_result.data,
            runway_vs_catalyst=runway_result.data,
            indication=indication,
            therapeutic_area=therapeutic_area,
            phase=target_phase,
        )

        # 5. LLM synthesis (when API key available)
        from backend.config import settings

        if settings.llm_provider() != "heuristic":
            llm_dossier = await self._llm_synthesis(
                ticker_clean,
                sec_data.get("company_name", ticker_clean),
                mode,
                bs_result.data,
                clin_result.data,
                sources,
                fin_result.data if fin_result else None,
                comp_result.data,
                deep_result.data,
                val_result.data,
                pat_result.data,
                mgmt_result.data,
                comm_result.data,
                safety_result.data,
                cat_result.data,
                cash_quality_result,
                ins_result.data,
                deal_result.data,
                runway_result.data,
                indication,
                therapeutic_area,
                target_phase,
            )
            if llm_dossier:
                dossier = llm_dossier

        # 6. Independent audit
        dossier.audit = await self._run_independent_audit(dossier)
        return dossier

    # ------------------------------------------------------------------
    # Heuristic synthesis
    # ------------------------------------------------------------------
    def _build_heuristic_synthesis(
        self,
        ticker: str,
        company_name: str,
        mode: str,
        bs: Any,
        clin: Any,
        sources: list[SourceLink],
        numeric_financials: Any = None,
        competitors: list[Any] | None = None,
        deep_intel: list[Any] | None = None,
        valuation: Any = None,
        patents: list[Any] | None = None,
        management: Any = None,
        commercial: Any = None,
        safety: Any = None,
        catalyst_calendar: list[Any] | None = None,
        cash_quality: Any = None,
        insider_trading: Any = None,
        deal_economics: Any = None,
        runway_vs_catalyst: Any = None,
        indication: str = "",
        therapeutic_area: str = "General / Specialty",
        phase: str = "",
    ) -> Dossier:
        next_cat = "TBD (check latest 8-K / IR deck)"
        if clin.trials and clin.trials[0].completion_date:
            next_cat = f"{clin.trials[0].nct_id} Est. Primary Completion: {clin.trials[0].completion_date}"

        # Derive data-driven flags
        filings = bs.recent_filings or []
        has_s3 = any("S-3" in f.label for f in filings)
        has_10q = any("10-Q" in f.label for f in filings)
        trial_design_open_label = any(
            "OPEN" in (t.study_design or "").upper() or "NONE" in (t.study_design or "").upper()
            for t in clin.trials
        )
        trial_enrollment_small = any(
            (t.enrollment or 0) < 50 for t in clin.trials
        )
        has_competitors = len(competitors or []) > 0

        # Get PoS from valuation result if available
        val_pos_pct = 35.0
        if valuation and hasattr(valuation, "pos_pct"):
            val_pos_pct = float(valuation.pos_pct)

        # Dynamic assumptions, scenarios, and skeptic risks from real data
        assumptions = build_dynamic_assumptions(
            runway_vs_catalyst=runway_vs_catalyst,
            pos_pct=val_pos_pct,
            therapeutic_area=therapeutic_area,
            dilution_risk=bs.dilution_risk,
            cash_runway_months=(
                runway_vs_catalyst.cash_runway_months if runway_vs_catalyst else None
            ),
            months_to_catalyst=(
                runway_vs_catalyst.months_to_next_catalyst if runway_vs_catalyst else None
            ),
            phase=phase,
        )

        if_then = build_dynamic_scenarios(
            runway_vs_catalyst=runway_vs_catalyst,
            pos_pct=val_pos_pct,
            therapeutic_area=therapeutic_area,
            phase=phase,
            dilution_risk=bs.dilution_risk,
            has_s3=has_s3,
            has_10q=has_10q,
            trial_design_open_label=trial_design_open_label,
            trial_enrollment_small=trial_enrollment_small,
            has_competitors=has_competitors,
            indication=indication,
            ticker=ticker,
        )

        skeptic_risks = build_dynamic_skeptic_risks(
            runway_vs_catalyst=runway_vs_catalyst,
            dilution_risk=bs.dilution_risk,
            trial_design_open_label=trial_design_open_label,
            pos_pct=val_pos_pct,
            has_s3=has_s3,
            ticker=ticker,
        )

        open_questions = [
            f"Does {ticker} have enough Cash Runway to pass its next readout + 6 months without using an ATM?",
            "What is the exact historical benchmark / standard-of-care bar (ORR, PFS, OS, or HR) the trial must beat?",
            "If Phase 2 data looks positive, what is the realistic timeline and cost to complete a confirmatory Phase 3?",
        ]

        summary = (
            f"{company_name} ({ticker}) multi-agent dossier assembled from live SEC EDGAR and ClinicalTrials.gov metadata. "
            f"Retrieved {len(bs.recent_filings)} recent SEC filings and {len(clin.trials)} clinical trial records."
        )

        full_text = " ".join(
            [summary, bs.cash_runway_note, clin.key_takeaway]
            + [a.statement + " " + a.impact_if_wrong for a in assumptions]
            + [s.condition + " " + s.outcome for s in if_then]
            + [r.detail for r in skeptic_risks]
        )

        return Dossier(
            ticker=ticker,
            company_name=company_name,
            mode=mode,
            generated_at=datetime.now(timezone.utc).isoformat(),
            llm_provider="heuristic",
            executive_summary=summary,
            rr_rating="Asymmetric Spec" if self._score_dossier(clin, bs) >= 65 else "Needs Data",
            multibagger_score=max(0, min(100, self._score_dossier(clin, bs))),
            next_catalyst=next_cat,
            balance_sheet=bs,
            clinical=clin,
            assumptions=assumptions,
            if_then_scenarios=if_then,
            competitors=[
                CompetitorProfile(
                    name=c.name,
                    asset_and_phase=f"{c.asset_name} ({c.phase})",
                    dosing_and_route=c.dosing_and_route,
                    key_trial_results=c.key_trial_results,
                    upper_hand_vs_target=c.upper_hand_vs_target,
                    if_then_vs_competitor=c.if_then_vs_target,
                    source_url=c.source_url,
                )
                for c in (competitors or [])
            ],
            deep_intel=deep_intel or [],
            skeptic_risks=skeptic_risks,
            valuation=valuation,
            open_questions=open_questions,
            jargon_used=detect_jargon(full_text),
            sources=sources,
            numeric_financials=numeric_financials,
            competitor_analysis=competitors or [],
            patents=patents or [],
            management=management,
            commercial=commercial,
            safety=safety,
            catalyst_calendar=catalyst_calendar or [],
            cash_quality=cash_quality,
            insider_trading=insider_trading,
            deal_economics=deal_economics,
            runway_vs_catalyst=runway_vs_catalyst,
        )

    def _score_dossier(self, clin: Any, bs: Any) -> int:
        score = 55
        if clin.trials:
            score += 10
        if any("PHASE3" in t.phase.upper() for t in clin.trials):
            score += 10
        if bs.dilution_risk == "Medium":
            score -= 5
        return score

    # ------------------------------------------------------------------
    # LLM synthesis
    # ------------------------------------------------------------------
    async def _llm_synthesis(
        self,
        ticker: str,
        company_name: str,
        mode: str,
        bs: Any,
        clin: Any,
        sources: list[SourceLink],
        numeric_financials: Any = None,
        competitors: list[Any] | None = None,
        deep_intel: list[Any] | None = None,
        valuation: Any = None,
        patents: list[Any] | None = None,
        management: Any = None,
        commercial: Any = None,
        safety: Any = None,
        catalyst_calendar: list[Any] | None = None,
        cash_quality: Any = None,
        insider_trading: Any = None,
        deal_economics: Any = None,
        runway_vs_catalyst: Any = None,
        indication: str = "",
        therapeutic_area: str = "General / Specialty",
        phase: str = "",
    ) -> Dossier | None:
        sys_prompt = with_playbook(
            "You are an expert biotech equity research orchestrator. "
            "CRITICAL RULES: (1) NO data, numbers, citations, trial IDs, filings, or findings may be lost in handoffs "
            "between specialist agents. (2) Do NOT compress or shorten outputs into shallow summaries—deliver the "
            "FULL, thorough, paragraph-level analysis for every section. (3) Do NOT write generic scenarios: tie every "
            "If/Then scenario to the exact trial design, endpoints, cash runway, dilution overhang, and named competitors "
            "(including their trial results, dosing, and upper hand). "
            "Respond strictly in JSON matching keys: executive_summary (str), rr_rating (one of "
            "'Strong R/R','Moderate R/R','Asymmetric Spec','Weak / Wait','Needs Data'), "
            "multibagger_score (int 0-100), next_catalyst (str), "
            "assumptions (list of {id,category,statement,confidence,impact_if_wrong}), "
            "if_then_scenarios (list of {condition,outcome,probability,implied_action,rr_impact}), "
            "competitors (list of {name,asset_and_phase,dosing_and_route,key_trial_results,upper_hand_vs_target,if_then_vs_competitor,source_url}), "
            "deep_intel (list of {category,headline,full_analysis,why_it_matters,source_url} covering EVERYTHING important "
            "NOT already covered by Balance Sheet or Clinical Trials: conference calls, medical conferences/posters, KOL sentiment, "
            "management/governance, BD/partnerships, IP/patents, CMC/manufacturing, commercial/payer dynamics, and regulatory nuances), "
            "skeptic_risks (list of {title,severity,detail,what_to_watch}), open_questions (list of str), "
            "specialist (object with management, commercial, safety, patents, insiders, deals — each a DEEP paragraph with numbers/dates from the data; "
            "management=CEO/leadership track record + governance flags, commercial=reimbursement/payer/pricing/market access, "
            "safety=AE/discontinuation/boxed warnings/toxicity vs SoC, patents=IP landscape/patent cliff/FTO, "
            "insiders=Form 4 net buying/selling signals, deals=partnership/licensing economics and non-dilutive vs dilutive). "
            "Write rich, specific, data-grounded prose. Do not use boilerplate."
        )
        # Condense to key data points to keep the LLM prompt small (avoid huge token dumps)
        def _bs_summary() -> dict[str, Any]:
            return {
                "ticker": ticker,
                "company_name": company_name,
                "dilution_risk": bs.dilution_risk,
                "cash_runway_note": (bs.cash_runway_note or "")[:1200],
                "financing_options": bs.financing_options_availed[:5],
                "key_observations": bs.key_observations[:6],
            }

        def _clin_summary() -> dict[str, Any]:
            return {
                "trials": [
                    {
                        "nct_id": t.nct_id,
                        "phase": t.phase,
                        "status": t.status,
                        "conditions": (t.conditions or [])[:3],
                        "interventions": (t.interventions or [])[:3],
                        "enrollment": t.enrollment,
                        "primary_endpoints": (t.primary_endpoints or [])[:3],
                        "completion_date": t.completion_date,
                        "study_design": t.study_design,
                    }
                    for t in (clin.trials or [])
                ],
                "key_takeaway": (clin.key_takeaway or "")[:800],
            }

        def _competitors_summary() -> list[dict[str, Any]]:
            out = []
            for c in (competitors or []):
                # CompetitorAnalysis and CompetitorProfile share most fields; handle both
                asset_and_phase = getattr(c, "asset_and_phase", None) or (
                    f"{getattr(c, 'asset_name', '')} ({getattr(c, 'phase', '')})"
                    if getattr(c, "asset_name", None) else ""
                )
                out.append({
                    "name": getattr(c, "name", ""),
                    "asset_and_phase": asset_and_phase,
                    "dosing_and_route": (getattr(c, "dosing_and_route", "") or "")[:300],
                    "key_trial_results": (getattr(c, "key_trial_results", "") or "")[:300],
                    "upper_hand_vs_target": (getattr(c, "upper_hand_vs_target", "") or "")[:300],
                })
            return out

        def _specialist_summary() -> dict[str, Any]:
            return {
                "management_ceo_track_record": (management.ceo_track_record or "")[:1200] if management else "",
                "commercial_payer_coverage": (commercial.payer_coverage or "")[:1200] if commercial else "",
                "safety_versus_soe": (safety.safety_versus_soe or "")[:1200] if safety else "",
                "patents_coverage": (patents[0].coverage_summary or "")[:1200] if patents else "",
                "insiders_analysis": (insider_trading.analysis or "")[:1200] if insider_trading else "",
                "deals_territorial_rights": (deal_economics.territorial_rights or "")[:1200] if deal_economics else "",
                "runway_vs_catalyst": runway_vs_catalyst.model_dump() if runway_vs_catalyst and hasattr(runway_vs_catalyst, "model_dump") else {},
                "cash_quality": cash_quality.model_dump() if cash_quality and hasattr(cash_quality, "model_dump") else {},
                "catalyst_calendar": [c.model_dump() for c in (catalyst_calendar or [])][:10],
            }

        user_prompt = json.dumps(
            {
                "ticker": ticker,
                "company_name": company_name,
                "mode": mode,
                "balance_sheet": _bs_summary(),
                "clinical": _clin_summary(),
                "numeric_financials": (
                    numeric_financials.model_dump()
                    if numeric_financials and hasattr(numeric_financials, "model_dump")
                    else {}
                ),
                "competitors": _competitors_summary(),
                "patents": [
                    {
                        "patent_id": p.patent_id,
                        "title": (p.title or "")[:400],
                        "status": p.status,
                        "coverage_summary": (p.coverage_summary or "")[:600],
                        "freedom_to_operate_risk": p.freedom_to_operate_risk,
                        "cliff_impact": (p.cliff_impact or "")[:400],
                    }
                    for p in (patents or [])
                ],
                "specialist": _specialist_summary(),
                "therapeutic_area": therapeutic_area,
                "indication": indication,
            }
        )
        llm_out = await call_llm_json(sys_prompt, user_prompt, deep=True)
        if not llm_out:
            return None

        base = self._build_heuristic_synthesis(
            ticker,
            company_name,
            mode,
            bs,
            clin,
            sources,
            numeric_financials=numeric_financials,
            competitors=competitors,
            deep_intel=deep_intel,
            valuation=valuation,
            patents=patents,
            management=management,
            commercial=commercial,
            safety=safety,
            catalyst_calendar=catalyst_calendar,
            cash_quality=cash_quality,
            insider_trading=insider_trading,
            deal_economics=deal_economics,
            runway_vs_catalyst=runway_vs_catalyst,
            indication=indication,
            therapeutic_area=therapeutic_area,
            phase=phase,
        )
        from backend.config import settings

        base.llm_provider = settings.llm_provider()
        base.executive_summary = llm_out.get("executive_summary", base.executive_summary)
        base.rr_rating = llm_out.get("rr_rating", base.rr_rating)
        base.multibagger_score = int(llm_out.get("multibagger_score", base.multibagger_score))
        base.next_catalyst = llm_out.get("next_catalyst", base.next_catalyst)
        if "assumptions" in llm_out:
            base.assumptions = [Assumption(**a) for a in llm_out["assumptions"]]
        if "if_then_scenarios" in llm_out:
            base.if_then_scenarios = [IfThenScenario(**s) for s in llm_out["if_then_scenarios"]]
        if "competitors" in llm_out:
            base.competitors = [CompetitorProfile(**c) for c in llm_out["competitors"]]
        if "deep_intel" in llm_out:
            base.deep_intel = [DeepIntelInsight(**i) for i in llm_out["deep_intel"]]
        if "skeptic_risks" in llm_out:
            base.skeptic_risks = [SkepticRisk(**r) for r in llm_out["skeptic_risks"]]
        if "open_questions" in llm_out:
            base.open_questions = llm_out["open_questions"]
        spec = llm_out.get("specialist") or {}
        if isinstance(spec, dict):
            if spec.get("management") and base.management is not None:
                base.management.ceo_track_record = str(spec["management"])
                base.management.governance_flags = [
                    "See specialist management analysis for governance flags and related-party/share-pledge checks."
                ]
            if spec.get("commercial") and base.commercial is not None:
                base.commercial.payer_coverage = str(spec["commercial"])
            if spec.get("safety") and base.safety is not None:
                base.safety.safety_versus_soe = str(spec["safety"])
            if spec.get("patents") and base.patents:
                base.patents[0].coverage_summary = str(spec["patents"])
                base.patents[0].cliff_impact = "See specialist patents analysis for patent-cliff impact."
            if spec.get("insiders") and base.insider_trading is not None:
                base.insider_trading.analysis = str(spec["insiders"])
            if spec.get("deals") and base.deal_economics is not None:
                base.deal_economics.territorial_rights = str(spec["deals"])
        full_text = base.executive_summary + " " + " ".join(a.statement for a in base.assumptions)
        base.jargon_used = detect_jargon(full_text)
        return base

    # ------------------------------------------------------------------
    # Independent audit
    # ------------------------------------------------------------------
    async def _run_independent_audit(self, dossier: Dossier) -> AuditEvaluation:
        from backend.config import settings

        if settings.llm_provider() == "heuristic":
            return AuditEvaluation(
                stance="Neutral-Skeptical",
                story_arc=(
                    f"Stepping back independently on {dossier.company_name} ({dossier.ticker}): the bull case depends on "
                    "clean execution across clinical readouts, competitive differentiation on efficacy/dosing/safety, and "
                    "surviving the catalyst window without destructive dilution."
                ),
                independent_risk_analysis=(
                    "The biggest trap in biotech is treating early or unblinded optimism as de-risked value. Combine clinical "
                    "fragility with balance-sheet reality before assuming upside is asymmetric."
                ),
                independent_rr_verdict=(
                    "Position sizing should remain disciplined until you verify downside to net cash is cushioned "
                    "relative to risk-adjusted upside."
                ),
                conviction_score=50,
                what_would_change_my_mind=(
                    "Verified cash runway past the next major readout + 6 months, a randomized double-blind primary endpoint "
                    "win with durable safety/efficacy vs. incumbents, and an implied rNPV share price materially above market."
                ),
            )

        sys_prompt = with_playbook(
            "You are an INDEPENDENT AUDIT AGENT with a neutral-to-skeptical, reasonable, deeply analytical persona. "
            "Review ALL inputs from Balance Sheet, Clinical Trials, Competitors, Deep Intel, Assumptions, If/Then scenarios, "
            "and Skeptic Notes. CRITICAL RULES: (1) Zero data loss—do not ignore numbers, trial IDs, or caveats. "
            "(2) Do NOT write a short summary—deliver a full, paragraph-level evaluation. "
            "Respond strictly in JSON with keys: stance (one of 'Neutral-Skeptical','Cautious Bull','Pass / Avoid','High Conviction'), "
            "story_arc (str), independent_risk_analysis (str), independent_rr_verdict (str), "
            "conviction_score (int 0-100), what_would_change_my_mind (str)."
        )
        # Condense the dossier to key data points to avoid huge token dumps
        summary_input = {
            "ticker": dossier.ticker,
            "company_name": dossier.company_name,
            "multibagger_score": dossier.multibagger_score,
            "rr_rating": dossier.rr_rating,
            "executive_summary": (dossier.executive_summary or "")[:2000],
            "balance_sheet": {
                "dilution_risk": dossier.balance_sheet.dilution_risk,
                "cash_runway_note": (dossier.balance_sheet.cash_runway_note or "")[:1500],
                "financing_options": dossier.balance_sheet.financing_options_availed[:5],
                "key_observations": dossier.balance_sheet.key_observations[:6],
            },
            "clinical": {
                "trials": [
                    {
                        "nct_id": t.nct_id,
                        "phase": t.phase,
                        "status": t.status,
                        "enrollment": t.enrollment,
                        "conditions": (t.conditions or [])[:3],
                        "interventions": (t.interventions or [])[:3],
                        "primary_endpoints": (t.primary_endpoints or [])[:3],
                        "completion_date": t.completion_date,
                    }
                    for t in (dossier.clinical.trials or [])
                ],
                "key_takeaway": (dossier.clinical.key_takeaway or "")[:800],
            },
            "assumptions": [
                {"id": a.id, "category": a.category, "statement": (a.statement or "")[:400], "confidence": a.confidence}
                for a in (dossier.assumptions or [])
            ],
            "if_then_scenarios": [
                {"condition": (s.condition or "")[:400], "outcome": (s.outcome or "")[:400], "probability": s.probability}
                for s in (dossier.if_then_scenarios or [])
            ],
            "competitors": [
                {"name": c.name, "asset_and_phase": c.asset_and_phase, "upper_hand_vs_target": (c.upper_hand_vs_target or "")[:300]}
                for c in (dossier.competitors or [])
            ],
            "deep_intel": [
                {"category": i.category, "headline": (i.headline or "")[:300], "why_it_matters": (i.why_it_matters or "")[:300]}
                for i in (dossier.deep_intel or [])
            ],
            "skeptic_risks": [
                {"title": r.title, "severity": r.severity, "detail": (r.detail or "")[:400]}
                for r in (dossier.skeptic_risks or [])
            ],
            "valuation": (
                {
                    "pos_pct": dossier.valuation.pos_pct,
                    "bull_case": dossier.valuation.bull_case,
                    "base_case": dossier.valuation.base_case,
                    "bear_case": dossier.valuation.bear_case,
                    "residual_value_on_failure_usd_m": dossier.valuation.residual_value_on_failure_usd_m,
                }
                if dossier.valuation else None
            ),
            "open_questions": (dossier.open_questions or [])[:10],
        }
        user_prompt = json.dumps(summary_input)
        out = await call_llm_json(sys_prompt, user_prompt, deep=True)
        if not out:
            return AuditEvaluation(
                stance="Neutral-Skeptical",
                story_arc="Audit input unavailable; fallback stance assigned.",
                independent_risk_analysis="Independent risk analysis unavailable in fallback mode.",
                independent_rr_verdict="R/R verdict pending LLM availability.",
                what_would_change_my_mind="Provide valid LLM credentials or manual data to enable independent audit.",
            )

        return AuditEvaluation(
            stance=out.get("stance", "Neutral-Skeptical"),
            story_arc=out.get("story_arc", ""),
            independent_risk_analysis=out.get("independent_risk_analysis", ""),
            independent_rr_verdict=out.get("independent_rr_verdict", ""),
            conviction_score=int(out.get("conviction_score", 50)),
            what_would_change_my_mind=out.get("what_would_change_my_mind", ""),
        )

    async def follow_up(self, ticker: str, question: str, dossier: Dossier) -> FollowUpResponse:
        from backend.config import settings

        if settings.llm_provider() == "heuristic":
            return FollowUpResponse(
                answer=f"[Heuristic Mode] For {ticker}, your question '{question}' directly affects cash runway, dilution, and clinical R/R assumptions.",
                updated_assumptions=[f"Re-verify assumption affected by: {question}"],
                follow_up_if_then=[
                    IfThenScenario(
                        condition=question,
                        outcome="Re-price enterprise value, per-share dilution, and catalyst probability.",
                        probability="Medium",
                        implied_action="Check latest 10-Q/8-K and ClinicalTrials.gov updates before adjusting size.",
                        rr_impact="Needs live LLM or manual model check",
                    )
                ],
            )

        sys_prompt = with_playbook(
            "You are a biotech research analyst answering a follow-up 'what if' question. "
            "CRITICAL RULES: (1) NO data, numbers, citations, trial IDs, filings, or assumptions may be lost in handoffs. "
            "(2) Do NOT compress or shorten outputs into shallow summaries—deliver the FULL, thorough, paragraph-level analysis. "
            "(3) Do NOT write generic scenarios: tie every If/Then scenario to the exact trial design, endpoints, cash runway, "
            "dilution overhang, and named competitors. "
            "Respond strictly in JSON with keys: answer (str), updated_assumptions (list of str), "
            "follow_up_if_then (list of {condition,outcome,probability,implied_action,rr_impact})."
        )
        user_prompt = json.dumps(
            {
                "ticker": ticker,
                "question": question,
                "current_summary": dossier.executive_summary,
                "assumptions": [a.model_dump() for a in dossier.assumptions],
            }
        )
        out = await call_llm_json(sys_prompt, user_prompt, deep=True)
        if not out:
            return FollowUpResponse(answer="", updated_assumptions=[], follow_up_if_then=[])

        return FollowUpResponse(
            answer=out.get("answer", ""),
            updated_assumptions=out.get("updated_assumptions", []),
            follow_up_if_then=[IfThenScenario(**s) for s in out.get("follow_up_if_then", [])],
        )


# ------------------------------------------------------------------
# Therapeutic lens helper (shared with clinical agent)
# ------------------------------------------------------------------
def _detect_therapeutic_lens(conditions: list[str]) -> tuple[str, str]:
    joined = " ".join(conditions).lower()
    if any(k in joined for k in ("cancer", "carcinoma", "tumor", "tumour", "leukemia", "lymphoma", "melanoma", "myeloma", "oncolog", "sarcoma", "glioma")):
        return ("Oncology", "Focus on ORR, DoR, PFS, and OS. Watch HR < 1.0 vs standard-of-care and Grade 3+ AEs.")
    if any(k in joined for k in ("alzheimer", "parkinson", "schizophrenia", "depression", "epilepsy", "als", "neuro", "cns", "huntington", "dementia", "stroke", "pain")):
        return ("CNS / Neurology", "Placebo response is high; double-blind randomized design is critical.")
    if any(k in joined for k in ("obesity", "diabetes", "nash", "mash", "metabolic", "weight", "liver", "fatty")):
        return ("Metabolic / Endocrine", "Evaluate weight loss magnitude/durability, HbA1c, liver histology, GI tolerability.")
    if any(k in joined for k in ("arthritis", "psoriasis", "lupus", "crohn", "colitis", "asthma", "eczema", "autoimmune", "immun")):
        return ("Immunology / Autoimmune", "Compare responder rates vs benchmarks (PASI, ACR, EASI); watch infection risk.")
    if any(k in joined for k in ("rare", "orphan", "dystrophy", "duchenne", "cystic fibrosis", "hemophilia", "sickle", "gene", "sma", "ataxia")):
        return ("Rare / Genetic Disease", "Small populations; regulators allow single-arm studies and surrogate endpoints.")
    if any(k in joined for k in ("hiv", "hepatitis", "flu", "influenza", "rsv", "covid", "vaccine", "infection", "bacterial", "viral", "antibiotic")):
        return ("Infectious Disease / Vaccines", "Look at viral clearance, seroconversion, infection prevention efficacy.")
    return ("General / Specialty", "Confirm whether the primary endpoint is a validated hard clinical outcome or a surrogate endpoint.")


# ------------------------------------------------------------------
# Cash quality helper (XBRL restricted cash)
# ------------------------------------------------------------------
async def _extract_cash_quality(cik: str) -> CashQuality | None:
    """Pull restricted cash and available liquidity from SEC XBRL balance sheet."""
    import os

    SEC_USER_AGENT = os.getenv("SEC_USER_AGENT", "BiotechResearchEngine/1.0 (contact@example.com)")
    # SEC requires the 10-digit padded CIK; preserve leading zeros.
    cik_padded = cik if len(cik) == 10 else str(int(cik)).zfill(10)
    headers = {"User-Agent": SEC_USER_AGENT, "Accept": "application/json"}
    result = CashQuality()
    try:
        async with httpx.AsyncClient(timeout=15.0, headers=headers) as client:
            resp = await client.get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik_padded}.json")
            if resp.status_code != 200:
                result.cash_quality_note = f"SEC companyfacts returned HTTP {resp.status_code}"
                return result
            data = resp.json()
            us_gaap = data.get("facts", {}).get("us-gaap", {})

            def _find_fact(facts: dict[str, Any], tag_candidates: tuple[str, ...]) -> tuple[float | None, str | None]:
                # SEC structure: facts['us-gaap'][tag]['units'][unit_key] = [entries]
                best: tuple[float, str] | None = None
                for tag in tag_candidates:
                    tag_data = facts.get(tag, {})
                    for unit_key in ("USD", "shares", "pure"):
                        unit_series = tag_data.get("units", {}).get(unit_key, [])
                        for entry in unit_series:
                            if entry.get("form") in ("10-Q", "10-K", "10-Q/A", "10-K/A"):
                                end = entry.get("end") or ""
                                if best is None or end > best[1]:
                                    best = (float(entry.get("val", 0)), end)
                if best is None:
                    for tag in tag_candidates:
                        tag_data = facts.get(tag, {})
                        for unit_key in ("USD", "shares", "pure"):
                            unit_series = tag_data.get("units", {}).get(unit_key, [])
                            for entry in unit_series:
                                end = entry.get("end") or ""
                                if best is None or end > best[1]:
                                    best = (float(entry.get("val", 0)), end)
                return (best[0], best[1]) if best else (None, None)

            CASH_TAGS = ("CashAndCashEquivalents", "CashAndCashEquivalentsAtCarryingValue")
            SECURITIES_TAGS = ("MarketableSecurities", "ShortTermInvestments", "AvailableForSaleSecurities")
            RESTRICTED_CASH_TAGS = ("CashAndCashEquivalentsRestricted", "RestrictedCash")

            cash_val, _ = _find_fact(us_gaap, CASH_TAGS)
            sec_val, _ = _find_fact(us_gaap, SECURITIES_TAGS)
            restricted_val, _ = _find_fact(us_gaap, RESTRICTED_CASH_TAGS)

            result.cash_usd_m = (cash_val or 0) / 1_000_000 if cash_val else None
            result.marketable_securities_usd_m = (sec_val or 0) / 1_000_000 if sec_val else None
            result.restricted_cash_usd_m = (restricted_val or 0) / 1_000_000 if restricted_val else None

            cash = result.cash_usd_m or 0.0
            sec = result.marketable_securities_usd_m or 0.0
            restricted = result.restricted_cash_usd_m or 0.0
            result.available_liquidity_usd_m = cash + sec - restricted
            result.pledged_cash_usd_m = restricted

            parts = []
            if result.cash_usd_m is not None:
                parts.append(f"Cash: ${result.cash_usd_m:.1f}M")
            if result.restricted_cash_usd_m is not None and result.restricted_cash_usd_m > 0:
                parts.append(f"Restricted: ${result.restricted_cash_usd_m:.1f}M (excluded from available liquidity)")
            if result.available_liquidity_usd_m is not None:
                parts.append(f"Available liquidity: ${result.available_liquidity_usd_m:.1f}M")
            result.cash_quality_note = "; ".join(parts) if parts else "No cash quality data found in XBRL."

    except Exception as exc:
        result.cash_quality_note = f"Cash quality extraction failed: {exc}"

    return result

