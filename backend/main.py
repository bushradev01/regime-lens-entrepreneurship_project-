# backend/main.py  -  run from the project root:  uvicorn backend.main:app --reload --port 8000
import math
from pathlib import Path

import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from utils.data_loader import load_clustering_results
from agents.regime_agent import RegimeAgent
from agents.technical_agent import TechnicalAgent
from agents.explanation_agent import ExplanationAgent
from agents.synthesis_agent import SynthesisAgent

ROOT = Path(__file__).resolve().parent
DATA = load_clustering_results(str(ROOT / "data" / "analyzed_stock_regimes.csv"),
                               str(ROOT / "data" / "stock_ai_artifacts.pkl"))
DF, VOLS, K = DATA["sequence_info"], DATA["cluster_volatility"], DATA["optimal_clusters"]

# Name each cluster by its volatility rank: lowest = calm, highest = turbulent
_order = sorted(range(K), key=lambda c: VOLS[c])
NAMES = {c: ("CALM_MARKET" if r == 0 else "VOLATILE_MARKET" if r == K - 1 else "TRANSITIONAL_MARKET")
         for r, c in enumerate(_order)}
SAY = {"CALM_MARKET": "calm", "TRANSITIONAL_MARKET": "in-between", "VOLATILE_MARKET": "turbulent"}

app = FastAPI(title="Regime Lens API")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173"],
                   allow_methods=["*"], allow_headers=["*"])


class Req(BaseModel):
    cluster_id: int
    ticker: str


def clean(o):
    """Make anything JSON safe (NaN, numpy numbers)."""
    if isinstance(o, dict):
        return {k: clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [clean(v) for v in o]
    if isinstance(o, float):
        return None if (math.isnan(o) or math.isinf(o)) else o
    if hasattr(o, "item"):
        return clean(o.item())
    return o


def dataset_fallback(regime, ticker, err):
    """Used when Yahoo Finance is unreachable: validate with the dataset's own recent volatility."""
    sub = DF[DF.ticker == ticker].sort_values("end_date")
    vol = float(sub.tail(20)["fwd_5d_vol"].mean()) if len(sub) else 0.0
    low, high = TechnicalAgent.VOL_BANDS.get(regime["regime_type"], (0, 10))
    ok = bool(low <= vol < high)
    tech = {"agent": "Market Validator", "ticker": ticker, "current_volatility": vol,
            "price_change_pct": 0.0, "agrees_with_regime": ok, "agreement_score": 0.8 if ok else 0.3,
            "suggests_discussion": not ok, "reason": f"Dataset volatility {vol:.2%}",
            "note": f"Live prices unavailable ({err}). Used stored history instead."}
    tail = sub.tail(120)
    series = {"price": [], "vol": [{"date": d.strftime("%Y-%m-%d"), "v": float(v)}
                                   for d, v in zip(tail.end_date, tail.fwd_5d_vol)]}
    return tech, series


DESC = {"CALM_MARKET": "Calm means prices drift gently and big surprises are rare.",
        "TRANSITIONAL_MARKET": "In-between means the market is changing mood and could go either way.",
        "VOLATILE_MARKET": "Turbulent means prices swing a lot and surprises are common."}


def stories(regime, tech, final, expl, source, band, ticker):
    """Detailed, plain-English account of what each agent did (shown on the page and in reports)."""
    rt, lo, hi = regime["regime_type"], band[0] * 100, band[1] * 100
    word = SAY.get(rt, "unclassified")
    exp = f"up to {hi:.1f}%" if lo == 0 else f"more than {lo:.1f}%" if rt == "VOLATILE_MARKET" else f"{lo:.1f}% to {hi:.1f}%"
    conf, vol = regime["avg_confidence"] * 100, (regime["cluster_volatility"] or 0) * 100
    v, ok = tech["current_volatility"] * 100, tech["agrees_with_regime"]
    where = "live prices from Yahoo Finance" if source == "live" else "stored history, because live prices were unavailable"
    judge = {"agrees": f"Both checks agree: the AI's label matches what {ticker} is doing, so confidence stays high.",
             "conflicts": f"The two checks disagree: the AI says {word}, but {ticker} is not behaving that way right now. I lowered the confidence, so treat this result with extra care.",
             "unavailable": "I could not confirm the label with live prices, so this result rests on the AI's history alone."}[final["technical_validation"]]
    return [
        ["Mood Finder (Regime Detective)", f"I studied {regime['reason'].split()[0]} past periods and sorted them into groups that behave alike. This group is the {word} one. {DESC.get(rt, '')} Stocks in this group typically moved about {vol:.1f}% a day. ('Volatility' simply means how much a price jumps up and down from one day to the next.) On average the AI is {conf:.0f}% sure these periods belong together."],
        ["Price Checker (Market Validator)", f"I looked at {ticker} using {where}. It moves about {v:.2f}% a day. In a {word} mood we would normally expect {exp} a day, so it {'fits' if ok else 'does not fit'}. This is a reality check: it tests whether the AI's label matches what the stock is doing now."],
        ["Plain-English Writer (Explanation Agent)", f"I turn the numbers into one sentence anyone can read: {expl['base_explanation']} Press the EXPLAIN button at the top of the demo for a longer, friendlier explanation."],
        ["Final Judge (Synthesis Agent)", f"{judge} The final confidence is the AI's confidence ({conf:.0f}%) multiplied by how well live prices agreed ({tech['agreement_score'] * 100:.0f}%), which gives {final['confidence'] * 100:.0f}%."]]


def run_pipeline(cluster_id: int, ticker: str, as_of=None):
    if not 0 <= cluster_id < K or ticker not in DATA["tickers"]:
        raise HTTPException(400, "Unknown regime or ticker")
    # Order: Regime -> Technical -> Explanation -> Synthesis
    regime = RegimeAgent().analyze({
        "cluster_id": cluster_id, "cluster_assignments": DATA["cluster_assignments"],
        "confidence_scores": DATA["confidence_scores"], "membership_matrix": DATA["membership_probs"],
        "cluster_volatility": VOLS[cluster_id], "all_cluster_volatility": VOLS})
    tech = TechnicalAgent().analyze({"regime": regime, "ticker": ticker, "as_of": as_of})
    source = "live"
    if tech.get("error"):
        tech, series = dataset_fallback(regime, ticker, tech["error"])
        source = "dataset"
    else:
        series = {"price": [{"date": i.strftime("%Y-%m-%d"), "v": float(v)}
                            for i, v in tech["price_data"]["Close"].items()],
                  "vol": [{"date": i.strftime("%Y-%m-%d"), "v": None if pd.isna(v) else float(v)}
                          for i, v in tech["rolling_volatility"].items()]}
        tech = {k: v for k, v in tech.items() if k not in ("price_data", "rolling_volatility")}
    expl = ExplanationAgent().analyze({"regime": regime, "technical": tech})
    final = SynthesisAgent().analyze({"regime": regime, "technical": tech})
    low, high = TechnicalAgent.VOL_BANDS.get(regime["regime_type"], (0, 10))
    word = SAY.get(regime["regime_type"], "unclassified")
    plain = (f"Stretches of history in this group are {word}: stocks typically moved about "
             f"{(regime['cluster_volatility'] or 0) * 100:.1f}% a day. The AI is "
             f"{regime['avg_confidence'] * 100:.0f}% sure, on average, that these periods belong together. "
             f"Recent {ticker} swings of about {tech['current_volatility'] * 100:.1f}% a day "
             f"{'fit' if tech['agrees_with_regime'] else 'do not fit'} this mood.")
    return {"regime": regime, "technical": tech, "explanation": expl, "final": final,
            "series": series, "source": source, "band": [low, min(high, 0.06)], "plain": plain,
            "stories": stories(regime, tech, final, expl, source, [low, min(high, 0.06)], ticker)}


@app.get("/api/health")
def health():
    return {"ok": True, "sequences": len(DF), "clusters": K,
            "artifacts_loaded": DATA["artifacts_loaded"], "artifacts_error": DATA["artifacts_error"]}


@app.get("/api/overview")
def overview():
    clusters = []
    for c in range(K):
        sub = DF[DF.regime_cluster == c]
        clusters.append({"id": c, "regime": NAMES[c], "sequences": len(sub), "share": len(sub) / len(DF),
                         "avg_confidence": sub.regime_confidence.mean(), "avg_daily_vol": VOLS[c],
                         "avg_pred_return": sub.pred_5d_return.mean()})
    s = DF.sample(min(1200, len(DF)), random_state=1)
    pts = [{"x": r.pred_5d_vol, "y": r.pred_5d_return, "c": int(r.regime_cluster)} for r in s.itertuples()]
    return clean({"clusters": clusters, "points": pts, "tickers": DATA["tickers"], "total": len(DF)})


@app.get("/api/timeline")
def timeline(ticker: str):
    sub = DF[DF.ticker == ticker].sort_values("end_date")
    if sub.empty:
        raise HTTPException(404, "Unknown ticker")
    sub = sub.iloc[::max(1, len(sub) // 400)]
    return clean([{"date": d.strftime("%Y-%m-%d"), "cluster": int(c)}
                  for d, c in zip(sub.end_date, sub.regime_cluster)])


@app.post("/api/analyze")
def analyze(req: Req):
    return clean(run_pipeline(req.cluster_id, req.ticker))


import time  # noqa: E402

_MKT = {"t": 0, "d": []}
RANK = _order  # cluster ids from calmest to most turbulent


class DReq(BaseModel):
    ticker: str
    date: str | None = None


def live_membership(ticker, rv5):
    """Fuzzy memberships from where the last 5 days of swings rank in the stock's own history."""
    ref = DF.loc[DF.ticker == ticker, "fwd_5d_vol"].dropna()
    p = float((ref <= rv5).mean()) if len(ref) else 0.5
    d = [abs(p - c) + 1e-3 for c in (1 / 6, 0.5, 5 / 6)]
    u = [1 / sum((d[i] / d[j]) ** 5 for j in range(3)) for i in range(3)]  # fuzzifier m = 1.4
    memb = [0.0] * K
    for i, cid in enumerate(RANK[:3]):
        memb[cid] = u[i]
    return RANK[max(range(3), key=lambda i: u[i])], memb, p


def enrich(out, ticker):
    """Add stock-specific detail to the Regime and Technical agent explanations."""
    d, t, st, cid = out["diag"], out["technical"], out["stories"], out["regime"]["cluster_id"]
    word = lambda c: SAY.get(NAMES[c], "")
    if d["mode"] == "historical":
        f, r, p = d["forecast"], d["realized"], d["previous"]
        extra = (f" For the window ending {d['as_of']}, the AI gave {ticker} a {d['confidence'] * 100:.0f}% score for this mood. "
                 f"It forecast a {f['vol'] * 100:.2f}% daily swing and the real figure turned out to be {r['vol'] * 100:.2f}%.")
        if p:
            extra += (f" The window before it was {word(p['cluster'])} ({p['confidence'] * 100:.0f}% sure), "
                      f"so the mood {'stayed the same' if p['cluster'] == cid else 'changed'}.")
    else:
        extra = (f" This is a live estimate: over the last 5 days {ticker}'s swings were bigger than {d['percentile'] * 100:.0f}% "
                 f"of its own history, which places it in the {word(cid)} group with {d['confidence'] * 100:.0f}% confidence.")
    st[0][1] += extra
    i = t.get("indicators")
    if i:
        rsi = ("overbought, meaning the price may have risen too fast" if i["rsi14"] > 70
               else "oversold, meaning the price may have fallen too fast" if i["rsi14"] < 30 else "balanced")
        up = i["macd_state"] == "Bullish"
        st[1][1] += (f" Technical readings for {ticker}: RSI-14 is {i['rsi14']:.0f} ({rsi}). MACD is {i['macd_state'].lower()}, "
                     f"so recent momentum is {'upward' if up else 'downward'}. ATR is {i['atr_pct'] * 100:.1f}% of the price, its typical daily range. "
                     f"Bollinger width is {i['bollinger_width'] * 100:.1f}%, showing how wide the price channel is, "
                     f"and the worst fall in the last 30 days was {abs(i['max_drawdown_30d']) * 100:.1f}%.")


def diagnose_core(ticker, date=None):
    if ticker not in DATA["tickers"]:
        raise HTTPException(400, "Unknown ticker")
    try:
        when = pd.Timestamp(date) if date else None
    except Exception:
        raise HTTPException(400, "Use the date format YYYY-MM-DD")
    sub = DF[DF.ticker == ticker].sort_values("end_date")
    row = None
    if when is not None and len(sub):
        r0 = sub.loc[(sub.end_date - when).abs().idxmin()]
        if abs((r0.end_date - when).days) <= 20:
            row = r0
    if row is not None:
        prev = sub[sub.end_date < row.end_date].tail(1)
        end = row.end_date.strftime("%Y-%m-%d")
        cid = int(row.regime_cluster)
        diag = {"mode": "historical", "window": [row.start_date.strftime("%Y-%m-%d"), end], "as_of": end,
                "confidence": float(row.regime_confidence), "membership": DATA["membership_probs"][row.name].tolist(),
                "forecast": {"ret": row.pred_5d_return, "vol": row.pred_5d_vol},
                "realized": {"ret": row.fwd_5d_return, "vol": row.fwd_5d_vol},
                "previous": None if prev.empty else {"cluster": int(prev.regime_cluster.iloc[0]),
                                                     "confidence": float(prev.regime_confidence.iloc[0])}}
        out = run_pipeline(cid, ticker, end)
    else:
        probe = TechnicalAgent().analyze({"regime": {"regime_type": "CALM_MARKET"}, "ticker": ticker, "as_of": date})
        if probe.get("error"):
            raise HTTPException(503, f"Could not load Yahoo Finance prices for {ticker}: {probe['error']}")
        cid, memb, p = live_membership(ticker, probe["indicators"]["realized_5d_vol"])
        diag = {"mode": "live", "window": [None, probe["last_date"]], "as_of": probe["last_date"],
                "confidence": max(memb), "membership": memb, "percentile": p}
        out = run_pipeline(cid, ticker, date)
    out["diag"] = diag
    enrich(out, ticker)
    return out


@app.get("/api/diagnose")
def diagnose(ticker: str, date: str | None = None):
    return clean(diagnose_core(ticker, date))


@app.get("/api/market-today")
def market_today():
    if time.time() - _MKT["t"] > 300:
        import yfinance as yf
        res = []
        for sym, nm in [("^GSPC", "S&P 500"), ("^IXIC", "Nasdaq"), ("^VIX", "VIX fear index")]:
            try:
                h = yf.Ticker(sym).history(period="7d")["Close"].dropna()
                res.append({"name": nm, "price": float(h.iloc[-1]), "change": float(h.iloc[-1] / h.iloc[-2] - 1),
                            "date": h.index[-1].strftime("%Y-%m-%d")})
            except Exception:
                pass
        _MKT.update(t=time.time(), d=res)
    return _MKT["d"]



# Clustering quality from the final Colab training run. Edit these if your Colab output differs.
TRAINING = {"fpc": 0.7307, "silhouette": 0.2315}


@app.get("/api/model-card")
def model_card():
    """Real forecast-quality numbers, measured from the exported results file."""
    import numpy as np
    d = DF.dropna(subset=["pred_5d_return", "fwd_5d_return", "pred_5d_vol", "fwd_5d_vol"])

    def block(g):
        return {"n": len(g), "direction": float((np.sign(g.pred_5d_return) == np.sign(g.fwd_5d_return)).mean()),
                "vol_corr": float(g.pred_5d_vol.corr(g.fwd_5d_vol)), "ret_corr": float(g.pred_5d_return.corr(g.fwd_5d_return)),
                "vol_error": float((g.pred_5d_vol - g.fwd_5d_vol).abs().mean()),
                "vol_baseline_error": float((g.fwd_5d_vol - g.fwd_5d_vol.mean()).abs().mean())}

    splits = {str(n): block(g) for n, g in d.groupby("split")} if "split" in d else {"all": block(d)}
    moods = [{"regime": NAMES[c], "n": int((d.regime_cluster == c).sum()),
              "real_vol": float(d[d.regime_cluster == c].fwd_5d_vol.mean())} for c in range(K)]
    return clean({"splits": splits, "moods": moods, "training": TRAINING, "stocks": len(DATA["tickers"]), "windows": len(DF)})


# ---------- Reviews (saved in backend/data/reviews.json) ----------
import json as _json  # noqa: E402
import threading  # noqa: E402
from datetime import datetime as _dt  # noqa: E402

_REV_FILE = ROOT / "data" / "reviews.json"
_REV_LOCK = threading.Lock()


class ReviewReq(BaseModel):
    rating: int
    text: str
    name: str | None = None


def _load_reviews():
    try:
        return _json.loads(_REV_FILE.read_text(encoding="utf-8"))
    except Exception:
        return []


@app.get("/api/reviews")
def reviews():
    items = _load_reviews()
    n = len(items)
    return {"count": n, "average": round(sum(r["rating"] for r in items) / n, 2) if n else None,
            "distribution": {str(s): sum(1 for r in items if r["rating"] == s) for s in range(1, 6)},
            "items": items[::-1][:30]}


@app.post("/api/reviews")
def add_review(req: ReviewReq):
    text = " ".join(req.text.split())[:600]
    name = " ".join((req.name or "").split())[:40] or "Anonymous"
    if not 1 <= req.rating <= 5:
        raise HTTPException(400, "Please choose a rating from 1 to 5 stars.")
    if len(text) < 5:
        raise HTTPException(400, "Please write a few words about your experience.")
    with _REV_LOCK:
        items = _load_reviews()
        if len(items) >= 2000:
            raise HTTPException(400, "The review limit has been reached.")
        items.append({"name": name, "rating": req.rating, "text": text, "date": _dt.now().strftime("%Y-%m-%d")})
        _REV_FILE.write_text(_json.dumps(items, indent=2), encoding="utf-8")
    return {"ok": True}


SYSTEM = ("You are a patient teacher who explains markets to complete beginners in simple, friendly language. "
          "You never give buy or sell advice.")


def rich_prompt(out, ticker):
    r, t, f = out["regime"], out["technical"], out["final"]
    return f"""Write a clear, friendly explanation for a complete beginner who knows nothing about finance.

Facts:
- Stock checked: {ticker}
- Market mood: {SAY.get(r['regime_type'], 'unclassified')} ({r['interpretation']})
- Typical daily price swing in this mood: {(r['cluster_volatility'] or 0) * 100:.2f}%
- Recent daily price swing of {ticker}: {t['current_volatility'] * 100:.2f}%
- Do live prices agree with the AI: {f['technical_validation']}
- Overall confidence: {f['confidence'] * 100:.0f}%

Rules:
- Use Markdown: short headings (##), short paragraphs, bullet lists, **bold** for key terms and *italics* for examples.
- Do not use tables.
- Use everyday words and explain any finance word the first time you use it.
- Use exactly these headings in order: "## What is happening", "## What the numbers mean", "## How sure are we?", "## What this does NOT mean", "## Simple takeaway".
- Compare the market to weather to make it easy to picture.
- Never give buy or sell advice."""


def ask_llm(prompt: str) -> str:
    import os
    key = os.getenv("GROK_API_KEY") or os.getenv("GROQ_API_KEY")
    if not key:
        return "API key not found. Add GROK_API_KEY=... to the .env file and restart the backend."
    try:
        from groq import Groq
        res = Groq(api_key=key).chat.completions.create(
            model=os.getenv("GROQ_MODEL", "openai/gpt-oss-20b"),
            messages=[{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}],
            temperature=0.4, max_tokens=2500)
        return res.choices[0].message.content.strip()
    except Exception as e:  # noqa: BLE001
        return f"The AI explainer failed: {e}"


@app.post("/api/explain")
def explain(req: DReq):
    out = diagnose_core(req.ticker, req.date)
    return {"text": ask_llm(rich_prompt(out, req.ticker))}


# ---------- Report download (PDF / Word) ----------
from datetime import datetime  # noqa: E402
from fastapi.responses import Response  # noqa: E402
try:
    # Works when started from the project root with: uvicorn backend.main:app
    from backend.report import make_pdf, make_docx  # noqa: E402
except ModuleNotFoundError:
    # Also supports starting Uvicorn from inside the backend folder.
    from report import make_pdf, make_docx  # noqa: E402


class ReportReq(DReq):
    format: str = "pdf"
    ai_text: str = ""


@app.post("/api/report")
def download_report(req: ReportReq):
    """Generate and return a PDF or Word report for the selected stock."""
    report_format = (req.format or "pdf").strip().lower()

    if report_format not in {"pdf", "docx"}:
        raise HTTPException(
            status_code=400,
            detail="Unsupported report format. Choose 'pdf' or 'docx'.",
        )

    # Use the same analysis data shown in the Regime Lens dashboard.
    out = diagnose_core(req.ticker, req.date)

    try:
        if report_format == "pdf":
            file_bytes = make_pdf(out, req.ticker, req.ai_text or "")
            media_type = "application/pdf"
            extension = "pdf"
        else:
            file_bytes = make_docx(out, req.ticker, req.ai_text or "")
            media_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            extension = "docx"
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Could not generate the {report_format.upper()} report: {exc}",
        ) from exc

    if not file_bytes:
        raise HTTPException(status_code=500, detail="The report generator returned an empty file.")

    # Keep the downloaded filename safe for Windows and other operating systems.
    import re
    safe_ticker = re.sub(r"[^A-Za-z0-9_.-]", "_", req.ticker)
    filename = f"RegimeLens_{safe_ticker}.{extension}"

    return Response(
        content=file_bytes,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.get("/api/screener")
def screener(
    regime: str = "ALL",
    min_conf: float = 0.0,
    max_conf: float = 1.0,
    sort: str = "conf",
):
    # Confidence values in the dataset are fractions from 0.0 to 1.0.
    # Keep the range valid even if an unexpected request reaches the API.
    min_conf = max(0.0, min(1.0, float(min_conf)))
    max_conf = max(0.0, min(1.0, float(max_conf)))

    if min_conf > max_conf:
        raise HTTPException(
            status_code=400,
            detail="Minimum confidence cannot be greater than maximum confidence.",
        )

    # Get the latest observation for every ticker.
    last = DF.sort_values("end_date").groupby("ticker").tail(1).copy()
    last["regime"] = last.regime_cluster.map(NAMES)

    # Counts at the top continue to describe the complete latest stock universe.
    counts = last.regime.value_counts().to_dict()

    # Apply ALL filters BEFORE converting rows to JSON.
    filtered = last[
        (last["regime_confidence"] >= min_conf)
        & (last["regime_confidence"] <= max_conf)
        & ((last["regime"] == regime) | (regime == "ALL"))
    ].copy()

    sort_columns = {
        "conf": "regime_confidence",
        "vol": "pred_5d_vol",
        "ret": "pred_5d_return",
    }
    sort_column = sort_columns.get(sort, "regime_confidence")
    filtered = filtered.sort_values(
        sort_column,
        ascending=(sort == "vol"),
        na_position="last",
    )

    # Do NOT use .head(100): return every stock matching the filters.
    rows = [
        {
            "ticker": row.ticker,
            "regime": row.regime,
            "confidence": row.regime_confidence,
            "pred_ret": row.pred_5d_return,
            "pred_vol": row.pred_5d_vol,
            "real_vol": row.fwd_5d_vol,
            "date": row.end_date.strftime("%Y-%m-%d"),
        }
        for row in filtered.itertuples()
    ]

    taxonomy = [
        {
            "id": cluster_id,
            "regime": NAMES[cluster_id],
            "vol": VOLS[cluster_id],
            "ret": DF[DF.regime_cluster == cluster_id].fwd_5d_return.mean(),
            "n": int((DF.regime_cluster == cluster_id).sum()),
        }
        for cluster_id in range(K)
    ]

    return clean(
        {
            "counts": counts,
            "total": int(len(last)),
            "matched": int(len(filtered)),
            "rows": rows,
            "taxonomy": taxonomy,
        }
    )