# Chess Potential & Weakness Prediction Engine

Demo Link : https://gochess-dna.onrender.com/

A dependency-light (numpy-only) engine that turns a player's game history into
forward-looking predictions and a personalized improvement plan, then renders
everything to a self-contained interactive HTML dashboard.

## What it produces

**Potential Prediction Engine**
1. **Current estimated FIDE strength** — inverse-variance blend of recent
   performance rating, listed rating, and a feature-based Elo, with a 95% CI.
2. **Future rating trajectory** — bounded (logistic) growth toward a personal
   potential ceiling, Monte-Carlo simulated, reported as a median path with
   50% and 90% confidence bands.
3. **Required training hours** — integrates an exponential per-Elo-point cost
   curve from current rating to each target, scaled by learning efficiency,
   with an optimistic–pessimistic range and a calendar estimate.
4. **Probability of reaching 1600 / 1800 / 2000 / 2200 / 2400** — fraction of
   simulated paths crossing each milestone within the horizon, each with a 95%
   CI and an expected time-to-target.

All inputs are used: historical games, improvement velocity, tactical accuracy,
endgame conversion, opening prep depth, consistency, time management and game
volume (see `features.py`).

**Weakness Prediction Engine**
- Predicted future mistakes (ranked by miss-rate × frequency × severity)
- Recurring tactical motifs missed
- Psychological patterns (tilt after losses, time-trouble fragility, long-game
  stamina, blunder-proneness)
- Opening weaknesses (lines scoring below expectation)
- Endgame weaknesses (families with poor conversion)
- A prioritized, study-budgeted personalized improvement plan

**Visualizations** (in `report.html`)
- Rating trajectory graph with confidence bands
- Weakness heatmap (game-phase × competency)
- Improvement probability chart (with 95% CI whiskers)
- Player DNA radar chart (8 competency axes)

## Run the app (recommended)

```bash
pip install -r requirements.txt        # numpy + certifi
python run.py --serve                  # opens http://localhost:8770
```

This launches the full **Gochess Chess DNA** web app — a polished, light SaaS UI
(brand teal accent) with a prominent homepage search:

- **Search** a Chess.com username, Lichess username, or FIDE ID → games are
  fetched live, analyzed, and a complete Chess DNA report is generated.
- Every button is wired: **Analyze · Compare · Opponent Analysis · Training
  Plan · Coach Dashboard · Save · Export PDF · Share · Back · Analyze Another.**
- Proper **loading overlay, error messages, and empty states** throughout.

### Routes
| route | what it does |
|-------|--------------|
| `/` | landing: hero + search + how-it-works + reports + About Gochess |
| `/analyze?platform=&username=&max=&token=` | fetch + analyze → dashboard |
| `/compare` | two-player form → side-by-side comparison (DNA overlay + verdict) |
| `/scout?platform=&username=` | opponent scouting — "How To Beat This Opponent" |
| `/coach` | coach dashboard — every saved report, with progress columns |
| `/report/<id>` | a saved report |
| `/fide?id=` | FIDE ID → reads the official rating → rating-anchored Chess DNA report |

Saved reports persist to `./reports/*.json` and power the coach dashboard.

**Gochess is a chess coaching & player-development company.** Every page carries a
persistent footer and call-to-action with enrollment contact:
📞 +91 8762562549 · ✉️ contact.gochess@gmail.com (clickable `tel:` / `mailto:`).

## CLI / offline

```bash
python run.py                          # analyse bundled sample player, open dashboard
python run.py --lichess DrNykterstein  # one-off live report from the CLI
```

Outputs `report.json` (machine-readable) and `report.html` (self-contained dashboard).

## Coach-grade report (Gochess DNA)

Every report now reads like a personal coach, not just charts. On top of the
core predictions it includes:

- **In Simple English** (at the very end) — the whole report in plain language,
  plus direct answers to the 10 key questions ("How strong am I really?", "Why
  am I losing?", "Which grandmaster do I resemble?", "What should I do
  tomorrow?", …).
- **Future Rating Predictor** — now / 3-month / 6-month / 12-month / peak, each
  with a range, plus a single headline confidence %.
- **Title & Milestone Probability** — odds of 1800 / 2000 / 2200 and the FM /
  IM / GM rating floors over a career horizon, with confidence intervals.
- **Tournament Readiness** — a 0-100 match-toughness score with a component
  breakdown (consistency, time, blunder control, endgame, tactics, composure).
- **Mistake Prediction Engine** — your most likely errors next game, each with a
  coach-style *why* (the human thought process behind the mistake).
- **Which Grandmaster Are You?** — style similarity to 10 famous players with an
  explanation of *why* the resemblance exists.
- **Category Weakness Heatmap** — rating-loss across openings, middlegame,
  endgame, tactics, time pressure and piece activity.
- **Personalized Roadmap** — 30-day / 90-day / 1-year plans (tactics, openings,
  endgames, game review, tournaments).
- **Achievements** — badges derived from your play (gamification).
- **Navigation toolbar** — Back · Analyze Another · Compare · Save Report ·
  Export PDF · Share. *Analyze Another* returns to the search page so you can
  scan a new profile without a manual refresh; Save downloads the report,
  Export PDF uses the browser print dialog, Share copies a re-run link.

## Live player search (Lichess / Chess.com)

Analyse any real player's recent games straight from the public APIs.

**Web app** — a search box in the browser:

```bash
python run.py --serve                  # opens http://localhost:8770
```

Pick a platform, type a username, hit *Analyze* — it fetches the games and
renders the dashboard live.

**CLI** — go straight to a report:

```bash
python run.py --lichess DrNykterstein            # Lichess user
python run.py --chesscom hikaru --max 120        # Chess.com user, more games
python run.py --lichess myname --token lip_xxx   # optional Lichess token (higher rate limit)
```

Notes:
- **Chess.com needs no API key.** A **Lichess token is optional** (only raises
  rate limits) — create one at lichess.org → Preferences → API access tokens.
- Games are filtered to a single **rating pool** (the player's most-played time
  class, e.g. `blitz`/`rapid`) so the rating history stays coherent. The pool
  used is shown in the dashboard banner.
- The dashboard banner states exactly what was **measured vs estimated** for
  that data source (see "What live data gives you" below).

### What live data gives you
| Signal | Lichess | Chess.com |
|--------|---------|-----------|
| Ratings, results, openings, volume, velocity | ✅ real | ✅ real |
| Accuracy & blunder counts | ✅ real (analysed games) | ✅ accuracy (analysed games) |
| Time trouble | ✅ from move clocks | ✅ from `%clk` (live games) |
| Endgame **type** (rook/pawn/…) | ⚠️ not in API stream | ✅ from final-position FEN |
| Per-phase accuracy | ~ split from overall | ~ split from overall |
| Tactical **motif** detection (pin/fork/…) | ❌ needs local engine | ❌ needs local engine |

Where a signal isn't directly available, the engine uses a principled estimate
from the real data (e.g. tactical health from blunder rate) and **says so** —
it never fabricates specific motifs. Full per-motif and true endgame-conversion
analysis would require running Stockfish locally over each game; ask if you want
that added.

## Using your own data

```bash
python run.py --save-sample me.json    # see the expected JSON format
# ...replace with your real games (one entry per game)...
python run.py --input me.json --weekly-hours 12 --out my_report
```

A player profile is JSON in `PlayerProfile.to_dict()` format — a list of games,
each with per-phase accuracy, missed/available tactical motifs, endgame context,
opening, and time-management flags. In production you'd populate these `Game`
objects from a PGN parser or the Lichess / Chess.com APIs; the rest of the
pipeline is unchanged.

### CLI options
| flag | meaning | default |
|------|---------|---------|
| `--lichess USER` | fetch & analyze a Lichess user | — |
| `--chesscom USER` | fetch & analyze a Chess.com user | — |
| `--token TOKEN` | optional Lichess API token | — |
| `--max N` | max games to fetch from a platform | `80` |
| `--serve` | launch the live username-search web app | — |
| `--port N` | port for `--serve` | `8770` |
| `--input PATH` | player profile JSON (omit to use synthetic sample) | — |
| `--out NAME` | output basename | `report` |
| `--weekly-hours N` | study-hour budget for calendar estimates | `8` |
| `--sims N` | Monte-Carlo simulation count | `6000` |
| `--seed N` | RNG seed (reproducible simulations) | `1` |
| `--save-sample PATH` | write the sample profile and exit | — |
| `--no-open` | don't auto-open the dashboard | — |

## Architecture

```
chess_potential/
  profile.py       PlayerProfile / Game data model + (de)serialization
  sample_data.py   synthetic player with embedded, discoverable weaknesses
  fetchers.py      Lichess / Chess.com API clients (stdlib + certifi)
  importers.py     map live API games -> Game objects (+ FEN endgame classifier)
  features.py      derive aggregate skill features + DNA vector from games
  coach.py         coach layer: simple-english, future predictor, titles,
                   readiness, mistake engine, roadmap, badges, category heatmap
  gm_compare.py    grandmaster style-similarity engine
  strength.py      current FIDE strength estimate + 95% CI
  trajectory.py    potential model, Monte-Carlo simulator, trajectory bands
  probability.py   milestone probabilities + CIs + time-to-target
  training.py      training-hours integration per target
  weakness.py      weakness prediction engine + heatmap
  engine.py        orchestrator -> single results dict
  ui.py            shared design system (CSS, page shell, brand, nav, footer)
  landing.py       homepage (hero search, how-it-works, reports, About Gochess)
  dashboard.py     results dict -> premium Chess DNA report (light SaaS UI)
  compare.py       two-player comparison form + side-by-side report
  scout.py         opponent scouting ("How To Beat This Opponent")
  coach_dash.py    coach dashboard (saved reports overview)
  store.py         on-disk report store (Save + coach dashboard)
  server.py        web app: routing, loading/error/empty states, integrations
run.py             CLI entry point + console summary
```

`chess_potential.analyze_player(profile)` is the single programmatic entry
point and returns a JSON-serializable results dict.

## Now built (production app)

- ✅ **Compare Two Players** — live side-by-side with a DNA radar overlay and verdict.
- ✅ **Opponent Scouting** — "How To Beat This Opponent" with repertoire, weaknesses, recommended openings.
- ✅ **Coach Dashboard** — saved reports with strength / ceiling / velocity columns.
- ✅ **Save / Share / Export PDF** — reports persist to disk; share links re-open them.
- ✅ **FIDE-ID lookup** — best-effort official rating (FIDE serves ratings only, no games, so it prompts to connect a playing account for the full DNA).

## Still future work

- **Real human-like move analysis** — the "why you blundered" notes are
  coach-style heuristics from your blunder/time/endgame data. True per-move
  analysis (what move you considered, why it failed) needs **Stockfish + a Maia
  model** run locally over each game.
- **Accounts & multi-coach auth** — the report store is single-tenant local JSON.
- **Persistent gamification over time** — streaks/weekly goals need a saved
  history of repeated analyses per player.

## Modeling notes & honesty

- The shipped player is **synthetic**. Its embedded weaknesses (rook /
  opposite-bishop endgames, missed pins/forks/back-rank, tilt after losses,
  time trouble, a weak French as Black) are intentionally recoverable so you
  can confirm the weakness engine is finding real signal, not noise.
- Predictions are **model estimates with uncertainty**, not guarantees. The
  confidence intervals reflect (a) sampling error in performance rating, (b)
  spread across simulated trajectories, and (c) Monte-Carlo error on the
  probability estimates — each documented in the relevant module.
- The Elo-cost and growth curves use commonly-cited heuristics; calibrate the
  constants in `training.py` and `trajectory.py` against real data before
  treating the absolute numbers as authoritative.
- The dashboard loads Chart.js from a CDN; the heatmaps are pure CSS so they
  degrade gracefully offline.
- **Title odds are optimistic over the 12-year career horizon** — the potential
  model gives lower-rated players large headroom, so e.g. a club player may show
  a small but non-trivial GM probability. Treat the title/career numbers as
  "what's possible with sustained, consistent improvement", and calibrate the
  ceiling constants in `trajectory.py` against real longitudinal data before
  presenting them as authoritative.
