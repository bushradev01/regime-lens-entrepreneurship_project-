# check_all.py  -  put this in the project root (next to app.py) and run:  python check_all.py
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)
sys.path.insert(0, ROOT)

try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception:
    pass

import logging
for _n in ("streamlit", "yfinance"):
    logging.getLogger(_n).setLevel(logging.ERROR)

S = {}          # shared results between checks
COUNT = {"OK": 0, "WARN": 0, "FAIL": 0, "SKIP": 0}


def show(status, name, detail=""):
    COUNT[status] += 1
    print(f"[{status:4}] {name}" + (f"  ->  {detail}" if detail else ""))


def check(name, fn, warn_only=False):
    try:
        show("OK", name, fn() or "")
        return True
    except Exception as e:  # noqa: BLE001
        show("WARN" if warn_only else "FAIL", name, f"{type(e).__name__}: {e}")
        return False


def files():
    need = ["app.py", "data/analyzed_stock_regimes.csv", "data/stock_ai_artifacts.pkl",
            "utils/data_loader.py", "utils/visualizer.py", "agents/base_agent.py",
            "agents/regime_agent.py", "agents/technical_agent.py",
            "agents/explanation_agent.py", "agents/synthesis_agent.py"]
    missing = [p for p in need if not os.path.exists(p)]
    if missing:
        raise FileNotFoundError("missing " + ", ".join(missing))
    return f"all {len(need)} files found"


def packages():
    import importlib
    names = ["streamlit", "pandas", "numpy", "matplotlib", "plotly", "seaborn",
             "sklearn", "yfinance", "groq", "dotenv"]
    missing, vers = [], []
    for n in names:
        try:
            m = importlib.import_module(n)
            vers.append(f"{n} {getattr(m, '__version__', '')}".strip())
        except Exception:
            missing.append(n)
    if missing:
        raise ImportError("not installed: " + ", ".join(missing) + "  (run: python -m pip install -r requirements.txt)")
    return f"{len(names)} packages import fine"


def yf_version():
    import yfinance as yf
    ver = getattr(yf, "__version__", "0")
    parts = tuple(int(x) for x in ver.split(".")[:3] if x.isdigit())
    if parts < (0, 2, 54):
        raise RuntimeError(f"yfinance {ver} is too old for Yahoo today. Run: python -m pip install --upgrade yfinance")
    return f"yfinance {ver}"


def load_data():
    from utils.data_loader import load_clustering_results
    d = load_clustering_results("data/analyzed_stock_regimes.csv", "data/stock_ai_artifacts.pkl")
    S["d"] = d
    return (f"{len(d['sequence_info']):,} sequences, {d['optimal_clusters']} regimes, "
            f"{len(d['tickers'])} tickers")


def artifacts():
    d = S["d"]
    if not d["artifacts_loaded"]:
        raise RuntimeError(f"{d['artifacts_error']}  (optional: the app works without it)")
    return "model artifacts loaded"


def regime_agent():
    from agents.regime_agent import RegimeAgent
    d, out = S["d"], []
    S["regimes"] = {}
    for c in range(d["optimal_clusters"]):
        r = RegimeAgent().analyze({
            "cluster_id": c, "cluster_assignments": d["cluster_assignments"],
            "confidence_scores": d["confidence_scores"], "membership_matrix": d["membership_probs"],
            "cluster_volatility": d["cluster_volatility"][c],
            "all_cluster_volatility": d["cluster_volatility"]})
        if r["regime_type"] == "UNKNOWN":
            raise ValueError(f"cluster {c} is empty")
        S["regimes"][c] = r
        out.append(f"{c}={r['regime_type']}")
    return ", ".join(out)


def technical_agent():
    from agents.technical_agent import TechnicalAgent
    d = S["d"]
    ticker = d["tickers"][0]
    t = TechnicalAgent().analyze({"regime": S["regimes"][0], "ticker": ticker})
    S["tech"] = t
    if t.get("error"):
        raise RuntimeError(f"no live prices for {ticker}: {t['error']}  (website falls back to stored history)")
    return f"{ticker}: live daily volatility {t['current_volatility']:.2%}, {len(t['price_data'])} days of prices"


def explanation_agent():
    from agents.explanation_agent import ExplanationAgent
    e = ExplanationAgent().analyze({"regime": S["regimes"][0], "technical": S["tech"]})
    assert e["base_explanation"] and e["llm_prompt"]
    return "base explanation and LLM prompt built"


def api_key():
    key = os.getenv("GROK_API_KEY") or os.getenv("GROQ_API_KEY")
    if not key:
        raise RuntimeError("no key found. Create .env in the project root with GROK_API_KEY=your_key")
    return f"key found ({len(key)} characters)"


def llm_call():
    from agents.explanation_agent import ExplanationAgent
    text = ExplanationAgent()._call_llm("Reply with exactly one word: ready")
    if text.startswith(("LLM call failed", "API key not found")):
        raise RuntimeError(text[:160])
    return f"model replied: {text[:40]!r}"


def synthesis_agent():
    from agents.synthesis_agent import SynthesisAgent
    d, out = S["d"], []
    for c, r in S["regimes"].items():
        s = SynthesisAgent().analyze({"regime": r, "technical": S["tech"]})
        assert 0 <= s["confidence"] <= 1
        out.append(f"{c}:{s['technical_validation']}")
    return "verdicts " + ", ".join(out)


def streamlit_app():
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(os.path.join(ROOT, "app.py"), default_timeout=120).run()
    if at.exception:
        raise RuntimeError("page failed to load: " + str(at.exception[0].value)[:200])
    at.button[0].click().run()          # "Run Agent Pipeline"
    if at.exception:
        raise RuntimeError("pipeline failed: " + str(at.exception[0].value)[:200])
    return "page loads and the Run Agent Pipeline button works"


def backend():
    if not os.path.exists("main.py"):
        show("SKIP", "13. Website backend (FastAPI)", "backend folder not added yet")
        return None
    import main as b
    assert len(b.overview()["clusters"]) == b.K
    out = b.analyze(b.Req(cluster_id=0, ticker=b.DATA["tickers"][0]))
    return f"/api/overview and /api/analyze work (source: {out['source']})"


print(f"\nChecking project in: {ROOT}\n")
if check("1. Project files exist", files):
    check("2. Python packages installed", packages)
    check("3. yfinance version is recent", yf_version, warn_only=True)
    if check("4. Data loader reads the 2 Colab files", load_data):
        check("5. Model artifacts (.pkl) readable", artifacts, warn_only=True)
        if check("6. Agent 1 - Regime Agent (every regime)", regime_agent):
            check("7. Agent 2 - Technical Agent (live prices)", technical_agent, warn_only=True)
            S.setdefault("tech", {"ticker": "n/a", "error": "skipped", "current_volatility": 0.0,
                                  "price_change_pct": 0.0, "agrees_with_regime": False,
                                  "agreement_score": 0.5})
            check("8. Agent 3 - Explanation Agent (text + prompt)", explanation_agent)
            check("9. Groq API key in .env", api_key, warn_only=True)
            check("10. Groq LLM call works", llm_call, warn_only=True)
            check("11. Agent 4 - Synthesis Agent (every regime)", synthesis_agent)
        check("12. Streamlit app runs end to end", streamlit_app)
        r = None
        try:
            r = backend()
        except Exception as e:  # noqa: BLE001
            show("FAIL", "13. Website backend (FastAPI)", f"{type(e).__name__}: {e}")
        else:
            if r:
                show("OK", "13. Website backend (FastAPI)", r)

print(f"\nSummary: {COUNT['OK']} OK, {COUNT['WARN']} warnings, {COUNT['FAIL']} failed, {COUNT['SKIP']} skipped")
print("OK = works.  WARN = works but something to improve.  FAIL = must be fixed first.")
sys.exit(1 if COUNT["FAIL"] else 0)
