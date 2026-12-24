"""Biotech research agent package.

Each agent is a specialist that produces a slice of the biotech equity research dossier.
Agents are async, dependency-injected, and produce Pydantic schema objects.
"""

from backend.agents.balance_sheet import BalanceSheetAgent
from backend.agents.clinical import ClinicalAgent
from backend.agents.competitors import CompetitorAgent
from backend.agents.deep_intel import DeepIntelAgent
from backend.agents.deals import DealsAgent
from backend.agents.financials import FinancialsAgent
from backend.agents.insiders import InsidersAgent
from backend.agents.management import ManagementAgent
from backend.agents.patents import PatentsAgent
from backend.agents.commercial import CommercialAgent
from backend.agents.safety import SafetyAgent
from backend.agents.catalyst import CatalystAgent
from backend.agents.runway import RunwayAgent
from backend.agents.valuation import ValuationAgent

__all__ = [
    "BalanceSheetAgent",
    "ClinicalAgent",
    "CompetitorAgent",
    "DeepIntelAgent",
    "DealsAgent",
    "FinancialsAgent",
    "InsidersAgent",
    "ManagementAgent",
    "PatentsAgent",
    "CommercialAgent",
    "SafetyAgent",
    "CatalystAgent",
    "RunwayAgent",
    "ValuationAgent",
]
