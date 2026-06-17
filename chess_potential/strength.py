"""Estimate current FIDE strength with a 95% confidence interval.

The estimate blends three independent signals:

  1. Performance rating over recent games (Elo of results vs opponents).
  2. The player's current self-rating (their listed rating).
  3. A feature-based Elo from the DNA composite (skill quality).

Each carries a standard error; we combine them into a single estimate and a
95% CI. The performance-rating SE shrinks with the number of recent games, so
players with more data get tighter intervals.
"""

from __future__ import annotations

from dataclasses import dataclass
import numpy as np

from .features import PlayerFeatures
from .profile import PlayerProfile


@dataclass
class StrengthEstimate:
    estimate: int
    ci_low: int
    ci_high: int
    std_error: float
    performance_rating: int
    feature_elo: int
    components: dict


def estimate_strength(profile: PlayerProfile, feats: PlayerFeatures,
                      recent: int = 60) -> StrengthEstimate:
    games = profile.sorted_games[-recent:]
    n = len(games)

    # ---- 1. performance rating (linear approximation) --------------------
    avg_opp = float(np.mean([g.opponent_rating for g in games]))
    score = float(np.mean([g.result for g in games]))
    score = min(max(score, 0.02), 0.98)               # avoid infinities
    perf = avg_opp + 800.0 * (score - 0.5)            # +400 at 100%, -400 at 0%
    se_perf = 400.0 / np.sqrt(n)                       # sampling error of the mean score

    # ---- 2. listed current rating ----------------------------------------
    current = float(profile.current_rating)
    se_current = 50.0                                  # listed ratings are noisy

    # ---- 3. feature-based Elo --------------------------------------------
    composite = _dna_composite(feats)
    feature_elo = 700.0 + composite * 2350.0           # 0->700, 1->3050
    se_feature = 110.0

    # ---- inverse-variance weighted combination ---------------------------
    vals = np.array([perf, current, feature_elo])
    ses = np.array([se_perf, se_current, se_feature])
    w = 1.0 / ses ** 2
    estimate = float(np.sum(w * vals) / np.sum(w))
    se_comb = float(np.sqrt(1.0 / np.sum(w)))
    # widen slightly: the three signals are correlated, not independent
    se_comb *= 1.4

    return StrengthEstimate(
        estimate=int(round(estimate)),
        ci_low=int(round(estimate - 1.96 * se_comb)),
        ci_high=int(round(estimate + 1.96 * se_comb)),
        std_error=round(se_comb, 1),
        performance_rating=int(round(perf)),
        feature_elo=int(round(feature_elo)),
        components={
            "performance_rating": {"value": int(round(perf)), "se": round(se_perf, 1)},
            "listed_rating": {"value": int(round(current)), "se": se_current},
            "feature_elo": {"value": int(round(feature_elo)), "se": se_feature},
            "recent_games": n,
            "recent_score_pct": round(score * 100, 1),
            "avg_opponent": int(round(avg_opp)),
        },
    )


def _dna_composite(feats: PlayerFeatures) -> float:
    """Weighted 0..1 composite of skill features used as a strength proxy."""
    weights = {
        "tactical_accuracy": 0.22,
        "calculation": 0.20,
        "positional": 0.16,
        "endgame_conversion": 0.14,
        "consistency": 0.12,
        "opening_prep_depth": 0.08,
        "time_management": 0.05,
        "activity": 0.03,
    }
    total = sum(getattr(feats, k) * w for k, w in weights.items())
    return float(np.clip(total, 0, 1))
