"""Jargon glossary and detection for plain-English biotech translation."""

from __future__ import annotations

from backend.schemas import JargonTerm

JARGON_GLOSSARY: dict[str, dict[str, str]] = {
    "PFS": {
        "plain_english": "Progression-Free Survival — how long patients live without their disease getting worse.",
        "why_it_matters": "Faster to measure than OS, but FDA sometimes wants to see OS too before full approval.",
    },
    "OS": {
        "plain_english": "Overall Survival — how long patients live after starting the treatment.",
        "why_it_matters": "Gold-standard oncology endpoint; a strong OS benefit usually drives major stock upside.",
    },
    "ORR": {
        "plain_english": "Objective Response Rate — percentage of patients whose tumor shrank significantly.",
        "why_it_matters": "Key early Phase 1/2 readout; high ORR can support accelerated approval if durable.",
    },
    "DoR": {
        "plain_english": "Duration of Response — how long a tumor stays shrunk once a patient responds.",
        "why_it_matters": "High ORR with short DoR often fails in Phase 3.",
    },
    "p-value": {
        "plain_english": "Probability the observed result happened purely by chance (typically < 0.05 is statistically significant).",
        "why_it_matters": "Missing p < 0.05 on the primary endpoint usually tanks the stock.",
    },
    "HR": {
        "plain_english": "Hazard Ratio — compares risk of an event (like progression/death) in drug vs. control. HR < 1.0 favors the drug.",
        "why_it_matters": "HR of 0.70 means ~30% lower risk; smaller HR = stronger efficacy signal.",
    },
    "Open-label": {
        "plain_english": "Both doctors and patients know who is getting the drug (no blinding/placebo).",
        "why_it_matters": "Prone to bias; regulators and investors discount open-label data vs. randomized double-blind.",
    },
    "Double-blind": {
        "plain_english": "Neither patients nor doctors know who gets the real drug vs. placebo.",
        "why_it_matters": "Gold-standard trial design that minimizes bias and carries the highest regulatory weight.",
    },
    "Surrogate endpoint": {
        "plain_english": "An indirect lab/scan marker (like tumor shrinkage or biomarker drop) used instead of survival/feeling better.",
        "why_it_matters": "Enables faster readouts, but carries risk that FDA rejects it or demands a confirmatory trial.",
    },
    "PDUFA": {
        "plain_english": "FDA's target deadline to approve or reject a drug application.",
        "why_it_matters": "Major binary catalyst date; stock volatility peaks around PDUFA.",
    },
    "CRL": {
        "plain_english": "Complete Response Letter — FDA's formal rejection explaining what must be fixed before approval.",
        "why_it_matters": "Often causes sharp drawdowns, though manufacturing-only CRLs can recover faster than efficacy CRLs.",
    },
    "BLA": {
        "plain_english": "Biologics License Application — formal FDA filing to approve a biologic drug (antibodies, gene/cell therapy).",
        "why_it_matters": "Submitting a BLA triggers the FDA review clock toward a PDUFA date.",
    },
    "NDA": {
        "plain_english": "New Drug Application — formal FDA filing to approve a small-molecule drug.",
        "why_it_matters": "Marks transition from clinical-stage R&D to potential commercial revenue.",
    },
    "ATM": {
        "plain_english": "At-The-Market offering — a shelf facility letting the company sell new shares directly into the market over time.",
        "why_it_matters": "Acts as a lid on rallies and signals ongoing dilution risk when cash runway is short.",
    },
    "Cash Runway": {
        "plain_english": "How many quarters/months the company can operate with current cash before needing to raise money.",
        "why_it_matters": "If cash runs out BEFORE a major readout, expect dilution that hurts per-share upside.",
    },
}


def detect_jargon(text: str) -> list[JargonTerm]:
    lower = text.lower()
    found: list[JargonTerm] = []
    for term, info in JARGON_GLOSSARY.items():
        if term.lower() in lower:
            found.append(
                JargonTerm(
                    term=term,
                    plain_english=info["plain_english"],
                    why_it_matters=info["why_it_matters"],
                )
            )
    return found
