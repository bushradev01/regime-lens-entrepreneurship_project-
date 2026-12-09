# agents/regime_agent.py  (AGENT 1)

import numpy as np
from .base_agent import BaseAgent


class RegimeAgent(BaseAgent):
    """
    Interprets fuzzy clusters as market regimes at the CLUSTER level.
    Names a regime by ranking clusters on realised volatility
    (lowest = CALM, highest = VOLATILE, others = TRANSITIONAL).
    """

    def __init__(self):
        super().__init__(
            "Regime Detective",
            "Interprets fuzzy clusters using volatility and fuzzy confidence"
        )

    def analyze(self, context: dict) -> dict:
        cluster_id = int(context["cluster_id"])
        cluster_assignments = np.asarray(context["cluster_assignments"])
        confidence_scores = np.asarray(context["confidence_scores"])
        membership_matrix = np.asarray(context["membership_matrix"])

        cluster_volatility = context.get("cluster_volatility")          # this cluster (daily vol)
        all_vols = context.get("all_cluster_volatility")                # every cluster, index = id

        mask = cluster_assignments == cluster_id
        n_seq = int(mask.sum())

        if n_seq == 0:
            return {
                "agent": self.name, "cluster_id": cluster_id,
                "regime_type": "UNKNOWN", "avg_confidence": 0.0,
                "std_confidence": 0.0, "membership_distribution": [],
                "interpretation": "No sequences in this cluster",
                "needs_discussion": True, "reason": "0 sequences aggregated",
            }

        confidences = confidence_scores[mask]
        avg_conf = float(np.mean(confidences))
        std_conf = float(np.std(confidences))
        membership_dist = np.mean(membership_matrix[mask], axis=0).tolist()

        if cluster_volatility is not None and all_vols is not None and len(all_vols) >= 2:
            order = list(np.argsort(all_vols))          # low -> high
            rank = order.index(cluster_id)
            if rank == 0:
                regime_type = "CALM_MARKET"
                interpretation = "Lowest realised-volatility regime"
            elif rank == len(order) - 1:
                regime_type = "VOLATILE_MARKET"
                interpretation = "Highest realised-volatility regime"
            else:
                regime_type = "TRANSITIONAL_MARKET"
                interpretation = "Moderate volatility, transitional regime"
        elif cluster_volatility is not None:
            if cluster_volatility < 0.02:
                regime_type = "CALM_MARKET"
                interpretation = "Low realised volatility regime"
            elif cluster_volatility < 0.05:
                regime_type = "TRANSITIONAL_MARKET"
                interpretation = "Moderate volatility, transitional regime"
            else:
                regime_type = "VOLATILE_MARKET"
                interpretation = "High volatility regime detected"
        else:
            p = np.array(membership_dist)
            entropy = -np.sum(p * np.log(p + 1e-8))
            if entropy > 0.65:
                regime_type = "TRANSITIONAL_MARKET"
                interpretation = "High regime overlap detected (fuzzy memberships)"
            else:
                regime_type = "STABLE_MARKET"
                interpretation = "Distinct regime structure detected"

        return {
            "agent": self.name,
            "cluster_id": cluster_id,
            "regime_type": regime_type,
            "avg_confidence": avg_conf,
            "std_confidence": std_conf,
            "cluster_volatility": None if cluster_volatility is None else float(cluster_volatility),
            "membership_distribution": membership_dist,
            "interpretation": interpretation,
            "needs_discussion": bool(avg_conf < 0.45),
            "reason": f"{n_seq} sequences aggregated",
        }