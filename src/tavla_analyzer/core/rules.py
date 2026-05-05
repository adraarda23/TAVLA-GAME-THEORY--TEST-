"""Türk Tavlası kuralları — terminal, sıra ve pul sayım yardımcıları."""

from __future__ import annotations

from tavla_analyzer.core.state import (
    BAR_ENTRY_RANGE,
    HOME_BOARD,
    NUM_CHECKERS_PER_PLAYER,
    NUM_POINTS,
    PLAYER1,
    PLAYER2,
    BackgammonState,
    InvalidStateError,
)


class RulesError(Exception):
    """Kural ihlali."""


def opponent(player: int) -> int:
    """Rakip oyuncu."""
    return 1 - player


def is_point_open(board: tuple[int, ...], idx: int, player: int) -> bool:
    """idx noktası player için açık mı?"""
    v = board[idx]
    if player == PLAYER1:
        return v >= -1
    return v <= 1


def is_blot(board: tuple[int, ...], idx: int, attacking_player: int) -> bool:
    """idx'te rakibin blot'u var mı?"""
    v = board[idx]
    if attacking_player == PLAYER1:
        return v == -1
    return v == 1


def validate_checker_count(state: BackgammonState) -> None:
    """Toplam pul sayısı tutarlı mı kontrol et."""
    for player in (PLAYER1, PLAYER2):
        sign = 1 if player == PLAYER1 else -1
        on_board = sum(v * sign for v in state.board if v * sign > 0)
        on_bar = state.bar[player]
        borne = state.borne_off[player]
        total = on_board + on_bar + borne
        if total != NUM_CHECKERS_PER_PLAYER:
            raise InvalidStateError(
                f"Oyuncu {player}: {total} pul var, {NUM_CHECKERS_PER_PLAYER} olmalı "
                f"(board={on_board}, bar={on_bar}, borne={borne})"
            )


def get_bar_entry_points(player: int) -> list[int]:
    """player'ın bardan giriş yapabileceği nokta indeksleri."""
    start, end = BAR_ENTRY_RANGE[player]
    return list(range(start, end + 1))


def get_home_points(player: int) -> list[int]:
    """player'ın home board nokta indeksleri."""
    start, end = HOME_BOARD[player]
    return list(range(start, end + 1))


def bearing_off_allowed(state: BackgammonState, player: int) -> bool:
    """player bearoff yapabilir mi?"""
    return state.all_checkers_home(player)


def bearoff_target_index(player: int, die: int) -> int:
    """Bearoff için tam çıkarma kaynağı.

    O1 (bearoff→24): die=1→idx=23, die=6→idx=18  →  24-die
    O2 (bearoff→-1): die=1→idx=0,  die=6→idx=5   →  die-1
    """
    if player == PLAYER1:
        return NUM_POINTS - die
    return die - 1


def highest_occupied_home(state: BackgammonState, player: int) -> int:
    """Home board'daki en bearoff-yakın dolu nokta indeksi.

    O1: en yüksek idx (bearoff yönü = artan idx)
    O2: en düşük idx (bearoff yönü = azalan idx)
    """
    sign = 1 if player == PLAYER1 else -1
    home_pts = get_home_points(player)
    ordered = sorted(home_pts, reverse=(player == PLAYER1))
    for idx in ordered:
        if state.board[idx] * sign > 0:
            return idx
    raise RulesError("Home board tamamen boş; bearoff için dolu nokta bulunamadı")
