# C:\Users\Dell\OneDrive\Documents\AI\agents\explanation_agent.py

import os
from dotenv import load_dotenv
from .base_agent import BaseAgent

load_dotenv()

GROK_API_KEY = os.getenv("GROK_API_KEY")

class ExplanationAgent(BaseAgent):
    """
    Produces grounded natural-language explanations using an LLM,
    conditioned on regime + technical agent outputs.
    """

    def __init__(self):
        super().__init__(
            "ExplanationAgent",
            "Produces LLM-backed natural language explanations"
        )

    def _build_prompt(self, regime: dict, technical: dict) -> str:
        return f"""
You are a market regime analysis agent.

Regime analysis:
- Regime type: {regime['regime_type']}
- Average confidence: {regime['avg_confidence']:.2f}
- Interpretation: {regime['interpretation']}

Technical validation:
- Ticker: {technical['ticker']}
- Volatility: {technical['current_volatility']:.4f}
- Price change (%): {technical['price_change_pct']:.2f}
- Agrees with regime: {technical['agrees_with_regime']}

Task:
Explain the current market regime clearly and concisely.
Highlight risks and stability.
Avoid trading advice.
"""

    def _call_llm(self, prompt: str) -> str:
        if not GROK_API_KEY:
            return "GROK_API_KEY not found. LLM explanation unavailable."

        try:
            from groq import Groq
            client = Groq(api_key=GROK_API_KEY)

            response = client.chat.completions.create(
               model="openai/gpt-oss-20b",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.4,
                max_tokens=512,
                top_p=1
            )

            return response.choices[0].message.content.strip()

        except Exception as e:
            return f"LLM call failed: {str(e)}"

    def analyze(self, context: dict) -> dict:
        regime = context["regime"]
        technical = context["technical"]

        base_explanation = (
            f"Market regime identified as {regime['regime_type']} "
            f"with average confidence {regime['avg_confidence']:.2f}. "
            f"Technical validation using {technical['ticker']} "
            f"{'supports' if technical['agrees_with_regime'] else 'does not support'} "
            f"this classification."
        )

        prompt = self._build_prompt(regime, technical)

        return {
            "agent": self.name,
            "cluster_id": regime["cluster_id"],
            "regime_type": regime["regime_type"],
            "confidence": regime["avg_confidence"],
            "base_explanation": base_explanation,
            "llm_prompt": prompt
        }
