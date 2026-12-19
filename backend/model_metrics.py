# model_metrics.py - put in the backend folder and run:  python model_metrics.py
import numpy as np
import pandas as pd

df = pd.read_csv("data/analyzed_stock_regimes.csv")
print(f"\n{len(df):,} windows, {df.ticker.nunique()} stocks\n")


def block(d, name):
    direction = (np.sign(d.pred_5d_return) == np.sign(d.fwd_5d_return)).mean()
    vol_err = (d.pred_5d_vol - d.fwd_5d_vol).abs().mean()
    avg_err = (d.fwd_5d_vol - d.fwd_5d_vol.mean()).abs().mean()
    print(f"{name:<8} n={len(d):>7,} | 5-day direction right: {direction:.1%} | "
          f"volatility correlation: {d.pred_5d_vol.corr(d.fwd_5d_vol):+.2f} | "
          f"return correlation: {d.pred_5d_return.corr(d.fwd_5d_return):+.2f}")
    print(f"{'':<8} volatility forecast error {vol_err:.4f} vs {avg_err:.4f} for simply guessing the average")


for name, g in (df.groupby("split") if "split" in df else [("all", df)]):
    block(g, str(name))

print("\nDo the moods separate real volatility? (real next-5-day numbers per mood)")
print(df.groupby("regime_cluster").agg(windows=("regime_cluster", "size"), avg_confidence=("regime_confidence", "mean"),
                                       real_daily_swing=("fwd_5d_vol", "mean"), real_5d_return=("fwd_5d_return", "mean")).round(4))