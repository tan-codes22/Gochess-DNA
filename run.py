#!/usr/bin/env python3
"""Command-line entry point for the Chess Potential & Weakness Prediction Engine.

Examples
--------
  # Run on the bundled synthetic player, write report + dashboard:
  python run.py

  # Analyse a real player profile (JSON in PlayerProfile.to_dict() format):
  python run.py --input my_player.json

  # Customize study budget and simulation size:
  python run.py --weekly-hours 12 --sims 10000 --out report

  # Just regenerate / save the sample profile to inspect the data format:
  python run.py --save-sample sample_player.json
"""

from __future__ import annotations

import argparse
import json
import os
import webbrowser

from chess_potential.profile import PlayerProfile
from chess_potential.sample_data import generate_player
from chess_potential.engine import analyze_player
from chess_potential.dashboard import write_dashboard


def main() -> None:
    ap = argparse.ArgumentParser(description="Chess Potential & Weakness Prediction Engine")
    ap.add_argument("--input", help="Path to a player profile JSON. If omitted, a sample player is generated.")
    ap.add_argument("--lichess", metavar="USERNAME", help="Fetch & analyze a Lichess user's recent games.")
    ap.add_argument("--chesscom", metavar="USERNAME", help="Fetch & analyze a Chess.com user's recent games.")
    ap.add_argument("--token", help="Optional Lichess API token (raises rate limits).")
    ap.add_argument("--max", type=int, default=80, help="Max games to fetch from a platform (default: 80).")
    ap.add_argument("--serve", action="store_true", help="Launch the live username-search web app.")
    ap.add_argument("--port", type=int, default=8770, help="Port for --serve (default: 8770).")
    ap.add_argument("--out", default="report", help="Output basename (default: report).")
    ap.add_argument("--weekly-hours", type=float, default=8.0, help="Weekly study-hour budget (default: 8).")
    ap.add_argument("--sims", type=int, default=6000, help="Monte-Carlo simulations (default: 6000).")
    ap.add_argument("--seed", type=int, default=1, help="Random seed for simulation reproducibility.")
    ap.add_argument("--save-sample", help="Generate the sample player and save it to this path, then exit.")
    ap.add_argument("--no-open", action="store_true", help="Do not auto-open the dashboard in a browser.")
    args = ap.parse_args()

    if args.serve:
        from chess_potential.server import serve
        if not args.no_open and "PORT" not in os.environ:
            try:
                webbrowser.open(f"http://localhost:{args.port}")
            except Exception:
                pass
        serve(port=args.port)
        return

    if args.save_sample:
        generate_player().save(args.save_sample)
        print(f"Sample player saved to {args.save_sample}")
        return

    if args.lichess or args.chesscom:
        from chess_potential.fetchers import fetch_lichess, fetch_chesscom, FetchError
        from chess_potential.importers import (build_profile_from_lichess,
                                               build_profile_from_chesscom)
        try:
            if args.lichess:
                print(f"Fetching up to {args.max} games for Lichess user '{args.lichess}'…")
                raw = fetch_lichess(args.lichess, token=args.token, max_games=args.max)
                profile, meta = build_profile_from_lichess(raw, args.lichess)
            else:
                print(f"Fetching up to {args.max} games for Chess.com user '{args.chesscom}'…")
                raw = fetch_chesscom(args.chesscom, max_games=args.max)
                profile, meta = build_profile_from_chesscom(raw, args.chesscom)
        except FetchError as e:
            print(f"Error: {e}")
            raise SystemExit(1)
        print(f"Imported {len(profile.games)} games (rating pool: {meta.get('pool')}).")
    elif args.input:
        profile = PlayerProfile.load(args.input)
        print(f"Loaded profile '{profile.name}' ({len(profile.games)} games) from {args.input}")
    else:
        profile = generate_player()
        print(f"No --input given; using bundled synthetic player '{profile.name}' ({len(profile.games)} games).")

    results = analyze_player(profile, weekly_hours=args.weekly_hours,
                             n_sims=args.sims, seed=args.seed)

    json_path = f"{args.out}.json"
    html_path = f"{args.out}.html"
    with open(json_path, "w") as f:
        json.dump(results, f, indent=2, default=float)
    write_dashboard(results, html_path)

    _print_summary(results)
    print(f"\nFull results : {json_path}")
    print(f"Dashboard    : {html_path}")

    if not args.no_open:
        try:
            webbrowser.open("file://" + os.path.abspath(html_path))
        except Exception:
            pass


def _print_summary(r: dict) -> None:
    cs = r["current_strength"]
    tr = r["trajectory"]
    print("\n" + "=" * 64)
    print(f"  {r['player']} — Potential & Weakness Summary")
    print("=" * 64)
    print(f"  Estimated strength : {cs['estimate']} Elo  (95% CI {cs['ci_low']}–{cs['ci_high']})")
    print(f"  Performance rating : {cs['performance_rating']}  |  feature Elo: {cs['feature_elo']}")
    print(f"  Potential ceiling  : {r['potential_model']['potential_ceiling']} "
          f"(CI {r['potential_model']['ceiling_ci'][0]}–{r['potential_model']['ceiling_ci'][1]})")
    print(f"  Projected in {r['generated_for_horizon_months']}mo : {tr['final_median']} "
          f"(CI {tr['final_ci'][0]}–{tr['final_ci'][1]})")
    print(f"  Learning quality   : {r['potential_model']['learning_quality']*100:.0f}%  |  "
          f"velocity {r['features']['improvement_velocity_elo_per_month']} Elo/mo")

    print("\n  Probability of reaching targets (within horizon):")
    te = {e["target"]: e for e in r["training_requirements"]["estimates"]}
    for m in r["milestone_probabilities"]:
        t = m["target"]
        hrs = te[t]
        if m["already_there"]:
            print(f"    {t:>4} : already achieved")
            continue
        tt = f", ~{m['median_months_to_reach']:.0f}mo" if m["median_months_to_reach"] is not None else ""
        hr = f"{hrs['hours']:>5}h" if not hrs["already_there"] else "   0h"
        print(f"    {t:>4} : {m['probability']*100:5.1f}%  (CI {m['ci_low']*100:4.1f}–{m['ci_high']*100:4.1f}%)"
              f"  | train {hr}{tt}")

    print("\n  Top predicted weaknesses:")
    for p in r["weaknesses"]["predicted_mistakes"][:3]:
        print(f"    · {p['motif']}: {p['miss_rate']*100:.0f}% miss rate (risk {p['risk_score']})")
    for e in r["weaknesses"]["endgame_weaknesses"][:2]:
        print(f"    · {e['endgame_type']}: {e['conversion_pct']:.0f}% conversion")

    print("\n  Improvement plan (top 3):")
    for a in r["weaknesses"]["improvement_plan"][:3]:
        print(f"    #{a['priority']} {a['area']} — {a['weekly_share_pct']}% of study")
    print("=" * 64)


if __name__ == "__main__":
    main()
