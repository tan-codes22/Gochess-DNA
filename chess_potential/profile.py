"""Data structures describing a player and their games.

A `Game` is one played game with per-phase accuracy, missed tactical motifs,
endgame/opening context and time-management signals. A `PlayerProfile` is a
collection of games plus light metadata. Everything the engine needs is
*derived* from these games in `features.py`, so the same pipeline works on
real data (e.g. parsed from Lichess/Chess.com/PGN) and on synthetic data.
"""

from __future__ import annotations

from dataclasses import dataclass, field, asdict
from datetime import date
from typing import Optional
import json

# The tactical motifs the engine tracks. Missing any of these in a position
# where it was available is recorded per-game in `Game.motifs_missed`.
MOTIFS = [
    "fork", "pin", "skewer", "discovered_attack", "double_attack",
    "back_rank", "hanging_piece", "deflection", "decoy", "overloading",
    "zwischenzug", "trapped_piece", "mating_net", "pawn_breakthrough",
]

# Endgame families used for conversion analysis.
ENDGAME_TYPES = [
    "rook", "pawn", "queen", "minor_piece", "opposite_bishops",
    "rook_and_minor", "knight", "bishop",
]


@dataclass
class Game:
    """A single played game and the features extracted from it."""

    date: str                       # ISO date, "YYYY-MM-DD"
    color: str                      # "white" | "black"
    opponent_rating: int
    player_rating: int              # the player's rating at the time of the game
    result: float                   # 1.0 win, 0.5 draw, 0.0 loss
    opening: str                    # ECO-family name, e.g. "Sicilian Defense"
    opening_book_moves: int         # how deep the player stayed "in book"
    acc_opening: float              # 0-100 engine-style accuracy in the opening
    acc_middlegame: float           # 0-100
    acc_endgame: Optional[float]    # 0-100, None if no endgame reached
    reached_endgame: bool
    endgame_type: Optional[str]     # one of ENDGAME_TYPES, or None
    entered_endgame_winning: bool   # had a winning/clearly-better endgame
    converted: Optional[bool]       # converted that advantage? None if N/A
    motifs_present: list[str] = field(default_factory=list)  # tactical chances that arose
    motifs_missed: list[str] = field(default_factory=list)   # subset of present that were missed
    time_trouble: bool = False      # entered serious time trouble
    blunders: int = 0               # count of >= 200cp errors
    moves: int = 0
    duration_min: float = 0.0       # wall-clock length of the game

    @property
    def d(self) -> date:
        return date.fromisoformat(self.date)


@dataclass
class PlayerProfile:
    """A player: identity metadata plus the full list of games."""

    name: str
    games: list[Game]
    target_ratings: list[int] = field(default_factory=lambda: [1600, 1800, 2000, 2200, 2400])
    horizon_months: int = 48        # how far forward to project / simulate
    source_meta: Optional[dict] = None  # data-source / coverage info (live imports)

    # ---- (de)serialization -------------------------------------------------
    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "target_ratings": self.target_ratings,
            "horizon_months": self.horizon_months,
            "source_meta": self.source_meta,
            "games": [asdict(g) for g in self.games],
        }

    @classmethod
    def from_dict(cls, d: dict) -> "PlayerProfile":
        games = [Game(**g) for g in d["games"]]
        return cls(
            name=d["name"],
            games=games,
            target_ratings=d.get("target_ratings", [1600, 1800, 2000, 2200, 2400]),
            horizon_months=d.get("horizon_months", 48),
            source_meta=d.get("source_meta"),
        )

    def save(self, path: str) -> None:
        with open(path, "w") as f:
            json.dump(self.to_dict(), f, indent=2)

    @classmethod
    def load(cls, path: str) -> "PlayerProfile":
        with open(path) as f:
            return cls.from_dict(json.load(f))

    @property
    def sorted_games(self) -> list[Game]:
        return sorted(self.games, key=lambda g: g.date)

    @property
    def current_rating(self) -> int:
        return self.sorted_games[-1].player_rating
