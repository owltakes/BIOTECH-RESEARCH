"""Clinical Agent — trial design, endpoints, therapeutic lens, risk flags."""

from __future__ import annotations

from typing import Any

from backend.agents.base import AgentResult, BaseAgent
from backend.schemas import ClinicalAnalysis, TrialSummary


class ClinicalAgent(BaseAgent[ClinicalAnalysis]):
    name = "clinical"
    category = "clinical"

    async def run(self, trials: list[TrialSummary], **kwargs: Any) -> AgentResult[ClinicalAnalysis]:
        if not trials:
            data = ClinicalAnalysis(
                trials=[],
                design_quality_notes=[
                    "No clinical trial records were returned from ClinicalTrials.gov for this query. "
                    "Verify whether the lead program is randomized and double-blind (gold standard) "
                    "or single-arm/open-label (higher bias risk).",
                ],
                endpoint_analysis=[
                    "No primary or secondary endpoints were retrieved automatically. "
                    "Look up the company's pipeline page or exact NCT ID to confirm endpoints.",
                ],
                key_takeaway=(
                    "No active or recent trial records were found automatically in the registry. "
                    "Verify the exact drug code or NCT ID on ClinicalTrials.gov before forming a clinical thesis."
                ),
            )
            return AgentResult(data=data, source="ClinicalTrials.gov", note="No trials found")

        design_notes = []
        endpoint_notes = []
        trial_risks = []

        for t in trials[:4]:
            design_upper = t.study_design.upper()
            if "NONE" in design_upper or "OPEN" in design_upper:
                design_notes.append(
                    f"{t.nct_id} ({t.phase}, {t.status}, n={t.enrollment or 'TBD'}): Open-label design. "
                    "Regulators and investors heavily discount open-label data vs. randomized double-blind."
                )
                trial_risks.append(
                    f"{t.nct_id} — Open-Label & Placebo Bias Risk: Expectation bias can inflate "
                    "perceived response rates, especially on subjective scales."
                )
            elif "DOUBLE" in design_upper:
                design_notes.append(
                    f"{t.nct_id} ({t.phase}, {t.status}, n={t.enrollment or 'TBD'}): Double-blind design "
                    "(gold standard for minimizing bias)."
                )
            else:
                design_notes.append(
                    f"{t.nct_id} ({t.phase}, {t.status}, n={t.enrollment or 'TBD'}): Design listed as "
                    f"'{t.study_design}'. Verify randomization and comparator appropriateness."
                )

            area, guidance = _detect_therapeutic_lens(t.conditions)
            if area == "CNS / Neurology":
                trial_risks.append(
                    f"{t.nct_id} — Placebo Takeover & Endpoint Noise (CNS): High placebo response "
                    "and rater variability can wash out treatment delta."
                )
            elif area == "Oncology":
                trial_risks.append(
                    f"{t.nct_id} — Durability & Translation Risk (Oncology): Early ORR does not always "
                    "translate into PFS or OS benefit. Watch for short DoR or toxicity-driven dose reductions."
                )
            elif area == "Rare / Genetic Disease":
                trial_risks.append(
                    f"{t.nct_id} — Natural-History & Biomarker Risk (Rare Disease): Small cohorts magnify "
                    "outlier impact; regulators can reject a biomarker win lacking functional benefit proof."
                )

            if t.enrollment is not None and t.enrollment < 50:
                trial_risks.append(
                    f"{t.nct_id} — Small Sample Size & Statistical Fragility (n={t.enrollment}): Wide confidence "
                    "intervals; a few dropouts can flip the readout from positive to insignificant."
                )

            if t.primary_endpoints:
                ep = t.primary_endpoints[0]
                endpoint_notes.append(
                    f"{t.nct_id} [{area}] Primary Endpoint: '{ep}'. {guidance}"
                )
            else:
                endpoint_notes.append(
                    f"{t.nct_id} [{area}]: Primary endpoint text not returned by registry. "
                    f"Verify exact outcome measures. {guidance}"
                )

        if not trial_risks:
            trial_risks.append(
                "Verify statistical powering, dropout handling (ITT vs per-protocol), comparator arm "
                "appropriateness, and whether the primary endpoint is noisy enough for placebo variance to mask effect."
            )

        lead = trials[0]
        # Synthesize a deep, number-rich takeaway across the trial set
        lead_phase = lead.phase or "unknown"
        lead_status = lead.status or "unknown"
        lead_n = lead.enrollment if lead.enrollment is not None else "TBD"
        lead_completion = lead.completion_date or "TBD"
        design_summary = "randomized double-blind" if any("DOUBLE" in (t.study_design or "").upper() for t in trials[:4]) else ("open-label" if any("OPEN" in (t.study_design or "").upper() or "NONE" in (t.study_design or "").upper() for t in trials[:4]) else "mixed/unspecified")
        small = sum(1 for t in trials if t.enrollment is not None and t.enrollment < 50)
        key_takeaway = (
            f"Lead trial {lead.nct_id} is a {lead_phase} {lead_status} study with n={lead_n} and estimated "
            f"primary completion {lead_completion}; across the top trials the dominant design is "
            f"{design_summary}. Read the clinical thesis on three layers: (1) design credibility — randomized "
            f"double-blind is the gold standard, open-label/single-arm carries bias and is usually discounted; "
            f"(2) endpoint rigor — confirm the primary endpoint is a validated hard clinical outcome vs. a "
            f"surrogate, and whether it is powered to detect the expected effect; "
            f"(3) results quality — ORR/DoR/PFS/OS in oncology, responder rates in immunology, and durability "
            f"matter more than a single early timepoint. "
            f"{small} of the top trials have n<50, which widens confidence intervals and makes a few dropouts "
            f"capable of flipping a readout; flag small-sample statistical fragility. "
            f"Watch for placebo takeover (CNS), durability/translation risk (oncology), and natural-history/"
            f"biomarker risk (rare disease) as the disease-specific failure modes."
        )

        data = ClinicalAnalysis(
            trials=trials,
            design_quality_notes=design_notes,
            endpoint_analysis=endpoint_notes,
            trial_risk_analysis=trial_risks,
            key_takeaway=key_takeaway,
        )
        return AgentResult(data=data, source="ClinicalTrials.gov")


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
    return (
        "General / Specialty",
        "Confirm whether the primary endpoint is a validated hard clinical outcome or a surrogate endpoint.",
    )
