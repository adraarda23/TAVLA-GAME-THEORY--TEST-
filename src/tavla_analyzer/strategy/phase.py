"""Oyun fazı tespiti — race, holding, prime, blitz, backgame, bearoff, opening."""

from __future__ import annotations

from enum import Enum

from tavla_analyzer.core.state import (
    NUM_POINTS,
    PLAYER1,
    PLAYER2,
    BackgammonState,
)
from tavla_analyzer.strategy.heuristics import (
    anchor_strength,
    prime_length,
)


class GamePhase(str, Enum):
    OPENING = "opening"
    EARLY_MIDGAME = "early_midgame"
    MIDGAME = "midgame"
    TRANSITION = "transition"
    RACE = "race"
    HOLDING = "holding"
    PRIME = "prime"
    BLITZ = "blitz"
    BACKGAME = "backgame"
    BEAROFF = "bearoff"


def _sign(player: int) -> int:
    return 1 if player == PLAYER1 else -1


def _has_contact(state: BackgammonState) -> bool:
    """İki oyuncunun pulları arasında hâlâ kontak var mı?

    Kontak yok (pure race): O1'in en düşük idxi, O2'nin en yüksek idxinden büyük.
    O1 (low→high): tüm pulları O2'nin üzerinde geçmiş → no contact.
    """
    o1_min = NUM_POINTS
    o2_max = -1
    for idx, v in enumerate(state.board):
        if v > 0:
            o1_min = min(o1_min, idx)
        elif v < 0:
            o2_max = max(o2_max, idx)
    if o1_min == NUM_POINTS or o2_max == -1:
        return False  # Sadece bir oyuncunun pulu var (ya bar'da ya toplandı)
    return o1_min <= o2_max  # O1 hâlâ O2'yi aşmamış → kontak var


def _move_count(state: BackgammonState) -> int:
    return state.move_number


def detect_phase(state: BackgammonState) -> GamePhase:
    """Pozisyonun oyun fazını tespit et."""
    # Bearoff: herhangi bir oyuncu topluyor mu
    if state.borne_off[PLAYER1] > 0 or state.borne_off[PLAYER2] > 0:
        return GamePhase.BEAROFF
    if state.all_checkers_home(PLAYER1) or state.all_checkers_home(PLAYER2):
        return GamePhase.BEAROFF

    # Kontak durumu
    has_contact = _has_contact(state)

    if not has_contact:
        return GamePhase.RACE

    move_num = _move_count(state)
    if move_num < 10:
        return GamePhase.OPENING

    # Backgame: birden fazla anchor rakip homeboard'da
    if anchor_strength(state, PLAYER1) >= 2 and move_num >= 15:
        return GamePhase.BACKGAME
    if anchor_strength(state, PLAYER2) >= 2 and move_num >= 15:
        return GamePhase.BACKGAME

    # Blitz: erken saldırı; rakip bar'da pul var
    if state.bar[PLAYER1] >= 2 or state.bar[PLAYER2] >= 2:
        return GamePhase.BLITZ

    # Prime: uzun ardışık nokta dizisi var
    if prime_length(state, PLAYER1) >= 4 or prime_length(state, PLAYER2) >= 4:
        return GamePhase.PRIME

    # Holding: bir oyuncu rakip homeboard'da anchor ile tutuyor
    if anchor_strength(state, PLAYER1) >= 1 or anchor_strength(state, PLAYER2) >= 1:
        return GamePhase.HOLDING

    # Pip count'a göre erken/orta/geç orta oyun
    avg_pip = (state.pip_count(PLAYER1) + state.pip_count(PLAYER2)) / 2
    if avg_pip > 120:
        return GamePhase.EARLY_MIDGAME
    elif avg_pip > 80:
        return GamePhase.MIDGAME
    else:
        return GamePhase.TRANSITION
