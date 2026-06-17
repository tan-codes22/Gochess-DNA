"""Grandmaster style-comparison engine.

Compares the player's 8-axis DNA against archetypal profiles of famous players
and returns a similarity breakdown (percentages summing to 100) with a plain
explanation of *why* each resemblance exists.

The GM profiles are deliberately stylistic archetypes (not literal ratings) on
the same 0-100 axes the engine uses for every player:
Tactics, Calculation, Positional, Openings, Endgames, Time Mgmt, Consistency, Activity.
"""

from __future__ import annotations

import numpy as np

AXES = ["Tactics", "Calculation", "Positional", "Openings",
        "Endgames", "Time Mgmt", "Consistency", "Activity"]

# name -> (axis values, one-line style descriptor)
GM_PROFILES: dict[str, tuple[list[int], str]] = {
    "Magnus Carlsen":   ([88, 92, 96, 80, 99, 88, 97, 78], "universal grinder who squeezes wins from tiny edges and dry endgames"),
    "Mikhail Tal":      ([99, 90, 70, 76, 72, 82, 60, 96], "fearless attacker who sacrifices for initiative and chaos"),
    "Anatoly Karpov":   ([76, 86, 98, 88, 95, 85, 96, 55], "positional boa constrictor who slowly restricts the opponent"),
    "Garry Kasparov":   ([95, 97, 90, 98, 85, 80, 88, 92], "dynamic theoretician with crushing opening prep and calculation"),
    "Tigran Petrosian": ([68, 86, 97, 82, 90, 80, 95, 40], "prophylactic defender who prevents counterplay before it starts"),
    "Jose Capablanca":  ([80, 85, 97, 68, 99, 96, 95, 70], "effortless natural with flawless technique and endgame mastery"),
    "Viswanathan Anand":([90, 95, 88, 92, 85, 96, 85, 85], "lightning-fast intuitive player, lethal in rapid positions"),
    "Bobby Fischer":    ([93, 96, 92, 95, 93, 88, 95, 88], "relentlessly precise universal player with iron consistency"),
    "Hikaru Nakamura":  ([92, 90, 84, 85, 86, 98, 80, 90], "speed-chess specialist who thrives in time scrambles"),
    "Paul Morphy":      ([96, 88, 80, 70, 78, 92, 82, 98], "rapid-development romantic who punishes slow play with attacks"),
}


def compare_to_gms(dna: dict[str, float], top_n: int = 4) -> list[dict]:
    vec = np.array([dna.get(a, 50.0) for a in AXES], dtype=float)

    sims = []
    for name, (prof, desc) in GM_PROFILES.items():
        p = np.array(prof, dtype=float)
        dist = float(np.sqrt(np.mean((vec - p) ** 2)))     # RMS distance on 0-100
        score = np.exp(-dist / 22.0)                        # similarity kernel
        sims.append((name, score, p, desc))

    sims.sort(key=lambda t: t[1], reverse=True)
    top = sims[:top_n]
    total = sum(s for _, s, _, _ in top) or 1.0

    out = []
    for name, score, p, desc in top:
        pct = round(score / total * 100)
        out.append({
            "name": name,
            "similarity_pct": pct,
            "style": desc,
            "why": _why(vec, p, name, desc),
        })
    # fix rounding so percentages sum to 100
    drift = 100 - sum(o["similarity_pct"] for o in out)
    if out:
        out[0]["similarity_pct"] += drift
    return out


def _why(vec: np.ndarray, prof: np.ndarray, name: str, desc: str) -> str:
    # axes where both player and GM are strong (shared strengths)
    shared = [(AXES[i], (vec[i] + prof[i]) / 2)
              for i in range(len(AXES)) if vec[i] >= 60 and prof[i] >= 75]
    shared.sort(key=lambda t: t[1], reverse=True)
    short = name.split()[-1]
    if shared:
        names = _join([s[0].lower() for s in shared[:2]])
        return f"Like {short}, your game leans on {names}. You're a {desc.split(' who ')[0]}-type."
    # otherwise explain by closest single axis
    i = int(np.argmin(np.abs(vec - prof)))
    return f"Your {AXES[i].lower()} most closely tracks {short}'s profile as a {desc.split(',')[0]}."


def _join(items: list[str]) -> str:
    if len(items) == 1:
        return items[0]
    return ", ".join(items[:-1]) + " and " + items[-1]
