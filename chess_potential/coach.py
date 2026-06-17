"""Coach-layer analytics: the parts that make a report feel like a human coach.

Builds, from already-computed features / simulations:
  * future_predictor  — 3 / 6 / 12-month projections, peak, single confidence %
  * title_probabilities — odds of 1800/2000/2200 and FM/IM/GM over a career
  * tournament_readiness — 0-100 score + component breakdown
  * mistake_predictions — pre-game "most likely errors" with a coach-style WHY
  * category_heatmap — rating-loss across openings/middlegame/endgame/tactics/
                       time pressure/piece activity
  * badges — gamification achievements derived from this report
  * improvement_roadmap — 30 / 90 / 365-day plans
  * simple_english — plain-language summary + answers to the 10 key questions
"""

from __future__ import annotations

import numpy as np

from .features import PlayerFeatures
from .probability import milestone_probabilities

# FIDE title rating floors (approximate, by published rating).
TITLE_FLOORS = [
    (1800, "1800", "Strong club player"),
    (2000, "2000", "Expert / candidate master strength"),
    (2200, "2200 (CM)", "Candidate Master level"),
    (2300, "2300 (FM)", "FIDE Master strength"),
    (2400, "2400 (IM)", "International Master strength"),
    (2500, "2500 (GM)", "Grandmaster strength"),
]


# --------------------------------------------------------------------------
def future_predictor(current: float, short_paths: np.ndarray,
                     long_paths: np.ndarray, feats: PlayerFeatures,
                     ceiling: float) -> dict:
    def at(paths, month):
        m = min(month, paths.shape[1] - 1)
        col = paths[:, m]
        return {
            "median": int(round(np.percentile(col, 50))),
            "low": int(round(np.percentile(col, 15))),
            "high": int(round(np.percentile(col, 85))),
        }

    peak_per_path = long_paths.max(axis=1)
    peak = {
        "median": int(round(np.percentile(peak_per_path, 50))),
        "low": int(round(np.percentile(peak_per_path, 15))),
        "high": int(round(np.percentile(peak_per_path, 85))),
    }

    # one headline confidence number: more games + steadier trend => higher
    data_factor = feats.n_games / (feats.n_games + 50)
    stability = 1.0 / (1.0 + feats.velocity_std / 6.0)
    confidence = int(round(np.clip(35 + 55 * data_factor * stability, 35, 95)))

    return {
        "current": int(round(current)),
        "m3": at(short_paths, 3),
        "m6": at(short_paths, 6),
        "m12": at(short_paths, 12),
        "peak": peak,
        "confidence_pct": confidence,
    }


def title_probabilities(long_paths: np.ndarray, current: float) -> list[dict]:
    targets = [f for f, _, _ in TITLE_FLOORS]
    probs = milestone_probabilities(long_paths, targets, current)
    out = []
    for (floor, label, blurb), p in zip(TITLE_FLOORS, probs):
        out.append({
            "label": label,
            "floor": floor,
            "description": blurb,
            "probability": p.probability,
            "ci_low": p.ci_low,
            "ci_high": p.ci_high,
            "already": p.already_there,
            "median_months": p.median_months_to_reach,
        })
    return out


def tournament_readiness(feats: PlayerFeatures) -> dict:
    comps = {
        "Consistency": feats.consistency * 100,
        "Time management": feats.time_management * 100,
        "Blunder control": float(np.clip(100 - feats.blunder_rate * 35, 0, 100)),
        "Endgame technique": feats.endgame_conversion * 100,
        "Tactical sharpness": feats.tactical_accuracy * 100,
        "Composure (anti-tilt)": float(np.clip(100 - feats.tilt_after_loss * 6, 0, 100)),
    }
    score = int(round(np.mean(list(comps.values()))))
    if score >= 75:
        verdict = "Tournament-ready — your results should reflect your true strength."
    elif score >= 60:
        verdict = "Mostly ready — tighten one or two areas before a serious event."
    else:
        verdict = "Not yet match-tough — shore up the weak components first."
    return {"score": score, "verdict": verdict,
            "components": {k: round(v, 1) for k, v in comps.items()}}


# --------------------------------------------------------------------------
def mistake_predictions(feats: PlayerFeatures) -> list[dict]:
    """Pre-game 'most likely errors' with probabilities and a coach-style WHY.

    Heuristic (not engine-derived): probabilities come from the player's real
    blunder rate, time-trouble rate, endgame results and (when available)
    measured motif miss-rates. The WHY mimics the human thought process that
    typically leads to each error — coaching, not Stockfish.
    """
    out = []
    has_motifs = sum(feats.motif_exposure.values()) >= 5
    mr = feats.motif_miss_rate
    br = feats.blunder_rate

    def add(label, prob, why):
        out.append({"error": label, "probability": round(float(np.clip(prob, 0.02, 0.97)), 2),
                    "why": why})

    # tactical oversights
    if has_motifs:
        fork = mr.get("fork", 0) + mr.get("double_attack", 0) / 2
        add("Missing a knight fork / double attack",
            max(fork, br / 4),
            "You tend to look at your own plan first; a knight jumping into a forking square "
            "is easy to miss when you're focused on attacking, not on what the opponent threatens.")
        add("Walking into a pin",
            mr.get("pin", br / 4),
            "Pins are quiet — nothing is captured immediately — so they slip past a quick scan. "
            "You likely developed naturally without checking which pieces were stuck to the king/queen.")
        add("Back-rank vulnerability",
            mr.get("back_rank", br / 5),
            "When you castle and never make luft, the back rank stays weak. Under pressure you "
            "defend the wrong square and a rook or queen crashes in on the 1st/8th rank.")
    else:
        add("Tactical oversight (fork/pin/skewer)",
            min(br / 2.2, 0.9),
            "With your current blunder rate, a tactic gets missed roughly this often. You probably "
            "saw a good-looking move and played it before checking the opponent's reply.")
        add("Back-rank or loose-piece blunder",
            min(br / 3.0, 0.7),
            "Loose pieces drop off when you commit to a plan without a quick 'is anything hanging?' check.")

    # time trouble
    add("Blunder in time trouble",
        feats.time_trouble_rate * (1.0 + br / 3),
        f"You reach time trouble in about {feats.time_trouble_rate*100:.0f}% of games. When the clock "
        "is low you stop calculating and play on feel, which is exactly when oversights spike.")

    # endgame
    eg_weak = 1 - feats.endgame_conversion
    add("Endgame inaccuracy that drops half/full point",
        np.clip(eg_weak * 0.8 + 0.1, 0.05, 0.9),
        "In simplified positions you relax, but endgames reward precise technique. A single loose "
        "king move or wrong pawn push turns a win into a draw.")

    # premature pawn pushes / positional
    add("Premature or weakening pawn push",
        np.clip((1 - feats.positional) * 0.6, 0.05, 0.8),
        "When you don't have a clear plan you push a pawn 'to do something'. It often creates a "
        "permanent weakness the opponent targets later.")

    out.sort(key=lambda d: d["probability"], reverse=True)
    return out[:6]


# --------------------------------------------------------------------------
def category_heatmap(feats: PlayerFeatures, weaknesses) -> dict:
    """Proficiency and estimated rating-loss per high-level category."""
    acc = feats.acc_by_phase
    eg_acc = acc["endgame"] if acc["endgame"] == acc["endgame"] else 60.0

    prof = {
        "Openings": feats.opening_prep_depth * 100 * 0.5 + acc["opening"] * 0.5,
        "Middlegame": acc["middlegame"],
        "Endgame": 0.5 * feats.endgame_conversion * 100 + 0.5 * eg_acc,
        "Tactics": feats.tactical_accuracy * 100,
        "Time Pressure": feats.time_management * 100,
        "Piece Activity": feats.positional * 100,
    }
    prof = {k: float(np.clip(v, 0, 100)) for k, v in prof.items()}
    # rating-loss proxy: how far below 'solid' (75) each category sits
    loss = {k: round(max(0.0, 75 - v), 1) for k, v in prof.items()}
    worst = max(loss, key=loss.get)
    return {
        "categories": list(prof.keys()),
        "proficiency": [round(v, 1) for v in prof.values()],
        "rating_loss": [loss[k] for k in prof],
        "worst_category": worst,
    }


# --------------------------------------------------------------------------
def badges(feats: PlayerFeatures, strength, gm_top: dict | None) -> list[dict]:
    b = []

    def add(name, tier, desc):
        b.append({"name": name, "tier": tier, "desc": desc})

    if feats.tactical_accuracy >= 0.7:
        add("Tactical Sniper", "gold", "You rarely miss a tactic that appears.")
    if feats.endgame_conversion >= 0.75:
        add("Endgame Technician", "gold", "You convert winning endgames reliably.")
    elif feats.endgame_conversion < 0.55:
        add("Endgame Apprentice", "bronze", "Endgames are a growth area — points are waiting here.")
    if feats.consistency >= 0.7:
        add("Steady Hand", "silver", "Your play is consistent game to game.")
    if feats.time_management >= 0.75:
        add("Clock Master", "silver", "You manage your clock well.")
    elif feats.time_management < 0.5:
        add("Time Scrambler", "bronze", "The clock is costing you points.")
    if feats.improvement_velocity >= 6:
        add("Rising Star", "gold", f"Climbing ~{feats.improvement_velocity:.0f} Elo/month.")
    if feats.games_per_month >= 10:
        add("Iron Player", "silver", "High game volume — great for pattern learning.")
    if strength.estimate >= 2000:
        add("Expert Class", "gold", "You've crossed 2000-level strength.")
    if gm_top:
        add(f"Plays like {gm_top['name'].split()[-1]}",
            "special", f"Your style most resembles {gm_top['name']}.")
    if not b:
        add("On the Path", "bronze", "Keep playing — your DNA is taking shape.")
    return b


# --------------------------------------------------------------------------
def improvement_roadmap(feats: PlayerFeatures, weaknesses, current: float) -> dict:
    plan = weaknesses.improvement_plan
    top_areas = [a["area"] for a in plan[:3]] or ["Tactics"]
    eg = weaknesses.endgame_weaknesses
    op = weaknesses.opening_weaknesses
    eg_txt = (", ".join(e["endgame_type"] for e in eg[:2]) if eg else "rook and pawn endgames")
    op_txt = (", ".join(o["opening"] for o in op[:2]) if op else "your main openings")

    day30 = [
        {"area": "Tactics", "task": "15 minutes of tactics puzzles daily, focused on "
         f"{top_areas[0].lower()}. Track your accuracy."},
        {"area": "Endgames", "task": f"Learn the basics of {eg_txt}. Drill 10 key positions to "
         "automatic recognition."},
        {"area": "Blunder check", "task": "Before every move, run a 5-second check: any checks, "
         "captures or threats? Cut your blunders in half."},
        {"area": "Game review", "task": "Review 2 of your own losses per week and write one sentence "
         "on why you lost."},
    ]
    day90 = [
        {"area": "Openings", "task": f"Build a tight 8-10 move repertoire for {op_txt}; drill the 3 "
         "most common replies until they're second nature."},
        {"area": "Endgames", "task": "Work through a structured endgame course (rook endgames first) "
         "— 2 sessions/week."},
        {"area": "Calculation", "task": "3x/week: calculate sharp positions to the end without moving "
         "the pieces, then check with an engine."},
        {"area": "Time management", "task": "Play longer time controls and consciously budget your "
         "clock per phase."},
        {"area": "Tournaments", "task": "Play one rated event (online or local) to test progress under "
         "pressure."},
    ]
    year1 = [
        {"area": "Mastery", "task": f"Reach solid technique in {eg_txt}; revisit and deepen your "
         f"repertoire in {op_txt}."},
        {"area": "Pattern bank", "task": "Solve 3,000+ tactics over the year to build long-term "
         "pattern memory."},
        {"area": "Annotated games", "task": "Study one master game per week in your openings; absorb "
         "the typical plans and structures."},
        {"area": "Competition", "task": "Play 4-6 rated tournaments; analyse every game afterward and "
         "feed weaknesses back into this plan."},
        {"area": "Coaching", "task": "Consider periodic coaching to fix blind spots faster than "
         "self-study alone."},
    ]
    return {"day30": day30, "day90": day90, "year1": year1}


# --------------------------------------------------------------------------
def simple_english(player, strength, feats, future, milestones, training,
                   weaknesses, gm_top, readiness) -> dict:
    """Plain-language summary + answers to the 10 mandatory questions."""
    dna = feats.dna
    # judge strength/weakness on chess *skill* axes, not raw game volume
    skill = {k: v for k, v in dna.items() if k != "Activity"}
    strongest = max(skill, key=skill.get)
    weakest = min(skill, key=skill.get)

    # find the biggest concrete weakness for the headline
    eg = weaknesses.endgame_weaknesses
    psych = [p for p in weaknesses.psychological if p["severity"] in ("moderate", "high")]
    weak_phrase = _plain_weakness(weakest, eg, psych, feats)

    # next reachable target
    nxt = next((m for m in milestones if not m["already_there"]), None)
    nxt_txt = ""
    if nxt:
        tr = next((t for t in training["estimates"] if t["target"] == nxt["target"]), None)
        if tr and not tr["already_there"]:
            nxt_txt = (f"To reach {nxt['target']}, expect about {tr['hours']} hours of focused study "
                       f"(~{tr['months_at_budget']} months at {training['weekly_hours_budget']}h/week) — "
                       f"roughly a {nxt['probability']*100:.0f}% chance if you keep improving.")

    paragraphs = [
        f"Your biggest strength is {_plain_axis(strongest)}. You do this better than most players "
        f"around your level, and it's the part of your game to keep leaning on.",
        f"Your biggest weakness is {weak_phrase} This is where you're quietly losing rating points — "
        f"many of your worst results trace back to it.",
        (f"Right now you play at roughly {strength.estimate} strength (give or take "
         f"{strength.ci_high - strength.estimate}). If you keep your current habits, you're likely "
         f"around {future['m6']['median']} in 6 months and {future['m12']['median']} in a year "
         f"({future['confidence_pct']}% confidence). " + nxt_txt).strip(),
        (f"In short: protect your {_plain_axis(strongest).split(' ')[0]}, fix {weak_phrase.rstrip('. ')}, "
         f"and your rating should climb meaningfully. Your style most resembles "
         f"{gm_top['name']} — {gm_top['style']}." if gm_top else ""),
    ]

    q_and_a = {
        "How strong am I really?":
            f"About {strength.estimate} (95% range {strength.ci_low}-{strength.ci_high}). Your recent "
            f"results alone rate you around {strength.performance_rating}.",
        "Why am I losing games?":
            f"Mostly through {weak_phrase.rstrip('. ')} and blunders "
            f"({feats.blunder_rate:.1f} per game on average).",
        "What mistakes do I repeatedly make?":
            "; ".join(m["motif"] for m in weaknesses.predicted_mistakes[:3]) or
            "Your most common errors are tactical oversights and endgame slips.",
        "What is holding back my rating?":
            f"Your weakest area is {_plain_axis(weakest)}, and "
            f"{'time trouble' if feats.time_trouble_rate>0.2 else 'inconsistency'} adds avoidable losses.",
        "What should I study next?":
            (weaknesses.improvement_plan[0]["focus"] if weaknesses.improvement_plan
             else "Tactics and basic endgames."),
        "How much can I realistically improve?":
            f"Your projected peak is around {future['peak']['median']} "
            f"({future['peak']['low']}-{future['peak']['high']}) if you train consistently.",
        "How long will it take?":
            (nxt_txt or "You're already near your current ceiling; gains will be gradual."),
        "What is my chess identity?":
            f"A {_style_label(dna)} player — strong at {_plain_axis(strongest).split(' (')[0]}, "
            f"still building {_plain_axis(weakest).split(' (')[0]}.",
        "Which grandmaster do I resemble?":
            (f"{gm_top['name']} ({gm_top['similarity_pct']}% style match) — {gm_top['style']}."
             if gm_top else "No strong match yet."),
        "What should I do tomorrow to get better?":
            "Do 15 minutes of tactics, play one slow game, and run a blunder-check before every move.",
    }
    return {"paragraphs": [p for p in paragraphs if p], "q_and_a": q_and_a,
            "readiness_line": readiness["verdict"]}


# ---- small plain-language helpers ----------------------------------------
_AXIS_PLAIN = {
    "Tactics": "tactical vision (spotting attacks and combinations)",
    "Calculation": "calculation (seeing several moves ahead accurately)",
    "Positional": "positional play (good piece placement and plans)",
    "Openings": "opening preparation (knowing your first moves well)",
    "Endgames": "endgames (winning the final phase with few pieces)",
    "Time Mgmt": "clock management (not running low on time)",
    "Consistency": "consistency (playing at a steady level)",
    "Activity": "activity (playing enough games to stay sharp)",
}


def _plain_axis(axis: str) -> str:
    return _AXIS_PLAIN.get(axis, axis.lower())


def _plain_weakness(weakest_axis, eg, psych, feats) -> str:
    if eg:
        return f"converting winning positions and {eg[0]['endgame_type'].lower()}."
    if psych and "time" in psych[0]["pattern"].lower():
        return "blundering when short on time."
    if psych and "tilt" in psych[0]["pattern"].lower():
        return "playing worse right after a loss (tilt)."
    return _plain_axis(weakest_axis).split(" (")[0] + "."


def _style_label(dna: dict) -> str:
    if dna["Tactics"] >= 65 and dna["Activity"] >= 60:
        return "sharp, attacking"
    if dna["Positional"] >= 65 and dna["Consistency"] >= 65:
        return "solid, positional"
    if dna["Endgames"] >= 70:
        return "technical, endgame-oriented"
    return "developing all-rounder"
