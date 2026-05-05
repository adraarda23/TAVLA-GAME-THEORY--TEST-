"""Pozisyon değerlendirme heuristic fonksiyonları."""

from __future__ import annotations

from tavla_analyzer.core.rules import opponent
from tavla_analyzer.core.state import (
    HOME_BOARD,
    NUM_POINTS,
    PLAYER1,
    PLAYER2,
    BackgammonState,
)

# Kritik stratejik noktalar (0-indexed)
# O1 açısından: bar-point = idx=18 (nokta 19), 5-point = idx=22 (nokta 23)
# O2 açısından: bar-point = idx=5  (nokta 6),  5-point = idx=1  (nokta 2)
KEY_POINTS_O1: frozenset[int] = frozenset([18, 19, 21, 22, 23])
KEY_POINTS_O2: frozenset[int] = frozenset([0, 1, 2, 4, 5])


def _sign(player: int) -> int:
    return 1 if player == PLAYER1 else -1


def pip_count_advantage(state: BackgammonState, perspective: int) -> float:
    """Pip count farkı: pozitif = perspective önde."""
    opp = opponent(perspective)
    return float(state.pip_count(opp) - state.pip_count(perspective))


def blot_penalty(state: BackgammonState, perspective: int) -> float:
    """perspective oyuncusunun tahta üzerindeki blot sayısı."""
    sign = _sign(perspective)
    count = 0
    for v in state.board:
        if v * sign == 1:
            count += 1
    return float(count)


def opponent_blots(state: BackgammonState, perspective: int) -> float:
    """Rakibin blot sayısı."""
    return blot_penalty(state, opponent(perspective))


def anchor_strength(state: BackgammonState, perspective: int) -> float:
    """perspective'in rakip home board'undaki anchor (≥2 pul) sayısı ve kalitesi."""
    sign = _sign(perspective)
    opp = opponent(perspective)
    opp_home_start, opp_home_end = HOME_BOARD[opp]
    total = 0.0
    for idx in range(opp_home_start, opp_home_end + 1):
        count = state.board[idx] * sign
        if count >= 2:
            # Daha iyi nokta = daha yüksek değer; güvenli anchor = yüksek katsayı
            quality = 1.0 + 0.2 * (count - 2)
            total += quality
    return total


def home_board_strength(state: BackgammonState, perspective: int) -> float:
    """perspective'in home board'unda kapalı nokta sayısı."""
    sign = _sign(perspective)
    home_start, home_end = HOME_BOARD[perspective]
    closed = 0
    for idx in range(home_start, home_end + 1):
        if state.board[idx] * sign >= 2:
            closed += 1
    return float(closed)


def prime_length(state: BackgammonState, perspective: int) -> float:
    """perspective'in en uzun ardışık nokta dizisi (prime)."""
    sign = _sign(perspective)
    max_prime = 0
    current = 0
    for v in state.board:
        if v * sign >= 2:
            current += 1
            max_prime = max(max_prime, current)
        else:
            current = 0
    return float(max_prime)


def checkers_on_bar(state: BackgammonState, perspective: int) -> float:
    """perspective'in bar'daki pul sayısı."""
    return float(state.bar[perspective])


def race_advantage(state: BackgammonState, perspective: int) -> float:
    """Basit pip farkı normalleştirilmiş."""
    opp = opponent(perspective)
    diff = state.pip_count(opp) - state.pip_count(perspective)
    return float(diff) / 167.0  # max pip ~167 normalleştirmesi


def contact_count(state: BackgammonState, perspective: int) -> float:
    """Kontak sayısı: rakip pulların perspective'in gerisinde kalma derecesi."""
    sign = _sign(perspective)
    opp_sign = _sign(opponent(perspective))
    total = 0.0
    for idx_self in range(NUM_POINTS):
        if state.board[idx_self] * sign <= 0:
            continue
        for idx_opp in range(NUM_POINTS):
            if state.board[idx_opp] * opp_sign <= 0:
                continue
            # O1'in önündeyse (idx_opp > idx_self) kontak yok
            if perspective == PLAYER1 and idx_opp > idx_self:
                total += 1
            elif perspective == PLAYER2 and idx_opp < idx_self:
                total += 1
    return total


def direct_shot_count(state: BackgammonState, perspective: int) -> float:
    """perspective'in blot'larına rakipten doğrudan vurulabilecek konumlar."""
    sign = _sign(perspective)
    opp_sign = _sign(opponent(perspective))
    shots = 0
    for idx in range(NUM_POINTS):
        if state.board[idx] * sign != 1:  # sadece blot'lar
            continue
        # Rakip 1-6 uzakta mı?
        for die in range(1, 7):
            if perspective == PLAYER1:
                attacker_idx = idx + die   # O2 (high→low): from idx+die hits idx
            else:
                attacker_idx = idx - die   # O1 (low→high): from idx-die hits idx
            if 0 <= attacker_idx < NUM_POINTS:
                if state.board[attacker_idx] * opp_sign >= 1:
                    shots += 1
                    break  # aynı blot için birden fazla sayma
    return float(shots)
