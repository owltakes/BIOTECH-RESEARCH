"""Probability of Success (PoS) model — industry base rates by phase and therapeutic area.

Base rates from BIO / Informa / QLS clinical development success studies (2011-2020).
"""

from __future__ import annotations

# Chance of eventual approval from each phase (BIO/Informa/QLS 2011-2020)
POS_BY_PHASE: dict[str, float] = {
    "PHASE1": 7.9,
    "PHASE2": 15.1,
    "PHASE3": 52.4,
}

# Therapeutic area modifiers (relative to base rate)
THERAPEUTIC_AREA_MODIFIER: dict[str, float] = {
    "Oncology": 0.85,            # lower base rate, higher failure
    "CNS / Neurology": 0.75,     # high placebo response, lower success
    "Metabolic / Endocrine": 0.90,
    "Immunology / Autoimmune": 0.95,
    "Rare / Genetic Disease": 1.10,   # smaller trials, regulatory flexibility
    "Infectious Disease / Vaccines": 0.95,
    "General / Specialty": 1.0,
}


def get_pos_by_phase(phase: str, therapeutic_area: str = "General / Specialty") -> float:
    """Return probability of eventual approval (%) by clinical phase, adjusted by therapeutic area."""
    phase_upper = (phase or "").upper()
    base = 35.0  # default when phase unknown
    if "PHASE3" in phase_upper or "PHASE 3" in phase_upper:
        base = POS_BY_PHASE["PHASE3"]
    elif "PHASE2" in phase_upper or "PHASE 2" in phase_upper:
        base = POS_BY_PHASE["PHASE2"]
    elif "PHASE1" in phase_upper or "PHASE 1" in phase_upper:
        base = POS_BY_PHASE["PHASE1"]

    modifier = THERAPEUTIC_AREA_MODIFIER.get(therapeutic_area, 1.0)
    adjusted = round(base * modifier, 1)
    return max(5.0, min(90.0, adjusted))
