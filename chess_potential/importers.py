"""Map raw Lichess / Chess.com games into `PlayerProfile` objects.

What is measured from real data vs estimated, by platform:

  Real (both)      : ratings, results, openings, game volume, improvement
                     velocity, time class.
  Real (Lichess)   : per-game blunder/mistake/inaccuracy counts and accuracy
                     (for analysed games), move clocks -> time trouble.
  Real (Chess.com) : final-position FEN -> endgame type, overall accuracy
                     (for analysed games), %clk -> time trouble.
  Estimated        : per-phase accuracy (split from the overall figure), and
                     accuracy/blunders for games that were never analysed.
  Not available    : per-move tactical *motif* identification — that genuinely
                     requires local engine (Stockfish) analysis, so motif lists
                     are left empty and the report says so rather than inventing
                     them.

`entered_endgame_winning`/`converted` for API data are a *proxy*: any reached
endgame is treated as "to be converted", and conversion = winning that game.
This measures endgame win-rate by type (a real weakness signal) rather than
true winning-position conversion, which would also need engine evals.
"""

from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
import re
import numpy as np

from .profile import Game, PlayerProfile, ENDGAME_TYPES

# Chess.com result strings -> score for that side.
_WIN = {"win"}
_DRAW = {"agreed", "repetition", "stalemate", "insufficient",
         "50move", "timevsinsufficient"}
# everything else (checkmated, resigned, timeout, abandoned, lose, ...) = loss


# --------------------------------------------------------------------------
# FEN endgame classification (pure string parsing, no chess library)
# --------------------------------------------------------------------------
def _square_is_light(file_idx: int, rank_idx: int) -> bool:
    return (file_idx + rank_idx) % 2 == 1


def classify_endgame(fen: str) -> tuple[bool, str | None]:
    """Return (reached_endgame, endgame_type) from a final-position FEN."""
    try:
        board = fen.split()[0]
    except Exception:
        return False, None

    counts = Counter(c for c in board if c.isalpha())
    p = {k: counts.get(k, 0) + counts.get(k.upper(), 0) for k in "pnbrq"}
    minors = p["n"] + p["b"]
    majors = p["r"] + p["q"]
    non_king = sum(p.values())

    # Heuristic: it's an endgame once queens are off and material is light,
    # or when very few pieces remain regardless.
    is_endgame = (p["q"] == 0 and minors + majors <= 5) or (non_king <= 6)
    if not is_endgame:
        return False, None

    if minors + majors == 0:
        return True, "pawn"
    if p["q"] >= 1 and p["r"] == 0:
        return True, "queen"
    if p["r"] >= 1 and p["q"] == 0 and minors == 0:
        return True, "rook"
    if p["r"] >= 1 and minors >= 1 and p["q"] == 0:
        return True, "rook_and_minor"
    if p["b"] == 2 and p["n"] == 0 and p["r"] == 0 and p["q"] == 0:
        # two bishops: opposite-coloured if they sit on different square colours
        squares = _bishop_square_colors(board)
        if len(squares) == 2 and squares[0] != squares[1]:
            return True, "opposite_bishops"
        return True, "bishop"
    if p["n"] >= 1 and p["b"] == 0 and p["r"] == 0 and p["q"] == 0:
        return True, "knight"
    if p["b"] >= 1 and p["n"] == 0 and p["r"] == 0 and p["q"] == 0:
        return True, "bishop"
    return True, "minor_piece"


def _bishop_square_colors(board_field: str) -> list[bool]:
    """Light/dark square color for each bishop in the placement field."""
    colors = []
    ranks = board_field.split("/")
    for r_idx, rank in enumerate(ranks):           # rank 0 = 8th rank (top)
        f_idx = 0
        for ch in rank:
            if ch.isdigit():
                f_idx += int(ch)
            else:
                if ch in "bB":
                    colors.append(_square_is_light(f_idx, 7 - r_idx))
                f_idx += 1
    return colors


# --------------------------------------------------------------------------
# shared estimators
# --------------------------------------------------------------------------
def _estimate_accuracy(rating: int, score: float) -> float:
    """Plausible engine-style accuracy for an UN-analysed game, from rating."""
    base = 56 + (rating - 1000) * 0.018          # ~56% at 1000, ~83% at 2500
    base += (score - 0.5) * 6                     # winners play a bit cleaner
    return float(np.clip(base, 35, 96))


def _opening_family(name: str) -> str:
    """Reduce a full opening name to its family (before the first comma/colon)."""
    return re.split(r"[:,]", name)[0].strip() if name else "Unknown"


# --------------------------------------------------------------------------
# Lichess
# --------------------------------------------------------------------------
def build_profile_from_lichess(raw_games: list[dict], username: str,
                               pool: str | None = None) -> tuple[PlayerProfile, dict]:
    uname = username.lower()

    # choose a single rating pool (perf) so the rating history is coherent
    perf_counts = Counter(g.get("perf") for g in raw_games if g.get("perf"))
    chosen = pool or (perf_counts.most_common(1)[0][0] if perf_counts else None)
    pool_games = [g for g in raw_games if g.get("perf") == chosen] or raw_games

    games: list[Game] = []
    analysed = 0
    for g in pool_games:
        players = g.get("players", {})
        white, black = players.get("white", {}), players.get("black", {})
        wname = (white.get("user") or {}).get("id", "").lower()
        color = "white" if wname == uname else "black"
        me = white if color == "white" else black
        opp = black if color == "white" else white

        winner = g.get("winner")
        score = 0.5 if winner is None else (1.0 if winner == color else 0.0)

        moves = (g.get("moves") or "").split()
        n_moves = (len(moves) + 1) // 2

        analysis = me.get("analysis") or {}
        if analysis:
            analysed += 1
            acc = float(analysis.get("accuracy", _estimate_accuracy(me.get("rating", 1500), score)))
            blunders = int(analysis.get("blunder", 0))
        else:
            acc = _estimate_accuracy(me.get("rating", 1500), score)
            blunders = max(0, round((100 - acc) / 12))

        reached_eg = n_moves >= 40                    # no final FEN here -> heuristic
        tt = _lichess_time_trouble(g, color)

        opening = g.get("opening") or {}
        games.append(Game(
            date=_ms_to_iso(g.get("createdAt")),
            color=color,
            opponent_rating=int(opp.get("rating", 1500)),
            player_rating=int(me.get("rating", 1500)),
            result=score,
            opening=_opening_family(opening.get("name", "Unknown")),
            opening_book_moves=int((opening.get("ply", 6)) // 2),
            acc_opening=round(acc, 1),
            acc_middlegame=round(acc, 1),
            acc_endgame=round(acc, 1) if reached_eg else None,
            reached_endgame=reached_eg,
            endgame_type=None,                        # needs final position; not in stream
            entered_endgame_winning=reached_eg,
            converted=(score == 1.0) if reached_eg else None,
            motifs_present=[], motifs_missed=[],      # require engine analysis
            time_trouble=tt,
            blunders=blunders,
            moves=n_moves,
            duration_min=_lichess_duration_min(g),
        ))

    meta = {
        "source": f"Lichess · @{username}",
        "platform": "lichess",
        "username": username,
        "pool": chosen,
        "analysed_fraction": round(analysed / max(len(games), 1), 2),
        "notes": _coverage_notes("lichess", analysed, len(games)),
    }
    profile = PlayerProfile(name=f"{username} (Lichess)", games=games, source_meta=meta)
    return profile, meta


def _lichess_time_trouble(g: dict, color: str) -> bool:
    clocks = g.get("clocks")
    if not clocks:
        return False
    start = 0 if color == "white" else 1
    mine = clocks[start::2]
    if not mine:
        return False
    initial = clocks[0] if clocks else 0
    threshold = max(1000, 0.10 * initial)             # <10s or <10% of base, centisec
    return min(mine) < threshold


def _lichess_duration_min(g: dict) -> float:
    a, b = g.get("createdAt"), g.get("lastMoveAt")
    if a and b and b > a:
        return round((b - a) / 60000.0, 1)
    return 0.0


def _ms_to_iso(ms: int | None) -> str:
    if not ms:
        return datetime.now(timezone.utc).date().isoformat()
    return datetime.fromtimestamp(ms / 1000.0, tz=timezone.utc).date().isoformat()


# --------------------------------------------------------------------------
# Chess.com
# --------------------------------------------------------------------------
def build_profile_from_chesscom(raw_games: list[dict], username: str,
                                pool: str | None = None) -> tuple[PlayerProfile, dict]:
    uname = username.lower()

    class_counts = Counter(g.get("time_class") for g in raw_games if g.get("time_class"))
    chosen = pool or (class_counts.most_common(1)[0][0] if class_counts else None)
    pool_games = [g for g in raw_games if g.get("time_class") == chosen] or raw_games

    games: list[Game] = []
    analysed = 0
    for g in pool_games:
        white, black = g.get("white", {}), g.get("black", {})
        color = "white" if white.get("username", "").lower() == uname else "black"
        me = white if color == "white" else black
        opp = black if color == "white" else white
        score = _chesscom_score(me.get("result", ""))

        pgn = g.get("pgn", "")
        accs = g.get("accuracies") or {}
        if accs:
            analysed += 1
            acc = float(accs.get(color, _estimate_accuracy(me.get("rating", 1500), score)))
            blunders = max(0, round((100 - acc) / 12))
        else:
            acc = _estimate_accuracy(me.get("rating", 1500), score)
            blunders = max(0, round((100 - acc) / 12))

        reached_eg, eg_type = classify_endgame(g.get("fen", ""))
        n_moves = _pgn_movecount(pgn)
        tt = _chesscom_time_trouble(pgn, color, g.get("time_class"))

        games.append(Game(
            date=_chesscom_date(g, pgn),
            color=color,
            opponent_rating=int(opp.get("rating", 1500)),
            player_rating=int(me.get("rating", 1500)),
            result=score,
            opening=_chesscom_opening(g, pgn),
            opening_book_moves=_chesscom_book_moves(g),
            acc_opening=round(acc, 1),
            acc_middlegame=round(acc, 1),
            acc_endgame=round(acc, 1) if reached_eg else None,
            reached_endgame=reached_eg,
            endgame_type=eg_type,
            entered_endgame_winning=reached_eg,
            converted=(score == 1.0) if reached_eg else None,
            motifs_present=[], motifs_missed=[],
            time_trouble=tt,
            blunders=blunders,
            moves=n_moves,
            duration_min=0.0,
        ))

    meta = {
        "source": f"Chess.com · @{username}",
        "platform": "chesscom",
        "username": username,
        "pool": chosen,
        "analysed_fraction": round(analysed / max(len(games), 1), 2),
        "notes": _coverage_notes("chesscom", analysed, len(games)),
    }
    profile = PlayerProfile(name=f"{username} (Chess.com)", games=games, source_meta=meta)
    return profile, meta


def _chesscom_score(result: str) -> float:
    if result in _WIN:
        return 1.0
    if result in _DRAW:
        return 0.5
    return 0.0


def _pgn_movecount(pgn: str) -> int:
    nums = re.findall(r"(\d+)\.", pgn)
    return int(nums[-1]) if nums else 0


def _chesscom_opening(g: dict, pgn: str) -> str:
    eco_url = g.get("eco", "")
    if "/openings/" in eco_url:
        slug = eco_url.split("/openings/")[1]
        slug = re.split(r"\.\.\.|-\d", slug)[0]       # cut at move list
        return slug.replace("-", " ").strip() or "Unknown"
    m = re.search(r'\[Opening "([^"]+)"\]', pgn)
    return m.group(1) if m else "Unknown"


def _chesscom_book_moves(g: dict) -> int:
    eco_url = g.get("eco", "")
    nums = re.findall(r"\.(\d+)\.", eco_url) or re.findall(r"(\d+)\.", eco_url)
    return int(nums[-1]) if nums else 6


def _chesscom_date(g: dict, pgn: str) -> str:
    end = g.get("end_time")
    if end:
        return datetime.fromtimestamp(end, tz=timezone.utc).date().isoformat()
    m = re.search(r'\[UTCDate "([^"]+)"\]', pgn) or re.search(r'\[Date "([^"]+)"\]', pgn)
    if m:
        return m.group(1).replace(".", "-")
    return datetime.now(timezone.utc).date().isoformat()


def _chesscom_time_trouble(pgn: str, color: str, time_class: str | None) -> bool:
    if time_class == "daily":
        return False
    clks = re.findall(r"\[%clk (\d+):(\d+):([\d.]+)\]", pgn)
    if not clks:
        return False
    secs = [int(h) * 3600 + int(m) * 60 + float(s) for h, m, s in clks]
    start = 0 if color == "white" else 1
    mine = secs[start::2]
    if not mine:
        return False
    initial = max(secs) if secs else 0
    threshold = max(20.0, 0.10 * initial)             # <20s or <10% of base
    return min(mine) < threshold


def _coverage_notes(platform: str, analysed: int, total: int) -> list[str]:
    notes = []
    if analysed < total:
        pct = 100 * analysed / max(total, 1)
        notes.append(
            f"{analysed}/{total} games had server-side accuracy analysis ({pct:.0f}%); "
            f"the rest use rating-based accuracy estimates."
        )
    notes.append(
        "Tactical motif breakdown (pins, forks, etc.) needs local engine analysis "
        "and is not available from the public API, so motif charts may be sparse."
    )
    if platform == "lichess":
        notes.append("Endgame *type* classification is unavailable for Lichess "
                     "(no final position in the games stream); endgame win-rate is still tracked.")
    else:
        notes.append("Endgame conversion here means win-rate by endgame type "
                     "(true winning-position conversion would need engine evals).")
    return notes
