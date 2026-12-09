# agents/synthesis_agent.py  (AGENT 4)

from .base_agent import BaseAgent


class SynthesisAgent(BaseAgent):
    """Meta-agent that summarises agreement/conflict across agents."""

    def __init__(self):
        super().__init__("SynthesisAgent", "Synthesizes multi-agent consensus")

    def analyze(self, context: dict) -> dict:
        regime = context["regime"]
        technical = context["technical"]

        tech_error = technical.get("error")
        agrees = bool(technical.get("agrees_with_regime", False))
        agreement = float(technical.get("agreement_score", 0.5))

        if tech_error:
            validation = "unavailable"
        else:
            validation = "agrees" if agrees else "conflicts"

        return {
            "agent": self.name,
            "cluster_id": regime["cluster_id"],
            "final_assessment": regime["regime_type"],
            "conflict_detected": bool((not agrees) and not tech_error),
            "technical_validation": validation,
            "confidence": float(regime["avg_confidence"] * agreement),
        }