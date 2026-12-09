# test_api.py - put in the backend folder, start the backend first, then run:  python test_api.py
import json
import sys
import urllib.error
import urllib.request

BASE = "http://localhost:8000/api"
S = {"pass": 0, "warn": 0, "fail": 0}


class Warn(Exception):
    pass


def call(path, body=None, raw=False):
    r = urllib.request.Request(BASE + path, data=None if body is None else json.dumps(body).encode(),
                               headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(r, timeout=180) as resp:
        data = resp.read()
        return data if raw else json.loads(data)


def check(name, fn):
    try:
        print(f"[PASS] {name}  ->  {fn()}")
        S["pass"] += 1
    except Warn as e:
        print(f"[WARN] {name}  ->  {e}")
        S["warn"] += 1
    except urllib.error.HTTPError as e:
        print(f"[FAIL] {name}  ->  HTTP {e.code}: {e.read().decode()[:220]}")
        S["fail"] += 1
    except Exception as e:  # noqa: BLE001
        print(f"[FAIL] {name}  ->  {type(e).__name__}: {e}")
        S["fail"] += 1


def need(cond, msg):
    if not cond:
        raise AssertionError(msg)


R = {}


def t_health():
    h = call("/health")
    need(h["ok"], "backend not ok")
    return f"{h['sequences']:,} sequences, {h['clusters']} regimes"


def t_overview():
    o = call("/overview")
    R["tickers"] = o["tickers"]
    need(len(o["clusters"]) >= 2 and o["tickers"], "empty overview")
    return f"{len(o['tickers'])} stocks, moods: " + ", ".join(c["regime"] for c in o["clusters"])


def t_timeline():
    tl = call("/timeline?ticker=" + R["tickers"][0])
    R["date"] = tl[len(tl) // 2]["date"]
    return f"{len(tl)} points for {R['tickers'][0]}"


def t_hist():
    j = call(f"/diagnose?ticker={R['tickers'][0]}&date={R['date']}")
    d = j["diag"]
    need(d["mode"] == "historical", "expected a stored result")
    R["hist"] = j
    return f"{j['regime']['regime_type']}, confidence {d['confidence']:.0%}, AI forecast {d['forecast']['vol']:.2%} vs real {d['realized']['vol']:.2%}"


def t_live():
    j = call(f"/diagnose?ticker={R['tickers'][0]}")
    R["live"] = j
    d = j["diag"]
    need(d["mode"] == "live", "expected a live estimate")
    return f"{j['regime']['regime_type']}, confidence {d['confidence']:.0%}, prices as of {d['as_of']}"


def t_regime():
    r = R["live"]["regime"]
    need(r["regime_type"] != "UNKNOWN", "regime unknown")
    return f"{r['regime_type']}, cluster volatility {r['cluster_volatility']:.2%}"


def t_tech():
    j = R["live"]
    if j["source"] != "live" or "indicators" not in j["technical"]:
        raise Warn("Yahoo Finance prices did not load, so stored history was used. Check your internet and run: python -m pip install --upgrade yfinance")
    i = j["technical"]["indicators"]
    return f"live prices OK, RSI {i['rsi14']:.1f}, MACD {i['macd_state']}, ATR {i['atr_pct']:.2%}"


def t_expl():
    need(len(R["live"]["explanation"]["base_explanation"]) > 20, "empty explanation")
    return R["live"]["explanation"]["base_explanation"][:80] + "..."


def t_synth():
    f = R["live"]["final"]
    need(0 <= f["confidence"] <= 1, "bad confidence")
    return f"verdict {f['final_assessment']}, live data {f['technical_validation']}, confidence {f['confidence']:.0%}"


def t_hist_tech():
    t = R["hist"]["technical"]
    if "indicators" not in t:
        raise Warn("no indicators for the historical date (Yahoo did not return prices)")
    return "historical prices loaded for the chosen date"


def t_market():
    m = call("/market-today")
    if not m:
        raise Warn("no index data (Yahoo Finance unreachable)")
    return ", ".join(f"{x['name']} {x['change']:+.2%}" for x in m)


def t_screener():
    s = call("/screener?regime=ALL&min_conf=0.5&sort=conf")
    need(s["rows"], "no rows")
    return f"{len(s['rows'])} stocks listed, counts {s['counts']}"


def t_llm():
    x = call("/explain", {"ticker": R["tickers"][0]})["text"]
    if x.startswith(("The AI explainer failed", "API key not found")):
        raise Warn(x[:200])
    return f"{len(x)} characters written. Starts: " + x[:60].replace("\n", " ")


def t_pdf():
    b = call("/report", {"ticker": R["tickers"][0], "date": R["date"], "format": "pdf", "ai_text": "## Test\nSome **bold** and *italic*"}, raw=True)
    need(b[:4] == b"%PDF", "not a PDF")
    return f"{len(b):,} bytes"


def t_docx():
    b = call("/report", {"ticker": R["tickers"][0], "date": R["date"], "format": "docx", "ai_text": "## Test\n- point"}, raw=True)
    need(b[:2] == b"PK", "not a Word file")
    return f"{len(b):,} bytes"


try:
    call("/health")
except Exception:
    print("The backend is not running. Start it first:  uvicorn main:app --reload --port 8000")
    sys.exit(1)

print("\nTesting your backend at", BASE, "\n")
check("1. Backend and data", t_health)
check("2. Stock list and moods", t_overview)
check("3. Mood history for a stock", t_timeline)
check("4. Pick-a-date diagnosis (stored AI result)", t_hist)
check("5. Today diagnosis (live estimate)", t_live)
check("6. Agent 1 - Regime Agent", t_regime)
check("7. Agent 2 - Technical Agent (Yahoo Finance)", t_tech)
check("8. Technical Agent on a past date", t_hist_tech)
check("9. Agent 3 - Explanation Agent", t_expl)
check("10. Agent 4 - Synthesis Agent", t_synth)
check("11. Today's market (S&P 500, Nasdaq, VIX)", t_market)
check("12. Screener table", t_screener)
check("13. EXPLAIN me (Groq AI)", t_llm)
check("14. PDF report", t_pdf)
check("15. Word report", t_docx)
print(f"\nSummary: {S['pass']} passed, {S['warn']} warnings, {S['fail']} failed")
print("PASS = works. WARN = works but an outside service (Yahoo/Groq) did not answer. FAIL = needs fixing.")
sys.exit(1 if S["fail"] else 0)