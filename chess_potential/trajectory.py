"""Project a future rating trajectory with confidence intervals.

Growth is modelled as bounded (logistic-style) improvement toward a personal
*potential ceiling*. The ceiling and the learning rate are derived from the
player's recent improvement velocity and "learning quality" (consistency,
tactical sharpness, activity). Both are uncertain, so we Monte-Carlo many
trajectories and report the median path plus 5th/95th-percentile bands.

The same simulated paths are reused by `probability.py`.
"""

from __future__ import annotations

from dataclasses import dataclass
import numpy as np

from .features import PlayerFeatures
from .strength import StrengthEstimate


@dataclass
class PotentialModel:
    """Per-player parameters governing improvement."""
    start_rating: float
    ceiling_mean: float
    ceiling_std: float
    rate_mean: float          # monthly approach rate k (logistic)
    rate_std: float
    month_noise: float        # short-term rating noise
    learning_quality: float   # 0..1, reported for transparency


def build_potential_model(feats: PlayerFeatures, strength: StrengthEstimate) -> PotentialModel:
    start = float(strength.estimate)

    # Learning quality: how efficiently this player converts study into rating.
    lq = float(np.clip(
        0.35 * feats.consistency
        + 0.25 * feats.tactical_accuracy
        + 0.20 * np.clip(feats.improvement_velocity / 12.0, 0, 1)
        + 0.20 * feats.activity,
        0.05, 1.0,
    ))

    # Headroom shrinks as rating rises (harder to improve near the top).
    headroom = max(0.0, (2750.0 - start)) * (0.30 + 0.45 * lq)
    ceiling_mean = start + headroom
    ceiling_std = max(40.0, headroom * 0.28)

    # Approach rate from observed velocity: v0 ≈ k * headroom  =>  k = v0/headroom
    v0 = max(0.5, feats.improvement_velocity)
    k = float(np.clip(v0 / max(headroom, 1.0), 0.005, 0.10))
    rate_std = max(0.004, k * 0.45 + feats.velocity_std / max(headroom, 1.0) * 0.5)

    month_noise = float(np.clip(18.0 * (1.2 - feats.consistency), 6.0, 26.0))

    return PotentialModel(
        start_rating=start,
        ceiling_mean=ceiling_mean,
        ceiling_std=ceiling_std,
        rate_mean=k,
        rate_std=rate_std,
        month_noise=month_noise,
        learning_quality=round(lq, 3),
    )


def simulate_paths(model: PotentialModel, horizon: int, n_sims: int = 6000,
                   seed: int = 1) -> np.ndarray:
    """Return an (n_sims, horizon+1) array of simulated monthly ratings."""
    rng = np.random.default_rng(seed)
    ceilings = rng.normal(model.ceiling_mean, model.ceiling_std, n_sims)
    ceilings = np.maximum(ceilings, model.start_rating + 10)
    rates = np.clip(rng.normal(model.rate_mean, model.rate_std, n_sims), 0.001, 0.2)

    paths = np.empty((n_sims, horizon + 1))
    paths[:, 0] = model.start_rating
    # latent (noise-free) skill that grows logistically; observed = latent+noise
    latent = np.full(n_sims, model.start_rating)
    for t in range(1, horizon + 1):
        latent = latent + (ceilings - latent) * rates
        noise = rng.normal(0, model.month_noise, n_sims)
        paths[:, t] = latent + noise
    return paths


@dataclass
class Trajectory:
    months: list[int]
    median: list[float]
    p05: list[float]
    p95: list[float]
    p25: list[float]
    p75: list[float]
    final_median: int
    final_ci: tuple[int, int]
    learning_quality: float
    potential_ceiling: int


def build_trajectory(model: PotentialModel, horizon: int, paths: np.ndarray) -> Trajectory:
    months = list(range(horizon + 1))
    p05, p25, med, p75, p95 = np.percentile(paths, [5, 25, 50, 75, 95], axis=0)
    return Trajectory(
        months=months,
        median=[round(float(v), 1) for v in med],
        p05=[round(float(v), 1) for v in p05],
        p95=[round(float(v), 1) for v in p95],
        p25=[round(float(v), 1) for v in p25],
        p75=[round(float(v), 1) for v in p75],
        final_median=int(round(med[-1])),
        final_ci=(int(round(p05[-1])), int(round(p95[-1]))),
        learning_quality=model.learning_quality,
        potential_ceiling=int(round(model.ceiling_mean)),
    )
