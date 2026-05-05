"""Hamle stratejik kategorizasyonu — AGGRESSIVE, DEFENSIVE, STRUCTURAL."""

from __future__ import annotations

from enum import Enum

from tavla_analyzer.core.moves import BAR_IDX, BEAROFF_IDX, Move, apply_move
from tavla_analyzer.core.rules import opponent
from tavla_analyzer.core.state import (
    HOME_BOARD,
    NUM_POINTS,
    PLAYER1,
    BackgammonState,
)
from tavla_analyzer.strategy.heuristics import (
    anchor_strength,
    blot_penalty,
    home_board_strength,
    prime_length,
)


class MoveCategory(str, Enum):
    AGGRESSIVE = "AGGRESSIVE"
    DEFENSIVE = "DEFENSIVE"
    STRUCTURAL = "STRUCTURAL"


def _sign(player: int) -> int:
    return 1 if player == PLAYER1 else -1


def _count_hits(move: Move, before: BackgammonState) -> int:
    """Hamlede kaç blot vuruldu?"""
    opp = opponent(before.turn)
    opp_sign = _sign(opp)
    hits = 0
    board = list(before.board)
    bar = list(before.bar)
    borne_off = list(before.borne_off)
    player = before.turn
    sign = _sign(player)

    for sm in move:
        if sm.to_idx == BEAROFF_IDX or sm.to_idx == BAR_IDX:
            continue
        if 0 <= sm.to_idx < NUM_POINTS:
            if board[sm.to_idx] * opp_sign == 1:
                hits += 1
                board[sm.to_idx] = 0
                bar[opp] += 1
        if sm.from_idx == BAR_IDX:
            bar[player] -= 1
        elif sm.from_idx != BEAROFF_IDX:
            board[sm.from_idx] -= sign
        if 0 <= sm.to_idx < NUM_POINTS:
            board[sm.to_idx] += sign
    return hits


def _count_own_blots_left(move: Move, before: BackgammonState) -> int:
    """Hamle sonrası kalan kendi blot sayısı."""
    after = apply_move(before, move)
    return int(blot_penalty(after, before.turn))


def _checkers_in_opp_home(move: Move, before: BackgammonState) -> int:
    """Hamlede rakip home board'a gönderilen pul sayısı."""
    player = before.turn
    opp = opponent(player)
    opp_home_start, opp_home_end = HOME_BOARD[opp]
    count = 0
    for sm in move:
        if sm.to_idx != BEAROFF_IDX and 0 <= sm.to_idx < NUM_POINTS:
            if opp_home_start <= sm.to_idx <= opp_home_end:
                count += 1
    return count


def _new_points_made(move: Move, before: BackgammonState) -> int:
    """Hamlede kaç yeni nokta kapatıldı (≥2 pul)?"""
    sign = _sign(before.turn)
    after = apply_move(before, move)
    new_pts = 0
    for idx in range(NUM_POINTS):
        was_open = before.board[idx] * sign < 2
        now_closed = after.board[idx] * sign >= 2
        if was_open and now_closed:
            new_pts += 1
    return new_pts


def _prime_extension(move: Move, before: BackgammonState) -> float:
    """Prime uzunluğu artışı."""
    player = before.turn
    after = apply_move(before, move)
    return prime_length(after, player) - prime_length(before, player)


def _anchor_delta(move: Move, before: BackgammonState) -> float:
    """Anchor strength değişimi."""
    player = before.turn
    after = apply_move(before, move)
    return anchor_strength(after, player) - anchor_strength(before, player)


def _is_key_point(idx: int, player: int) -> bool:
    """Stratejik önem taşıyan nokta mı? (5-point, bar-point vb.)"""
    # O1 key points: idx 18,22 (nokta 19,23); O2 key points: idx 0,5
    key_o1 = {18, 19, 20, 21, 22, 23}
    key_o2 = {0, 1, 2, 3, 4, 5}
    return idx in (key_o1 if player == PLAYER1 else key_o2)


def aggressive_score(move: Move, state: BackgammonState) -> float:
    """AGGRESSIVE skoru hesapla."""
    hits = _count_hits(move, state)
    checkers_opp_home = _checkers_in_opp_home(move, state)
    own_blots = _count_own_blots_left(move, state)

    score = (
        10.0 * hits
        + 3.0 * hits           # bara gönderilen = hits ile örtüşür
        - 2.0 * own_blots
        + 2.0 * checkers_opp_home
    )
    return score


def defensive_score(move: Move, state: BackgammonState) -> float:
    """DEFENSIVE skoru hesapla."""
    own_blots = _count_own_blots_left(move, state)
    anchor_d = _anchor_delta(move, state)
    # Direct shots avoided = kendi blot azalması proxy
    blots_before = blot_penalty(state, state.turn)
    containment = home_board_strength(apply_move(state, move), state.turn)

    score = (
        -5.0 * own_blots
        + 4.0 * anchor_d
        + 3.0 * (blots_before - own_blots)  # shots avoided proxy
        + 2.0 * containment
    )
    return score


def structural_score(move: Move, state: BackgammonState) -> float:
    """STRUCTURAL skoru hesapla."""
    new_pts = _new_points_made(move, state)
    prime_ext = _prime_extension(move, state)

    # Key point kapatıldı mı?
    sign = _sign(state.turn)
    after = apply_move(state, move)
    key_made = sum(
        1 for sm in move
        if sm.to_idx not in (BAR_IDX, BEAROFF_IDX)
        and 0 <= sm.to_idx < NUM_POINTS
        and after.board[sm.to_idx] * sign >= 2
        and _is_key_point(sm.to_idx, state.turn)
    )

    score = (
        8.0 * new_pts
        + 5.0 * prime_ext
        + 6.0 * key_made
    )
    return score


def classify_move(move: Move, state: BackgammonState) -> MoveCategory:
    """Hamleyi AGGRESSIVE/DEFENSIVE/STRUCTURAL olarak sınıflandır.

    Tie-breaking: STRUCTURAL > DEFENSIVE > AGGRESSIVE.
    """
    if not move:
        return MoveCategory.DEFENSIVE  # pass = savunmacı

    agg = aggressive_score(move, state)
    dfn = defensive_score(move, state)
    struct = structural_score(move, state)

    # Tie-breaking ile en yüksek skoru seç: STRUCTURAL > DEFENSIVE > AGGRESSIVE
    if struct >= dfn and struct >= agg:
        return MoveCategory.STRUCTURAL
    if dfn >= agg:
        return MoveCategory.DEFENSIVE
    return MoveCategory.AGGRESSIVE


def classify_all_moves(
    moves: list[Move], state: BackgammonState
) -> dict[MoveCategory, list[tuple[Move, float]]]:
    """Tüm hamleleri kategorilere ayır ve her birinin en iyi EV adaylarını döndür."""
    result: dict[MoveCategory, list[tuple[Move, float]]] = {
        MoveCategory.AGGRESSIVE: [],
        MoveCategory.DEFENSIVE: [],
        MoveCategory.STRUCTURAL: [],
    }
    for m in moves:
        cat = classify_move(m, state)
        agg = aggressive_score(m, state)
        dfn = defensive_score(m, state)
        struct = structural_score(m, state)
        result[cat].append((m, max(agg, dfn, struct)))
    return result
