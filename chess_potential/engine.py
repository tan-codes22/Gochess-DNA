"""Top-level orchestration: run all models and return one results dict.

`analyze_player(profile)` is the single public entry point. It returns a plain
dict (JSON-serializable) containing every prediction plus the data needed to
render the dashboard.
"""

from __future__ import annotations

from dataclasses import asdict

from .profile import PlayerProfile
from .features import extract_features
from .strength import estimate_strength
from .trajectory import build_potential_model, simulate_paths, build_trajectory
from .probability import milestone_probabilities
from .training import training_requirements
from .weakness import analyze_weaknesses
from .gm_compare import compare_to_gms
from . import coach

# Career-length horizon (months) for title odds, peak rating and long projections.
CAREER_MONTHS = 144


def analyze_player(profile: PlayerProfile, weekly_hours: float = 8.0,
                   n_sims: int = 6000, seed: int = 1) -> dict:
    feats = extract_features(profile)
    strength = estimate_strength(profile, feats)

    model = build_potential_model(feats, strength)
    horizon = profile.horizon_months
    paths = simulate_paths(model, horizon, n_sims=n_sims, seed=seed)
    trajectory = build_trajectory(model, horizon, paths)

    # longer simulation for peak, title odds and 12-month+ projections
    long_paths = simulate_paths(model, CAREER_MONTHS, n_sims=n_sims, seed=seed + 1)

    probs = milestone_probabilities(paths, profile.target_ratings, strength.estimate)
    training = training_requirements(feats, model, strength.estimate,
                                     profile.target_ratings, weekly_hours)
    weaknesses = analyze_weaknesses(feats)

    # ---- coach layer ------------------------------------------------------
    gm_comparison = compare_to_gms(feats.dna)
    gm_top = gm_comparison[0] if gm_comparison else None
    milestones = [asdict(p) for p in probs]
    training_d = {
        "weekly_hours_budget": training["weekly_hours_budget"],
        "learning_efficiency": training["learning_efficiency"],
        "estimates": [asdict(e) for e in training["estimates"]],
    }
    future = coach.future_predictor(strength.estimate, paths, long_paths, feats,
                                    model.ceiling_mean)
    titles = coach.title_probabilities(long_paths, strength.estimate)
    readiness = coach.tournament_readiness(feats)
    mistakes = coach.mistake_predictions(feats)
    cat_heat = coach.category_heatmap(feats, weaknesses)
    badge_list = coach.badges(feats, strength, gm_top)
    roadmap = coach.improvement_roadmap(feats, weaknesses, strength.estimate)
    plain = coach.simple_english(profile.name, strength, feats, future, milestones,
                                 training_d, weaknesses, gm_top, readiness)

    meta = profile.source_meta or {}
    return {
        "player": profile.name,
        "data_source": meta.get("source"),
        "rating_pool": meta.get("pool"),
        "analysis_notes": meta.get("notes", []),
        "generated_for_horizon_months": horizon,
        "current_strength": asdict(strength),
        "features": {
            "current_rating": feats.current_rating,
            "n_games": feats.n_games,
            "improvement_velocity_elo_per_month": round(feats.improvement_velocity, 2),
            "velocity_std": round(feats.velocity_std, 2),
            "games_per_month": round(feats.games_per_month, 2),
            "acc_by_phase": feats.acc_by_phase,
            "blunder_rate": round(feats.blunder_rate, 3),
            "tilt_after_loss": round(feats.tilt_after_loss, 2),
            "time_trouble_rate": round(feats.time_trouble_rate, 3),
            "dna": feats.dna,
            "rating_history": feats.rating_history,
        },
        "potential_model": {
            "learning_quality": model.learning_quality,
            "potential_ceiling": int(round(model.ceiling_mean)),
            "ceiling_ci": [int(round(model.ceiling_mean - 1.96 * model.ceiling_std)),
                           int(round(model.ceiling_mean + 1.96 * model.ceiling_std))],
            "monthly_rate": round(model.rate_mean, 4),
        },
        "trajectory": asdict(trajectory),
        "milestone_probabilities": milestones,
        "training_requirements": training_d,
        "weaknesses": asdict(weaknesses),
        "future_predictor": future,
        "title_probabilities": titles,
        "tournament_readiness": readiness,
        "mistake_predictions": mistakes,
        "category_heatmap": cat_heat,
        "gm_comparison": gm_comparison,
        "badges": badge_list,
        "roadmap": roadmap,
        "simple_english": plain,
        "share": {"platform": meta.get("platform"), "username": meta.get("username")},
    }
