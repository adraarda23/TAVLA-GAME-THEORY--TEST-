"""Pozisyon skorlama — -100 ile +100 arası."""

from __future__ import annotations

from tavla_analyzer.core.state import BackgammonState
from tavla_analyzer.strategy.heuristics import (
    anchor_strength,
    blot_penalty,
    checkers_on_bar,
    home_board_strength,
    pip_count_advantage,
    prime_length,
    race_advantage,
)

# Heuristic ağırlıkları — tavla literatüründen ilham alınmış değerler
W_PIP: float = 0.15
W_BLOT: float = -3.0
W_ANCHOR: float = 4.0
W_HOME: float = 3.0
W_PRIME: float = 5.0
W_BAR: float = -10.0
W_RACE: float = 8.0


def evaluate_position(state: BackgammonState, perspective: int) -> float:
    """Pozisyonu -100..+100 arası skora dönüştür.

    +100 = kesin zafer, -100 = kesin yenilgi.
    Terminal pozisyonda game_score × 100 döner.
    """
    if state.is_terminal():
        return state.game_score(perspective) * 100.0

    score = 0.0
    score += W_PIP * pip_count_advantage(state, perspective)
    score += W_BLOT * blot_penalty(state, perspective)
    score += W_ANCHOR * anchor_strength(state, perspective)
    score += W_HOME * home_board_strength(state, perspective)
    score += W_PRIME * prime_length(state, perspective)
    score += W_BAR * checkers_on_bar(state, perspective)
    score += W_RACE * race_advantage(state, perspective)

    # Sınırla
    return max(-100.0, min(100.0, score))
