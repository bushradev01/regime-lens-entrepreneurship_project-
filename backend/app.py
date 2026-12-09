# app.py

import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from utils.data_loader import load_clustering_results
from utils.visualizer import MarketVisualizer

from agents.regime_agent import RegimeAgent
from agents.technical_agent import TechnicalAgent
from agents.explanation_agent import ExplanationAgent
from agents.synthesis_agent import SynthesisAgent

BASE = Path(__file__).parent

# -----------------------------
# PAGE CONFIG
# -----------------------------
st.set_page_config(page_title="Agentic Market Regime Demo", layout="wide")
st.title("Agentic Market Regime Analysis")
st.caption("Autoencoder → Fuzzy Clustering → Multi-Agent → LLM Explanation")

# -----------------------------
# LOAD DATA (the two Colab files)
# -----------------------------
@st.cache_data
def load_data():
    return load_clustering_results(
        str(BASE / "data" / "analyzed_stock_regimes.csv"),
        str(BASE / "data" / "stock_ai_artifacts.pkl"),
    )

try:
    data = load_data()
except FileNotFoundError as e:
    st.error(f"Data file not found: {e}. Put analyzed_stock_regimes.csv and "
             f"stock_ai_artifacts.pkl inside the 'data' folder.")
    st.stop()

# -----------------------------
# JSON SAFETY (EXPORT ONLY)
# -----------------------------
def make_json_safe(obj):
    import numpy as np

    if isinstance(obj, pd.DataFrame):
        return obj.reset_index().to_dict(orient="records")
    if isinstance(obj, pd.Series):
        return obj.reset_index().to_dict(orient="records")
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    if isinstance(obj, dict):
        return {k: make_json_safe(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [make_json_safe(v) for v in obj]
    if isinstance(obj, (np.floating,)):
        return float(obj)
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.bool_,)):
        return bool(obj)
    return obj

def without_frames(d: dict) -> dict:
    """Hide DataFrames/Series when showing a result as JSON."""
    return {k: v for k, v in d.items() if k not in ("price_data", "rolling_volatility")}

# -----------------------------
# SIDEBAR CONTROLS
# -----------------------------
st.sidebar.header("Analysis Controls")

cluster_id = st.sidebar.selectbox("Select Regime (Cluster)", range(data["optimal_clusters"]))
ticker = st.sidebar.selectbox("Ticker for Technical Validation", data["tickers"])

if data["artifacts_loaded"]:
    st.sidebar.success("Model artifacts loaded")
else:
    st.sidebar.info("Model artifacts not loaded (dashboard still works)")

# -----------------------------
# GLOBAL VISUALIZATIONS
# -----------------------------
st.subheader("Clustering Overview")

col1, col2 = st.columns(2)

with col1:
    st.pyplot(MarketVisualizer.plot_cluster_distribution(data))

with col2:
    if "latent_pca" in data:
        st.plotly_chart(MarketVisualizer.plot_latent_space(data, interactive=True),
                        use_container_width=True)
    else:
        seq = data["sequence_info"]
        if {"pred_5d_return", "pred_5d_vol"}.issubset(seq.columns):
            fig = px.scatter(
                seq, x="pred_5d_vol", y="pred_5d_return",
                color=seq["regime_cluster"].astype(str),
                title="Regimes: predicted 5-day volatility vs return",
                labels={"pred_5d_vol": "Predicted 5d volatility",
                        "pred_5d_return": "Predicted 5d return", "color": "Cluster"},
                opacity=0.6, hover_data=["ticker"],
            )
            st.plotly_chart(fig, use_container_width=True)

st.subheader("Regime Summary")
st.dataframe(data["cluster_stats"], use_container_width=True, hide_index=True)

with st.expander(f"Regime timeline for {ticker}"):
    timeline = MarketVisualizer.plot_regime_timeline(data, ticker)
    if timeline is not None:
        st.pyplot(timeline)
    else:
        st.write("No sequences found for this ticker.")

# -----------------------------
# AGENT EXECUTION  (order: Regime -> Technical -> Explanation -> Synthesis)
# -----------------------------
st.subheader("Agentic Interpretation")

if st.button("Run Agent Pipeline"):
    with st.spinner("Running agents..."):

        # 1) Regime agent
        regime_output = RegimeAgent().analyze({
            "cluster_id": cluster_id,
            "cluster_assignments": data["cluster_assignments"],
            "confidence_scores": data["confidence_scores"],
            "membership_matrix": data["membership_probs"],
            "cluster_volatility": data["cluster_volatility"][cluster_id],
            "all_cluster_volatility": data["cluster_volatility"],
        })

        # 2) Technical agent
        technical_output = TechnicalAgent().analyze({
            "regime": regime_output,
            "ticker": ticker,
        })

        # 3) Explanation agent
        explanation_output = ExplanationAgent().analyze({
            "regime": regime_output,
            "technical": technical_output,
        })

        # 4) Synthesis agent
        synthesis_output = SynthesisAgent().analyze({
            "regime": regime_output,
            "technical": technical_output,
        })

        st.session_state["agent_results"] = {
            "final": synthesis_output,
            "regime": regime_output,
            "technical": technical_output,
            "explanation": explanation_output,
        }
        st.session_state["llm_text"] = None

# -----------------------------
# OUTPUT DISPLAY
# -----------------------------
if "agent_results" in st.session_state:
    results = st.session_state["agent_results"]
    final = results["final"]
    tech = results["technical"]

    st.markdown("## Final Market Regime Assessment")
    st.success(f"**{final['final_assessment']}** (Confidence: {final['confidence']:.2f})")

    if tech.get("error"):
        st.warning(f"Live market data unavailable for {tech['ticker']}: {tech['error']}")

    st.divider()
    col1, col2 = st.columns(2)

    with col1:
        st.markdown("### 1. Regime Agent")
        st.json(results["regime"])

        st.markdown("### 2. Technical Agent")
        st.json(without_frames(tech))

        if "price_data" in tech:
            st.markdown("#### Live Technical Validation")
            fig = MarketVisualizer.plot_technical_validation(
                price_data=tech["price_data"],
                volatility=tech["rolling_volatility"],
                threshold=0.02,
                ticker=tech["ticker"],
            )
            st.pyplot(fig)

    with col2:
        st.markdown("### 3. Explanation Agent")
        st.markdown("**Base explanation:**")
        st.write(results["explanation"]["base_explanation"])

        if st.button("Generate LLM Explanation"):
            with st.spinner("Asking the LLM..."):
                st.session_state["llm_text"] = ExplanationAgent()._call_llm(
                    results["explanation"]["llm_prompt"])

        if st.session_state.get("llm_text"):
            st.markdown("**LLM explanation:**")
            st.write(st.session_state["llm_text"])

        st.markdown("### 4. Synthesis Agent")
        st.json(final)

# -----------------------------
# EXPORTS
# -----------------------------
st.subheader("Exports")

if "agent_results" not in st.session_state:
    st.info("Run the agent pipeline to enable exports.")
else:
    results = st.session_state["agent_results"]
    now = datetime.now(timezone.utc).isoformat()

    col_a, col_b = st.columns(2)

    with col_a:
        st.markdown("### Structured Agent Output")
        export_agent = {
            "metadata": {"generated_at": now, "cluster_id": cluster_id, "ticker": ticker},
            "final_assessment": results["final"],
            "regime": results["regime"],
            "technical": without_frames(results["technical"]),
        }
        st.download_button(
            "Download Agent JSON",
            data=json.dumps(make_json_safe(export_agent), indent=2, default=str),
            file_name=f"agent_output_cluster_{cluster_id}.json",
            mime="application/json",
        )

    with col_b:
        st.markdown("### LLM Context Export")
        export_llm = {
            "metadata": {"generated_at": now},
            "context": results["final"],
            "explanation": results["explanation"]["base_explanation"],
        }
        st.download_button(
            "Download LLM JSON",
            data=json.dumps(make_json_safe(export_llm), indent=2, default=str),
            file_name=f"llm_context_cluster_{cluster_id}.json",
            mime="application/json",
        )