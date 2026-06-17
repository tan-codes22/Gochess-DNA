"""Derive aggregate features from a player's games.

Everything downstream (strength, trajectory, probabilities, weaknesses) reads
from the `PlayerFeatures` object produced here. All "skill" features are
normalized to 0..1 where higher = better, so they can be combined into a DNA
vector and mapped to Elo.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
import numpy as np

from .profile import PlayerProfile, Game, MOTIFS, ENDGAME_TYPES


@dataclass
class PlayerFeatures:
    current_rating: int
    n_games: int

    # rating history as monthly (ordinal_month, rating) for regression
    rating_history: list[tuple[str, int]]
    improvement_velocity: float          # Elo / month (recent trend)
    velocity_std: float                  # month-to-month volatility of the trend
    games_per_month: float

    # normalized 0..1 skill features (higher = better)
    tactical_accuracy: float
    endgame_conversion: float
    opening_prep_depth: float
    consistency: float
    time_management: float
    calculation: float
    positional: float
    activity: float                      # game-volume score

    # raw breakdowns for the weakness engine
    acc_by_phase: dict[str, float]       # opening/middlegame/endgame mean accuracy
    motif_miss_rate: dict[str, float]    # motif -> fraction missed when available
    motif_exposure: dict[str, int]       # how many times the motif came up
    endgame_conv_by_type: dict[str, dict] # type -> {conv, n}
    opening_score: dict[str, dict]       # opening -> {score, n}
    tilt_after_loss: float               # accuracy drop (pts) on game after a loss
    time_trouble_rate: float
    time_trouble_acc_drop: float         # endgame acc drop when in time trouble
    long_game_score: float               # score in games > 55 moves
    blunder_rate: float                  # blunders per game

    dna: dict[str, float] = field(default_factory=dict)  # 0..100 radar axes


def _month_index(d: date, origin: date) -> int:
    return (d.year - origin.year) * 12 + (d.month - origin.month)


def extract_features(profile: PlayerProfile) -> PlayerFeatures:
    games = profile.sorted_games
    n = len(games)
    origin = games[0].d

    # ---- rating history & improvement velocity ---------------------------
    by_month: dict[int, list[int]] = {}
    for g in games:
        by_month.setdefault(_month_index(g.d, origin), []).append(g.player_rating)
    months = sorted(by_month)
    monthly_rating = [(m, float(np.mean(by_month[m]))) for m in months]
    rating_history = []
    for m, r in monthly_rating:
        y = origin.year + (origin.month - 1 + m) // 12
        mo = (origin.month - 1 + m) % 12 + 1
        rating_history.append((f"{y:04d}-{mo:02d}", int(round(r))))

    velocity, velocity_std = _trend(monthly_rating)
    span_months = max(1, months[-1] - months[0] + 1)
    games_per_month = n / span_months

    # ---- per-phase accuracy ----------------------------------------------
    acc_o = np.array([g.acc_opening for g in games])
    acc_m = np.array([g.acc_middlegame for g in games])
    acc_e = np.array([g.acc_endgame for g in games if g.acc_endgame is not None])
    acc_by_phase = {
        "opening": float(acc_o.mean()),
        "middlegame": float(acc_m.mean()),
        "endgame": float(acc_e.mean()) if len(acc_e) else float("nan"),
    }

    # ---- tactical motif miss rates ---------------------------------------
    # Each game records the motifs that *arose* (opportunities) and which of
    # those were *missed*, so the miss rate is a direct empirical ratio.
    miss_count = {mtf: 0 for mtf in MOTIFS}
    seen_count = {mtf: 0 for mtf in MOTIFS}
    for g in games:
        for mtf in g.motifs_present:
            seen_count[mtf] += 1
        for mtf in g.motifs_missed:
            miss_count[mtf] += 1
    motif_exposure = {mtf: seen_count[mtf] for mtf in MOTIFS}
    motif_miss_rate = {
        mtf: (miss_count[mtf] / seen_count[mtf] if seen_count[mtf] > 0 else 0.0)
        for mtf in MOTIFS
    }

    # ---- endgame conversion ----------------------------------------------
    endgame_conv_by_type = {t: {"won": 0, "n": 0} for t in ENDGAME_TYPES}
    conv_won = conv_n = 0
    for g in games:
        if g.entered_endgame_winning and g.converted is not None and g.endgame_type:
            endgame_conv_by_type[g.endgame_type]["n"] += 1
            conv_n += 1
            if g.converted:
                endgame_conv_by_type[g.endgame_type]["won"] += 1
                conv_won += 1
    endgame_conversion_raw = conv_won / conv_n if conv_n else 0.7
    endgame_conv_by_type = {
        t: {"conv": (d["won"] / d["n"] if d["n"] else None), "n": d["n"]}
        for t, d in endgame_conv_by_type.items()
    }

    # ---- opening scores ---------------------------------------------------
    opening_acc: dict[str, list] = {}
    opening_res: dict[str, list] = {}
    book_depth = []
    for g in games:
        opening_res.setdefault(g.opening, []).append(g.result)
        opening_acc.setdefault(g.opening, []).append(g.acc_opening)
        book_depth.append(g.opening_book_moves)
    opening_score = {
        op: {"score": float(np.mean(res)), "n": len(res),
             "acc": float(np.mean(opening_acc[op]))}
        for op, res in opening_res.items()
    }

    # ---- consistency, time, tilt -----------------------------------------
    # consistency = inverse of accuracy volatility + blunder rate
    acc_all = np.concatenate([acc_o, acc_m, acc_e]) if len(acc_e) else np.concatenate([acc_o, acc_m])
    consistency_raw = float(np.clip(1 - acc_all.std() / 30.0, 0, 1))
    blunder_rate = float(np.mean([g.blunders for g in games]))

    time_trouble_rate = float(np.mean([g.time_trouble for g in games]))
    tt_eg = [g.acc_endgame for g in games if g.time_trouble and g.acc_endgame is not None]
    ntt_eg = [g.acc_endgame for g in games if not g.time_trouble and g.acc_endgame is not None]
    time_trouble_acc_drop = float((np.mean(ntt_eg) - np.mean(tt_eg))) if tt_eg and ntt_eg else 0.0

    # tilt: accuracy of a game immediately following a loss vs overall
    after_loss_acc, normal_acc = [], []
    for i in range(1, len(games)):
        ga = (games[i].acc_opening + games[i].acc_middlegame) / 2
        if games[i - 1].result == 0.0:
            after_loss_acc.append(ga)
        else:
            normal_acc.append(ga)
    tilt_after_loss = float(np.mean(normal_acc) - np.mean(after_loss_acc)) if after_loss_acc and normal_acc else 0.0

    long_games = [g.result for g in games if g.moves > 55]
    long_game_score = float(np.mean(long_games)) if long_games else 0.5

    # ---- normalized skill features (0..1) --------------------------------
    # Prefer measured motif miss-rates; fall back to real blunder rate +
    # middlegame accuracy when motif-level data is absent (e.g. API imports).
    total_exposure = sum(motif_exposure.values())
    if total_exposure >= 5:
        tactical_accuracy = float(np.clip(1 - np.mean(list(motif_miss_rate.values())) / 0.5, 0, 1))
    else:
        tactical_accuracy = float(np.clip(
            0.5 * np.clip(1 - blunder_rate / 2.5, 0, 1)
            + 0.5 * np.clip((acc_by_phase["middlegame"] - 40) / 55.0, 0, 1),
            0, 1,
        ))
    endgame_conversion = float(np.clip(endgame_conversion_raw, 0, 1))
    opening_prep_depth = float(np.clip(np.mean(book_depth) / 16.0, 0, 1))
    consistency = consistency_raw
    time_management = float(np.clip(1 - time_trouble_rate / 0.5, 0, 1))
    calculation = float(np.clip((acc_by_phase["middlegame"] - 35) / 60.0, 0, 1))
    positional = float(np.clip((acc_by_phase["opening"] - 40) / 55.0, 0, 1))
    activity = float(np.clip(games_per_month / 14.0, 0, 1))

    feats = PlayerFeatures(
        current_rating=profile.current_rating,
        n_games=n,
        rating_history=rating_history,
        improvement_velocity=velocity,
        velocity_std=velocity_std,
        games_per_month=games_per_month,
        tactical_accuracy=tactical_accuracy,
        endgame_conversion=endgame_conversion,
        opening_prep_depth=opening_prep_depth,
        consistency=consistency,
        time_management=time_management,
        calculation=calculation,
        positional=positional,
        activity=activity,
        acc_by_phase=acc_by_phase,
        motif_miss_rate=motif_miss_rate,
        motif_exposure=motif_exposure,
        endgame_conv_by_type=endgame_conv_by_type,
        opening_score=opening_score,
        tilt_after_loss=tilt_after_loss,
        time_trouble_rate=time_trouble_rate,
        time_trouble_acc_drop=time_trouble_acc_drop,
        long_game_score=long_game_score,
        blunder_rate=blunder_rate,
    )
    feats.dna = _build_dna(feats)
    return feats


def _trend(monthly: list[tuple[int, float]]) -> tuple[float, float]:
    """Linear-regression slope (Elo/month) of recent rating, plus residual std.

    Uses up to the last 12 months and weights recent months more heavily.
    """
    if len(monthly) < 2:
        return 0.0, 8.0
    recent = monthly[-12:]
    x = np.array([m for m, _ in recent], dtype=float)
    y = np.array([r for _, r in recent], dtype=float)
    x = x - x.mean()
    # weighted least squares, more weight to later months
    w = np.linspace(0.5, 1.0, len(x))
    A = np.vstack([x, np.ones_like(x)]).T
    W = np.diag(w)
    coef, *_ = np.linalg.lstsq(W @ A, W @ y, rcond=None)
    slope = float(coef[0])
    resid = y - (A @ coef)
    return slope, float(max(4.0, resid.std()))


def _build_dna(f: PlayerFeatures) -> dict[str, float]:
    """Eight 0..100 axes for the radar / DNA chart."""
    return {
        "Tactics": round(f.tactical_accuracy * 100, 1),
        "Calculation": round(f.calculation * 100, 1),
        "Positional": round(f.positional * 100, 1),
        "Openings": round(f.opening_prep_depth * 100, 1),
        "Endgames": round(f.endgame_conversion * 100, 1),
        "Time Mgmt": round(f.time_management * 100, 1),
        "Consistency": round(f.consistency * 100, 1),
        "Activity": round(f.activity * 100, 1),
    }
