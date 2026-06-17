"""Generate a realistic synthetic player so the engine runs out of the box.

The generated player has *deliberately embedded* systematic weaknesses so the
weakness engine has something true to discover:

  * Weak in rook and opposite-coloured-bishop endgames (low conversion).
  * Frequently misses pins, forks and back-rank motifs.
  * Tilts after losses (next-game accuracy drops).
  * Time trouble in long games, hurting endgame accuracy.
  * A shaky opening as Black (the French) where they score poorly.
  * A steady but decelerating improvement trend over ~24 months.

Real usage would replace this module with a PGN / API importer that produces
the same `Game` objects.
"""

from __future__ import annotations

from datetime import date, timedelta
import numpy as np

from .profile import Game, PlayerProfile, MOTIFS, ENDGAME_TYPES

WHITE_OPENINGS = ["Italian Game", "Ruy Lopez", "Queen's Gambit", "London System", "English Opening"]
BLACK_OPENINGS = ["Sicilian Defense", "French Defense", "Caro-Kann", "King's Indian", "Slav Defense"]

# Openings where this player is comparatively weak (lower effective strength).
WEAK_OPENINGS = {"French Defense": -120, "English Opening": -60}
# Endgame types this player converts poorly.
WEAK_ENDGAMES = {"rook": 0.45, "opposite_bishops": 0.35}
# Motifs this player misses more often than baseline.
WEAK_MOTIFS = {"pin": 0.45, "fork": 0.35, "back_rank": 0.40, "deflection": 0.30}


def generate_player(name: str = "Sample Player", seed: int = 7,
                    n_games: int = 260, start_rating: int = 1380,
                    neutral: bool = False) -> PlayerProfile:
    rng = np.random.default_rng(seed)

    wk_open = {} if neutral else WEAK_OPENINGS
    wk_eg = {} if neutral else WEAK_ENDGAMES
    wk_mot = {} if neutral else WEAK_MOTIFS

    months_total = 12 if neutral else 24
    start = (date.today() - timedelta(days=months_total * 30)) if neutral else date(2024, 1, 8)
    games: list[Game] = []
    rating = float(start_rating)

    # Decelerating logistic-ish improvement target over the period.
    ceiling = start_rating + (90 if neutral else 480)
    prev_result = 0.5  # to model tilt-after-loss

    for i in range(n_games):
        # spread games across ~24 months
        day = start + timedelta(days=int(i / n_games * months_total * 30) + int(rng.integers(0, 3)))
        frac = i / n_games

        # ---- rating drifts upward with decreasing slope + noise -----------
        target = start_rating + (ceiling - start_rating) * (1 - np.exp(-2.4 * frac))
        rating += (target - rating) * 0.06 + rng.normal(0, 6)
        cur = int(round(rating))

        color = "white" if rng.random() < 0.5 else "black"
        opening = rng.choice(WHITE_OPENINGS if color == "white" else BLACK_OPENINGS)
        opening_penalty = wk_open.get(opening, 0)

        # effective strength this game (tilt after a loss reduces it)
        tilt = -45 if prev_result == 0.0 else 0.0
        eff = cur + opening_penalty + tilt

        opp = int(cur + rng.normal(0, 110))
        opp = max(800, opp)

        # expected score from Elo + noise on effective strength
        exp_score = 1.0 / (1 + 10 ** ((opp - eff) / 400.0))
        roll = rng.random()
        if roll < exp_score * 0.82:
            result = 1.0
        elif roll < exp_score * 0.82 + 0.20:
            result = 0.5
        else:
            result = 0.0

        # ---- per-phase accuracy -------------------------------------------
        base_acc = 70 + (cur - 1380) * 0.018            # rises slowly with rating
        acc_opening = float(np.clip(base_acc + 6 + opening_penalty * 0.06 + rng.normal(0, 6), 40, 99))
        acc_middlegame = float(np.clip(base_acc + rng.normal(0, 8), 35, 98))

        moves = int(rng.integers(28, 78))
        long_game = moves > 55
        time_trouble = bool(rng.random() < (0.34 if long_game else 0.12))

        reached_endgame = bool(rng.random() < 0.62)
        endgame_type = None
        acc_endgame = None
        entered_endgame_winning = False
        converted = None
        if reached_endgame:
            endgame_type = str(rng.choice(ENDGAME_TYPES, p=_eg_probs()))
            eg_pen = -10 if time_trouble else 0
            acc_endgame = float(np.clip(base_acc - 4 + eg_pen + rng.normal(0, 9), 30, 97))
            entered_endgame_winning = bool(rng.random() < (exp_score * 0.5 + 0.18))
            if entered_endgame_winning:
                conv_p = wk_eg.get(endgame_type, 0.78)
                if time_trouble:
                    conv_p *= 0.7
                converted = bool(rng.random() < conv_p)
                # converting / failing nudges the result realistically
                if converted and result < 1.0 and rng.random() < 0.5:
                    result = 1.0
                if not converted and result == 1.0 and rng.random() < 0.5:
                    result = 0.5

        # ---- tactical motifs: chances that arose, and which were missed ---
        motifs_present: list[str] = []
        motifs_missed: list[str] = []
        n_chances = int(rng.poisson(1.8))
        for _ in range(n_chances):
            motif = str(rng.choice(MOTIFS, p=_motif_probs()))
            motifs_present.append(motif)
            miss_p = wk_mot.get(motif, 0.16)
            # lower-rated games => more misses; improves over time
            miss_p *= (1.25 - frac * 0.4)
            if rng.random() < miss_p:
                motifs_missed.append(motif)

        blunders = int(rng.poisson(0.5 + (1.0 if time_trouble else 0.0) + len(motifs_missed) * 0.3))

        games.append(Game(
            date=day.isoformat(),
            color=color,
            opponent_rating=opp,
            player_rating=cur,
            result=result,
            opening=str(opening),
            opening_book_moves=int(np.clip(rng.normal(8 + frac * 4 + opening_penalty * 0.02, 2), 2, 18)),
            acc_opening=round(acc_opening, 1),
            acc_middlegame=round(acc_middlegame, 1),
            acc_endgame=round(acc_endgame, 1) if acc_endgame is not None else None,
            reached_endgame=reached_endgame,
            endgame_type=endgame_type,
            entered_endgame_winning=entered_endgame_winning,
            converted=converted,
            motifs_present=motifs_present,
            motifs_missed=motifs_missed,
            time_trouble=time_trouble,
            blunders=blunders,
            moves=moves,
            duration_min=round(float(rng.uniform(8, 95)), 1),
        ))
        prev_result = result

    return PlayerProfile(name=name, games=games)


def _eg_probs() -> np.ndarray:
    # rook endgames are most common, matching real practice
    p = np.array([0.30, 0.14, 0.10, 0.14, 0.08, 0.10, 0.07, 0.07])
    return p / p.sum()


def _motif_probs() -> np.ndarray:
    p = np.array([0.16, 0.14, 0.07, 0.08, 0.09, 0.10, 0.10, 0.06, 0.04, 0.05, 0.03, 0.04, 0.02, 0.02])
    return p / p.sum()
