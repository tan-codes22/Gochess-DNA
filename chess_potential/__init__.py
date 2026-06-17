"""Chess Potential & Weakness Prediction Engine.

A dependency-light (numpy-only) engine that estimates a player's current FIDE
strength, projects a future rating trajectory with confidence intervals,
computes the training hours required to reach target ratings, estimates the
probability of crossing rating milestones, and predicts likely future
weaknesses with a personalized improvement plan.

Public entry point: `chess_potential.engine.analyze_player`.
"""

from .profile import PlayerProfile, Game
from .engine import analyze_player

__all__ = ["PlayerProfile", "Game", "analyze_player"]
__version__ = "1.0.0"
