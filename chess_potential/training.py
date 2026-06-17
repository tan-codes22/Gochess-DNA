"""Estimate the training hours required to reach each target rating.

The cost of one Elo point rises roughly exponentially with rating: improving
from 1400→1500 is far cheaper than 2100→2200. We integrate a per-point cost
curve from the current rating to each target, then divide by the player's
*learning efficiency* (better, more consistent learners need fewer hours).

We report a point estimate plus a low/high band reflecting efficiency
uncertainty, and convert hours into a calendar estimate at a chosen weekly
study budget.
"""

from __future__ import annotations

from dataclasses import dataclass
import numpy as np

from .features import PlayerFeatures
from .trajectory import PotentialModel


# Hours per Elo point at a reference rating, scaled by exp((r-1200)/SCALE).
_BASE_HOURS_PER_POINT = 1.4
_SCALE = 520.0


def _hours_per_point(r: float) -> float:
    return _BASE_HOURS_PER_POINT * np.exp((r - 1200.0) / _SCALE)


def _integrate_hours(r0: float, r1: float, efficiency: float) -> float:
    if r1 <= r0:
        return 0.0
    xs = np.linspace(r0, r1, 200)
    ys = _hours_per_point(xs)
    raw = float(np.trapezoid(ys, xs))
    return raw / efficiency


@dataclass
class TrainingEstimate:
    target: int
    hours: int
    hours_low: int
    hours_high: int
    weeks_at_budget: float
    months_at_budget: float
    already_there: bool


def training_requirements(feats: PlayerFeatures, model: PotentialModel,
                          current_rating: float, targets: list[int],
                          weekly_hours: float = 8.0) -> dict:
    # Efficiency: 1.0 = average. Good learners (high quality) > 1.
    efficiency = float(np.clip(0.6 + 0.8 * model.learning_quality, 0.6, 1.5))
    eff_low, eff_high = efficiency * 1.25, efficiency * 0.78  # high eff -> fewer hours

    estimates: list[TrainingEstimate] = []
    for tgt in targets:
        if current_rating >= tgt:
            estimates.append(TrainingEstimate(tgt, 0, 0, 0, 0.0, 0.0, True))
            continue
        h = _integrate_hours(current_rating, tgt, efficiency)
        h_lo = _integrate_hours(current_rating, tgt, eff_low)   # optimistic (fewer)
        h_hi = _integrate_hours(current_rating, tgt, eff_high)  # pessimistic (more)
        weeks = h / weekly_hours
        estimates.append(TrainingEstimate(
            target=tgt,
            hours=int(round(h)),
            hours_low=int(round(h_lo)),
            hours_high=int(round(h_hi)),
            weeks_at_budget=round(weeks, 1),
            months_at_budget=round(weeks / 4.345, 1),
            already_there=False,
        ))

    return {
        "weekly_hours_budget": weekly_hours,
        "learning_efficiency": round(efficiency, 3),
        "estimates": estimates,
    }
