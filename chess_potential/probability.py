"""Probability of reaching each target rating, with confidence intervals.

For every target we compute, across the Monte-Carlo paths:

  * P(ever reach the target within the horizon) — the headline probability.
  * The expected time-to-target (median month it is first crossed), among the
    paths that reach it.
  * A 95% confidence interval on the probability itself, via the normal
    approximation to the binomial (Wilson-style standard error).

Because the probability is an average over simulated paths, its CI reflects
Monte-Carlo sampling error; the *spread* across paths is captured separately
by the trajectory bands.
"""

from __future__ import annotations

from dataclasses import dataclass
import numpy as np


@dataclass
class MilestoneProbability:
    target: int
    probability: float        # P(reach within horizon), 0..1
    ci_low: float
    ci_high: float
    median_months_to_reach: float | None
    p25_months: float | None
    p75_months: float | None
    already_there: bool


def milestone_probabilities(paths: np.ndarray, targets: list[int],
                            current_rating: float) -> list[MilestoneProbability]:
    n_sims, horizon1 = paths.shape
    # first month each path reaches each target (running max handles dips)
    running_max = np.maximum.accumulate(paths, axis=1)
    results: list[MilestoneProbability] = []

    for tgt in targets:
        if current_rating >= tgt:
            results.append(MilestoneProbability(
                target=tgt, probability=1.0, ci_low=1.0, ci_high=1.0,
                median_months_to_reach=0.0, p25_months=0.0, p75_months=0.0,
                already_there=True,
            ))
            continue

        reached_mask = running_max[:, -1] >= tgt
        p = float(reached_mask.mean())

        # binomial standard error on the probability estimate
        se = np.sqrt(max(p * (1 - p), 1e-9) / n_sims)
        ci_low = float(np.clip(p - 1.96 * se, 0, 1))
        ci_high = float(np.clip(p + 1.96 * se, 0, 1))

        # time-to-target distribution among reaching paths
        med = q25 = q75 = None
        if reached_mask.any():
            crossed = running_max[reached_mask] >= tgt
            first_month = crossed.argmax(axis=1).astype(float)
            med = float(np.percentile(first_month, 50))
            q25 = float(np.percentile(first_month, 25))
            q75 = float(np.percentile(first_month, 75))

        results.append(MilestoneProbability(
            target=tgt,
            probability=round(p, 4),
            ci_low=round(ci_low, 4),
            ci_high=round(ci_high, 4),
            median_months_to_reach=med,
            p25_months=q25,
            p75_months=q75,
            already_there=False,
        ))
    return results
