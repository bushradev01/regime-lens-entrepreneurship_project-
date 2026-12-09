# agents/technical_agent.py  (AGENT 2) - real prices from Yahoo Finance (yfinance)
import time

import numpy as np
import pandas as pd
import yfinance as yf
from .base_agent import BaseAgent

_CACHE = {}


class TechnicalAgent(BaseAgent):
    """Loads live (or historical) prices with yfinance, computes RSI, MACD, ATR, Bollinger and volatility."""

    VOL_BANDS = {"CALM_MARKET": (0.0, 0.012), "STABLE_MARKET": (0.0, 0.020),
                 "TRANSITIONAL_MARKET": (0.010, 0.025), "VOLATILE_MARKET": (0.020, 10.0)}

    def __init__(self):
        super().__init__("Market Validator", "Validates regimes using Yahoo Finance prices and technical indicators")

    @staticmethod
    def _flatten(df):
        if isinstance(df.columns, pd.MultiIndex):
            df = df.copy()
            df.columns = df.columns.get_level_values(0)
        return df

    def _download(self, ticker, as_of, days):
        key = (ticker, as_of, days)
        hit = _CACHE.get(key)
        if hit and time.time() - hit[0] < 300:
            return hit[1], None
        end = (pd.Timestamp(as_of) if as_of else pd.Timestamp.today().normalize()) + pd.Timedelta(days=1)
        a, b = (end - pd.Timedelta(days=days)).strftime("%Y-%m-%d"), end.strftime("%Y-%m-%d")
        err = "No market data returned by yfinance"
        for _ in range(3):
            try:
                df = yf.download(ticker, start=a, end=b, progress=False, auto_adjust=True)
                if df is None or df.empty:
                    df = yf.Ticker(ticker).history(start=a, end=b, auto_adjust=True)
                if df is not None and not df.empty and "Close" in self._flatten(df).columns:
                    df = self._flatten(df).dropna(subset=["Close"])
                    _CACHE[key] = (time.time(), df)
                    return df, None
            except Exception as e:  # noqa: BLE001
                err = f"{type(e).__name__}: {e}"
        return None, err

    @staticmethod
    def indicators(df):
        c = df["Close"].astype(float)
        h = df["High"].astype(float) if "High" in df else c
        lo = df["Low"].astype(float) if "Low" in df else c
        d = c.diff()
        up, dn = d.clip(lower=0), -d.clip(upper=0)
        rsi = 100 - 100 / (1 + up.ewm(alpha=1 / 14, adjust=False).mean() / dn.ewm(alpha=1 / 14, adjust=False).mean())
        macd = c.ewm(span=12, adjust=False).mean() - c.ewm(span=26, adjust=False).mean()
        sig = macd.ewm(span=9, adjust=False).mean()
        tr = pd.concat([h - lo, (h - c.shift()).abs(), (lo - c.shift()).abs()], axis=1).max(axis=1)
        atr = tr.ewm(alpha=1 / 14, adjust=False).mean()
        m, s = c.rolling(20).mean(), c.rolling(20).std()
        r = np.log(c).diff()
        t30 = c.tail(30)
        return {"rsi14": float(rsi.iloc[-1]), "macd": float(macd.iloc[-1]), "macd_signal": float(sig.iloc[-1]),
                "macd_state": "Bullish" if macd.iloc[-1] > sig.iloc[-1] else "Bearish",
                "atr_pct": float(atr.iloc[-1] / c.iloc[-1]), "bollinger_width": float(4 * s.iloc[-1] / m.iloc[-1]),
                "realized_5d_vol": float(r.tail(5).std()), "annual_vol_30d": float(r.tail(30).std() * np.sqrt(252)),
                "max_drawdown_30d": float((t30 / t30.cummax() - 1).min())}

    def _failure(self, ticker, msg):
        return {"agent": self.name, "ticker": ticker, "error": msg, "current_volatility": 0.0,
                "price_change_pct": 0.0, "agrees_with_regime": False, "agreement_score": 0.5,
                "suggests_discussion": True, "reason": f"Live data unavailable: {msg}"}

    def analyze(self, context):
        regime, ticker, as_of = context["regime"], context["ticker"], context.get("as_of")
        data, err = self._download(ticker, as_of, context.get("lookback_days", 130))
        if data is None:
            return self._failure(ticker, err)
        close = data["Close"].astype(float).dropna()
        if len(close) < 30:
            return self._failure(ticker, "Not enough price history")
        returns = close.pct_change().dropna()
        vol = float(returns.tail(60).std())
        low, high = self.VOL_BANDS.get(regime["regime_type"], (0.0, 10.0))
        agrees = bool(low <= vol < high)
        return {"agent": self.name, "ticker": ticker, "current_volatility": vol,
                "price_change_pct": float(close.iloc[-1] / close.iloc[-min(len(close), 60)] - 1) * 100,
                "agrees_with_regime": agrees, "agreement_score": 0.8 if agrees else 0.3,
                "suggests_discussion": not agrees,
                "reason": f"Daily volatility {vol:.2%} vs expected {low:.1%}-{min(high, 1):.1%} for {regime['regime_type']}",
                "indicators": self.indicators(data), "last_date": close.index[-1].strftime("%Y-%m-%d"),
                "last_close": float(close.iloc[-1]), "day_change": float(returns.iloc[-1]),
                "price_data": close.tail(90).to_frame("Close"), "rolling_volatility": returns.rolling(10).std().tail(90)}