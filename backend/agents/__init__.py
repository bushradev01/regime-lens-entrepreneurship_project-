# C:\Users\Dell\OneDrive\Documents\AI\agents\__init__.py

from .base_agent import BaseAgent
from .regime_agent import RegimeAgent
from .technical_agent import TechnicalAgent

# SynthesisAgent may be abstract → import safely
try:
    from .synthesis_agent import SynthesisAgent
except Exception:
    SynthesisAgent = None

# ExplanationAgent depends on external API → import safely
try:
    from .explanation_agent import ExplanationAgent
except Exception:
    ExplanationAgent = None

__all__ = [
    "BaseAgent",
    "RegimeAgent",
    "TechnicalAgent",
    "SynthesisAgent",
    "ExplanationAgent",
]
