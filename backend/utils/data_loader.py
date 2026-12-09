# utils/data_loader.py
# Loads the two files exported from the Colab notebook:
#   data/analyzed_stock_regimes.csv   (one row per 30-day sequence)
#   data/stock_ai_artifacts.pkl       (model / PCA / fuzzy centres)

import sys
import pickle
import logging
import importlib
from typing import Dict, Any

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


def _enable_numpy2_pickles():
    """Lets NumPy 1.x open pickles saved with NumPy 2.x (Colab)."""
    if hasattr(np, "_core"):
        return
    sys.modules["numpy._core"] = np.core
    for name in ("multiarray", "numeric", "_multiarray_umath", "umath",
                 "numerictypes", "fromnumeric", "defchararray", "records",
                 "shape_base", "overrides", "arrayprint", "_methods"):
        try:
            sys.modules[f"numpy._core.{name}"] = importlib.import_module(f"numpy.core.{name}")
        except Exception:
            pass


def _estimate_membership(assignments: np.ndarray, confidence: np.ndarray, k: int) -> np.ndarray:
    """
    The Colab export only saved each row's TOP membership (regime_confidence),
    not the full membership matrix. We rebuild an approximate matrix:
    top cluster gets its confidence, the remainder is split evenly.
    """
    n = len(assignments)
    rest = np.clip((1.0 - confidence) / max(k - 1, 1), 0.0, 1.0)
    u = np.repeat(rest[:, None], k, axis=1)
    u[np.arange(n), assignments] = confidence
    return u


def load_clustering_results(
    csv_path: str = "data/analyzed_stock_regimes.csv",
    artifacts_path: str = "data/stock_ai_artifacts.pkl",
) -> Dict[str, Any]:
    """Load the Colab results into the dict the app and agents expect."""
    df = pd.read_csv(csv_path)

    needed = {"ticker", "regime_cluster", "regime_confidence"}
    missing = needed - set(df.columns)
    if missing:
        raise ValueError(f"{csv_path} is missing columns: {sorted(missing)}")

    for col in ("start_date", "end_date"):
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors="coerce")

    df = df.reset_index(drop=True)

    assignments = df["regime_cluster"].to_numpy(dtype=int)
    confidence = df["regime_confidence"].to_numpy(dtype=float)
    k = int(assignments.max()) + 1

    # Realised volatility per cluster (daily scale) -> used to name the regimes
    vol_col = "fwd_5d_vol" if "fwd_5d_vol" in df.columns else "pred_5d_vol"
    cluster_vol = []
    for c in range(k):
        v = df.loc[df["regime_cluster"] == c, vol_col].mean() if vol_col in df.columns else np.nan
        cluster_vol.append(0.0 if pd.isna(v) else float(v))

    # Per-cluster summary table
    agg = {"sequences": ("regime_cluster", "size"),
           "avg_confidence": ("regime_confidence", "mean")}
    for col in ("fwd_5d_vol", "pred_5d_vol", "pred_5d_return"):
        if col in df.columns:
            agg[f"avg_{col}"] = (col, "mean")
    cluster_stats = df.groupby("regime_cluster").agg(**agg).reset_index().rename(
        columns={"regime_cluster": "cluster"})

    data: Dict[str, Any] = {
        "optimal_clusters": k,
        "cluster_assignments": assignments,
        "confidence_scores": confidence,
        "membership_probs": _estimate_membership(assignments, confidence, k),
        "sequence_info": df,
        "tickers": sorted(df["ticker"].astype(str).unique().tolist()),
        "cluster_volatility": cluster_vol,
        "cluster_stats": cluster_stats,
        "feature_names": [],
        "artifacts_loaded": False,
        "artifacts_error": None,
    }

    # Artifacts are optional for the dashboard: never crash if they can't load
    try:
        _enable_numpy2_pickles()
        with open(artifacts_path, "rb") as f:
            art = pickle.load(f)
        data["feature_names"] = list(art.get("feature_names", []))
        data["fuzzy_centers"] = np.array(art.get("fuzzy_centers"))
        data["model_config"] = art.get("model_config", {})
        data["artifacts_loaded"] = True
    except Exception as e:  # noqa: BLE001
        logger.warning("Could not load artifacts pickle: %s", e)
        data["artifacts_error"] = f"{type(e).__name__}: {e}"

    return data


def get_ticker_sequences(data: Dict[str, Any], ticker: str) -> pd.DataFrame:
    """Return sequences for one ticker with cluster and confidence."""
    seq_df = data["sequence_info"]
    seq_df = seq_df[seq_df["ticker"] == ticker].copy()
    if len(seq_df) == 0:
        return seq_df
    seq_df["cluster"] = data["cluster_assignments"][seq_df.index]
    seq_df["confidence"] = data["confidence_scores"][seq_df.index]
    return seq_df


def get_sequence_data(data: Dict[str, Any], sequence_id: int) -> Dict[str, Any]:
    """Return details for one sequence."""
    row = data["sequence_info"].iloc[sequence_id]
    return {
        "sequence_id": sequence_id,
        "ticker": row["ticker"],
        "start_date": row.get("start_date"),
        "end_date": row.get("end_date"),
        "cluster": int(data["cluster_assignments"][sequence_id]),
        "confidence": float(data["confidence_scores"][sequence_id]),
        "membership_probs": data["membership_probs"][sequence_id].tolist(),
    }