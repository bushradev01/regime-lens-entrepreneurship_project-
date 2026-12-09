
# agents/explanation_agent.py  (AGENT 3)

import os
from dotenv import load_dotenv
from .base_agent import BaseAgent

load_dotenv()

# Accepts either spelling in the .env file
GROK_API_KEY = os.getenv("GROK_API_KEY") or os.getenv("GROQ_API_KEY")


class ExplanationAgent(BaseAgent):
    """Produces grounded natural-language explanations using an LLM."""

    def __init__(self):
        super().__init__(
            "ExplanationAgent",
            "Produces LLM-backed natural language explanations"
        )

    def _build_prompt(self, regime: dict, technical: dict) -> str:
        if technical.get("error"):
            tech_block = (
                f"- Ticker: {technical['ticker']}\n"
                f"- Live technical validation was unavailable ({technical['error']})"
            )
        else:
            tech_block = (
                f"- Ticker: {technical['ticker']}\n"
                f"- Daily volatility: {technical['current_volatility']:.4f}\n"
                f"- Price change over lookback (%): {technical['price_change_pct']:.2f}\n"
                f"- Agrees with regime: {technical['agrees_with_regime']}"
            )

        return f"""
You are a market regime analysis agent.

Regime analysis:
- Regime type: {regime['regime_type']}
- Average confidence: {regime['avg_confidence']:.2f}
- Interpretation: {regime['interpretation']}

Technical validation:
{tech_block}

Task:
Explain the current market regime clearly and concisely.
Highlight risks and stability.
Avoid trading advice.
"""

    def _call_llm(self, prompt: str) -> str:
        if not GROK_API_KEY:
            return "API key not found. Add GROK_API_KEY=... to your .env file and restart."

        try:
            from groq import Groq

            client = Groq(api_key=GROK_API_KEY)

            response = client.chat.completions.create(
                model="openai/gpt-oss-20b",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.4,
                max_tokens=512,
                top_p=1,
            )

            return response.choices[0].message.content.strip()

        except Exception as e:  # noqa: BLE001
            return f"LLM call failed: {e}"

    def analyze(self, context: dict) -> dict:
        regime = context["regime"]
        technical = context["technical"]

        if technical.get("error"):
            tech_text = (
                "Live technical validation was unavailable, "
                "so the regime is unconfirmed."
            )
        else:
            verdict = (
                "supports"
                if technical["agrees_with_regime"]
                else "does not support"
            )
            tech_text = (
                f"Technical validation using {technical['ticker']} "
                f"{verdict} this classification."
            )

        base_explanation = (
            f"Market regime identified as {regime['regime_type']} "
            f"with average confidence {regime['avg_confidence']:.2f}. "
            f"{tech_text}"
        )

        return {
            "agent": self.name,
            "cluster_id": regime["cluster_id"],
            "regime_type": regime["regime_type"],
            "confidence": regime["avg_confidence"],
            "base_explanation": base_explanation,
            "llm_prompt": self._build_prompt(regime, technical),
        }
