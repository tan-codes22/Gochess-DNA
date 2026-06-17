"""Weakness Prediction Engine.

Surfaces, from the extracted features:

  * Predicted future mistakes — motifs/situations most likely to cost points
    next, ranked by (miss-rate x exposure x severity).
  * Recurring tactical motifs missed.
  * Psychological patterns — tilt after losses, time-trouble fragility,
    long-game stamina, blunder proneness.
  * Opening weaknesses — repertoire lines scoring below expectation.
  * Endgame weaknesses — endgame families with poor conversion.
  * A prioritized, hours-budgeted personalized improvement plan.

Also produces a phase x competency *heatmap* matrix for visualization.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import numpy as np

from .features import PlayerFeatures
from .profile import MOTIFS


@dataclass
class WeaknessReport:
    predicted_mistakes: list[dict]
    recurring_motifs: list[dict]
    psychological: list[dict]
    opening_weaknesses: list[dict]
    endgame_weaknesses: list[dict]
    improvement_plan: list[dict]
    heatmap: dict = field(default_factory=dict)
    notes: list[str] = field(default_factory=list)


# Rough "points lost per occurrence" weighting for motif severity.
_MOTIF_SEVERITY = {
    "mating_net": 1.0, "back_rank": 0.85, "fork": 0.8, "double_attack": 0.8,
    "hanging_piece": 0.75, "pin": 0.7, "skewer": 0.7, "deflection": 0.65,
    "discovered_attack": 0.7, "trapped_piece": 0.6, "overloading": 0.55,
    "decoy": 0.5, "zwischenzug": 0.5, "pawn_breakthrough": 0.45,
}


def analyze_weaknesses(feats: PlayerFeatures) -> WeaknessReport:
    notes: list[str] = []
    has_motifs = sum(feats.motif_exposure.values()) >= 5

    if has_motifs:
        predicted = _predicted_mistakes(feats)
        recurring = _recurring_motifs(feats)
    else:
        # No per-move motif data (typical for API imports): fall back to a
        # data-anchored tactical assessment derived from real blunder rate.
        predicted = _tactics_from_blunders(feats)
        recurring = []
        notes.append("Per-motif tactical breakdown is unavailable for this data source; "
                     "tactical health is inferred from blunder rate and accuracy instead.")

    psych = _psychological(feats)
    openings = _opening_weaknesses(feats)
    endgames = _endgame_weaknesses(feats)
    plan = _improvement_plan(feats, predicted, psych, openings, endgames)
    heat = _heatmap(feats)
    return WeaknessReport(
        predicted_mistakes=predicted,
        recurring_motifs=recurring,
        psychological=psych,
        opening_weaknesses=openings,
        endgame_weaknesses=endgames,
        improvement_plan=plan,
        heatmap=heat,
        notes=notes,
    )


def _tactics_from_blunders(feats: PlayerFeatures) -> list[dict]:
    """Coarse tactical-risk entry when motif-level data isn't available."""
    br = feats.blunder_rate
    mid = feats.acc_by_phase["middlegame"]
    # rough per-game probability of a decisive tactical error
    risk = round(min(br, 3.0) / 3.0 * 100, 1)
    return [{
        "motif": "Tactical blunders (overall)",
        "miss_rate": round(min(br / 2.0, 1.0), 3),
        "exposure": feats.n_games,
        "severity": 1.0,
        "risk_score": risk,
        "forecast": (f"~{br:.2f} serious blunders/game and {mid:.0f}% middlegame accuracy "
                     f"— sharpen pattern recognition and pre-move blunder checks."),
    }]


def _predicted_mistakes(feats: PlayerFeatures) -> list[dict]:
    out = []
    for mtf in MOTIFS:
        rate = feats.motif_miss_rate.get(mtf, 0.0)
        exp = feats.motif_exposure.get(mtf, 0)
        sev = _MOTIF_SEVERITY.get(mtf, 0.5)
        if exp < 2:
            continue
        # expected points lost per 100 games from this motif
        risk = rate * (exp / max(feats.n_games, 1)) * 100 * sev
        out.append({
            "motif": mtf.replace("_", " ").title(),
            "miss_rate": round(rate, 3),
            "exposure": exp,
            "severity": sev,
            "risk_score": round(risk, 2),
            "forecast": f"~{rate*100:.0f}% chance of missing a {mtf.replace('_',' ')} when it appears",
        })
    out.sort(key=lambda d: d["risk_score"], reverse=True)
    return out[:6]


def _recurring_motifs(feats: PlayerFeatures) -> list[dict]:
    items = [
        {"motif": m.replace("_", " ").title(),
         "miss_rate": round(feats.motif_miss_rate.get(m, 0.0), 3),
         "times_missed": int(round(feats.motif_miss_rate.get(m, 0.0) * feats.motif_exposure.get(m, 0))),
         "exposure": feats.motif_exposure.get(m, 0)}
        for m in MOTIFS if feats.motif_exposure.get(m, 0) >= 2
    ]
    items.sort(key=lambda d: d["miss_rate"], reverse=True)
    return items[:6]


def _psychological(feats: PlayerFeatures) -> list[dict]:
    out = []
    if feats.tilt_after_loss > 3:
        sev = "high" if feats.tilt_after_loss > 7 else "moderate"
        out.append({
            "pattern": "Tilt after losses",
            "severity": sev,
            "evidence": f"Accuracy drops {feats.tilt_after_loss:.1f} pts in the game right after a loss.",
            "remedy": "Take a fixed break after any loss; do a 2-minute reset routine before the next game.",
        })
    if feats.time_trouble_rate > 0.18:
        out.append({
            "pattern": "Time management / time trouble",
            "severity": "high" if feats.time_trouble_rate > 0.28 else "moderate",
            "evidence": (f"In time trouble {feats.time_trouble_rate*100:.0f}% of games; "
                         f"endgame accuracy falls {feats.time_trouble_acc_drop:.1f} pts when short on time."),
            "remedy": "Budget clock per phase; practice 10+5 games focusing on spending <30s on clearly-best moves.",
        })
    if feats.long_game_score < 0.45:
        out.append({
            "pattern": "Long-game stamina",
            "severity": "moderate",
            "evidence": f"Score in games over 55 moves is only {feats.long_game_score*100:.0f}%.",
            "remedy": "Endgame stamina drills; physical conditioning; rehydrate during long games.",
        })
    if feats.blunder_rate > 1.0:
        out.append({
            "pattern": "Blunder-proneness",
            "severity": "high" if feats.blunder_rate > 1.6 else "moderate",
            "evidence": f"Averaging {feats.blunder_rate:.2f} serious blunders per game.",
            "remedy": "Adopt a pre-move blunder-check (checks, captures, threats) before every move.",
        })
    if not out:
        out.append({
            "pattern": "No strong psychological red flags",
            "severity": "low",
            "evidence": "Tilt, time use, stamina and blunder rate are within healthy ranges.",
            "remedy": "Maintain current routine; revisit after the next 50 games.",
        })
    return out


def _opening_weaknesses(feats: PlayerFeatures) -> list[dict]:
    out = []
    for op, d in feats.opening_score.items():
        if d["n"] < 4:
            continue
        # expected score ~0.5 vs similar opposition; flag clearly-below lines
        if d["score"] < 0.45 or d["acc"] < 68:
            out.append({
                "opening": op,
                "games": d["n"],
                "score_pct": round(d["score"] * 100, 1),
                "opening_accuracy": round(d["acc"], 1),
                "issue": ("Low score" if d["score"] < 0.45 else "Shaky preparation"),
                "remedy": f"Rebuild a 10-12 move repertoire in the {op}; drill the 3 most common replies.",
            })
    out.sort(key=lambda d: (d["score_pct"], d["opening_accuracy"]))
    return out[:5]


def _endgame_weaknesses(feats: PlayerFeatures) -> list[dict]:
    out = []
    for t, d in feats.endgame_conv_by_type.items():
        if d["n"] is None or d["n"] < 3 or d["conv"] is None:
            continue
        if d["conv"] < 0.6:
            out.append({
                "endgame_type": t.replace("_", " ").title() + " endgames",
                "winning_positions": d["n"],
                "conversion_pct": round(d["conv"] * 100, 1),
                "remedy": f"Study {t.replace('_',' ')} endgame technique; drill 20 winning {t.replace('_',' ')} positions.",
            })
    out.sort(key=lambda d: d["conversion_pct"])
    return out[:5]


def _improvement_plan(feats, predicted, psych, openings, endgames) -> list[dict]:
    """Rank focus areas by estimated impact and allocate weekly study split."""
    areas = []

    if predicted:
        top = predicted[0]
        areas.append({
            "area": "Tactical pattern training",
            "impact": round(sum(p["risk_score"] for p in predicted[:3]), 1),
            "focus": f"Spaced-repetition puzzles on {', '.join(p['motif'] for p in predicted[:3])}.",
        })
    if endgames:
        areas.append({
            "area": "Endgame conversion",
            "impact": round(sum((60 - e["conversion_pct"]) for e in endgames) / 5, 1) + 6,
            "focus": f"Technique for {', '.join(e['endgame_type'] for e in endgames[:2])}.",
        })
    if openings:
        areas.append({
            "area": "Opening repertoire",
            "impact": round(sum((50 - o["score_pct"]) for o in openings) / 6, 1) + 4,
            "focus": f"Repair lines: {', '.join(o['opening'] for o in openings[:2])}.",
        })
    for p in psych:
        if p["severity"] in ("moderate", "high"):
            areas.append({
                "area": f"Psychology: {p['pattern']}",
                "impact": 9.0 if p["severity"] == "high" else 5.0,
                "focus": p["remedy"],
            })
    if feats.calculation < 0.55:
        areas.append({
            "area": "Calculation depth",
            "impact": 7.0,
            "focus": "Daily 'calculate to the end' exercises on 5 sharp positions, no moving pieces.",
        })

    if not areas:
        areas.append({"area": "Balanced maintenance", "impact": 5.0,
                      "focus": "Mixed tactics, one annotated master game, one endgame study daily."})

    total = sum(a["impact"] for a in areas) or 1.0
    for a in areas:
        a["weekly_share_pct"] = round(a["impact"] / total * 100, 1)
    areas.sort(key=lambda a: a["impact"], reverse=True)
    for i, a in enumerate(areas, 1):
        a["priority"] = i
    return areas


def _heatmap(feats: PlayerFeatures) -> dict:
    """Phase (rows) x competency (cols) matrix of 0..100 proficiency scores."""
    cols = ["Tactics", "Calculation", "Conversion", "Time Use", "Accuracy"]
    rows = ["Opening", "Middlegame", "Endgame"]

    acc = feats.acc_by_phase
    tac = feats.tactical_accuracy * 100
    calc = feats.calculation * 100
    conv = feats.endgame_conversion * 100
    timev = feats.time_management * 100

    def clamp(x):
        return round(float(np.clip(x, 0, 100)), 1)

    matrix = [
        # Opening
        [clamp(feats.opening_prep_depth * 100), clamp(calc * 0.9 + 8),
         clamp(50 + 10), clamp(timev + 8), clamp(acc["opening"])],
        # Middlegame
        [clamp(tac), clamp(calc), clamp(45 + tac * 0.2),
         clamp(timev), clamp(acc["middlegame"])],
        # Endgame
        [clamp(tac * 0.7 + 10), clamp(calc * 0.85 + 5), clamp(conv),
         clamp(timev - feats.time_trouble_acc_drop * 2),
         clamp(acc["endgame"] if acc["endgame"] == acc["endgame"] else 60)],
    ]
    return {"rows": rows, "cols": cols, "matrix": matrix}
