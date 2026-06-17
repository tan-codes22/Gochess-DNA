"""Opponent scouting — a 'How To Beat This Opponent' preparation report.

Built from a player's profile + their analysis results: their repertoire by
colour, the openings/phases where they score worst (steer toward these),
their strengths to avoid, recurring mistakes to provoke, and a synthesized
game plan.
"""

from __future__ import annotations

from collections import defaultdict
import numpy as np

from . import ui
from .profile import PlayerProfile


def build_scout(profile: PlayerProfile, results: dict) -> dict:
    games = profile.sorted_games
    by = {"white": defaultdict(list), "black": defaultdict(list)}
    for g in games:
        by[g.color][g.opening].append(g.result)

    def rep(color):
        items = [{"opening": op, "games": len(r), "score": round(float(np.mean(r)) * 100, 1)}
                 for op, r in by[color].items() if len(r) >= 2]
        items.sort(key=lambda d: d["games"], reverse=True)
        return items

    rep_w, rep_b = rep("white"), rep("black")

    def worst(items, k=2):
        return sorted([i for i in items if i["games"] >= 2], key=lambda d: d["score"])[:k]

    # Against THIS player: as White we choose the lines they meet as Black; pick
    # their worst-scoring Black defenses to aim for, and vice-versa.
    target_vs_black = worst(rep_b)      # they were Black here -> we are White
    target_vs_white = worst(rep_w)      # they were White here -> we are Black

    feats_dna = results["features"]["dna"]
    strong_axis = max((k for k in feats_dna if k != "Activity"), key=feats_dna.get)
    weak_axis = min((k for k in feats_dna if k != "Activity"), key=feats_dna.get)

    w = results["weaknesses"]
    eg = w["endgame_weaknesses"]
    tt = results["features"]["time_trouble_rate"]
    tilt = results["features"]["tilt_after_loss"]
    gm = (results.get("gm_comparison") or [{}])[0]

    their_weaknesses = []
    if eg:
        their_weaknesses.append(f"Poor conversion in {eg[0]['endgame_type'].lower()} ({eg[0]['conversion_pct']}%) — steer toward endgames.")
    if tt > 0.2:
        their_weaknesses.append(f"Reaches time trouble in ~{tt*100:.0f}% of games — play solidly and make them think.")
    if tilt > 4:
        their_weaknesses.append(f"Plays worse after a loss (−{tilt:.0f} accuracy) — pressure them early.")
    their_weaknesses.append(f"Weakest skill area: {weak_axis.lower()}.")
    for o in w["opening_weaknesses"][:2]:
        their_weaknesses.append(f"Struggles in the {o['opening']} ({o['score_pct']}%).")

    dangerous = [
        f"Strongest at {strong_axis.lower()} — don't enter that kind of position carelessly.",
    ]
    if gm.get("name"):
        dangerous.append(f"Plays in the style of {gm['name']} ({gm.get('style','')}).")
    best_w = sorted(rep_w, key=lambda d: d["score"], reverse=True)[:1]
    best_b = sorted(rep_b, key=lambda d: d["score"], reverse=True)[:1]
    if best_w:
        dangerous.append(f"Dangerous as White in the {best_w[0]['opening']} ({best_w[0]['score']}%).")
    if best_b:
        dangerous.append(f"Comfortable as Black in the {best_b[0]['opening']} ({best_b[0]['score']}%).")

    recommend_white = [f"Aim for the {t['opening']} — they score only {t['score']}% there as Black." for t in target_vs_black] \
        or ["Choose a solid main line and play for a long game / endgame."]
    recommend_black = [f"Invite the {t['opening']} — they score only {t['score']}% there as White." for t in target_vs_white] \
        or ["Pick a solid defense and steer toward simplified positions."]

    mistakes = [m["error"] for m in (results.get("mistake_predictions") or [])[:4]]

    how_to_beat = [
        f"Keep the game on their bad side of the board. {recommend_white[0]} {recommend_black[0]}",
        ("Trade into endgames whenever you're equal or better — "
         + (eg[0]['endgame_type'].lower() if eg else "simplified endgames")
         + " are where they leak the most points."),
        ("Give them long, tense games. " + (f"They crack under time pressure (~{tt*100:.0f}% of games). "
         if tt > 0.2 else "") + "Avoid wild tactical brawls where their "
         + strong_axis.lower() + " shines."),
        "Provoke their habitual errors: " + (", ".join(mistakes[:3]) if mistakes else "tactical oversights and endgame slips") + ".",
    ]

    return {
        "player": profile.name,
        "source": results.get("data_source"),
        "estimate": results["current_strength"]["estimate"],
        "style": gm.get("name", "—"),
        "repertoire_white": rep_w[:5],
        "repertoire_black": rep_b[:5],
        "their_weaknesses": their_weaknesses,
        "dangerous": dangerous,
        "recommend_white": recommend_white,
        "recommend_black": recommend_black,
        "common_mistakes": mistakes,
        "how_to_beat": how_to_beat,
        "share": results.get("share", {}),
    }


def render_scout(scout: dict) -> str:
    def reptable(rep):
        if not rep:
            return '<div class="empty"><div class="ico">♟</div>Not enough games.</div>'
        rows = "".join(f'<tr><td>{r["opening"]}</td><td class="num">{r["games"]}</td>'
                       f'<td class="num">{r["score"]}%</td></tr>' for r in rep)
        return f'<table><thead><tr><th>Opening</th><th class="num">Games</th><th class="num">Their score</th></tr></thead><tbody>{rows}</tbody></table>'

    def ul(items):
        return "<ul style='margin:0;padding-left:18px;color:var(--muted);font-size:13.5px'>" + \
            "".join(f"<li style='margin:6px 0'>{i}</li>" for i in items) + "</ul>"

    body = f"""
<div class="container">
  <div class="toolbar">
    <a class="btn btn-ghost btn-sm" href="/">← Home</a>
    <a class="btn btn-ghost btn-sm" href="/#search">Analyze Another</a>
    <a class="btn btn-ghost btn-sm" href="/compare">Compare</a>
    <span class="spacer"></span>
    <button class="btn btn-ghost btn-sm" onclick="window.print()">📄 PDF</button>
  </div>
  <div style="margin:8px 0 22px">
    <span class="pill teal">🛡️ Opponent Scouting</span>
    <h1 style="font-size:30px;margin-top:10px">How to beat {scout['player']}</h1>
    <div class="muted" style="margin-top:4px">Estimated strength {scout['estimate']} · style: {scout['style']}{(' · ' + scout['source']) if scout['source'] else ''}</div>
  </div>

  <div class="card pad-lg" style="background:linear-gradient(135deg,#F0FBFD,#fff);border-color:var(--teal)">
    <h2>🎯 Game Plan</h2>
    {ul(scout['how_to_beat'])}
  </div>

  <div class="grid2" style="margin-top:20px">
    <div class="card"><h2>Their Repertoire — as White</h2>{reptable(scout['repertoire_white'])}</div>
    <div class="card"><h2>Their Repertoire — as Black</h2>{reptable(scout['repertoire_black'])}</div>
  </div>

  <div class="grid2" style="margin-top:20px">
    <div class="card"><h2>✅ Openings To Use Against Them</h2>
      <h4 style="font-size:13px;color:var(--muted);margin-top:6px">When you are White</h4>{ul(scout['recommend_white'])}
      <h4 style="font-size:13px;color:var(--muted);margin-top:12px">When you are Black</h4>{ul(scout['recommend_black'])}</div>
    <div class="card"><h2>🔓 Their Weaknesses</h2>{ul(scout['their_weaknesses'])}</div>
  </div>

  <div class="grid2" style="margin-top:20px">
    <div class="card"><h2>⚠️ Dangerous Patterns — Avoid</h2>{ul(scout['dangerous'])}</div>
    <div class="card"><h2>🧠 Mistakes To Provoke</h2>{ul(scout['common_mistakes'] or ['Tactical oversights','Endgame slips'])}</div>
  </div>
</div>
"""
    return ui.page(f"Scout · {scout['player']}", body, active="", with_charts=False)
