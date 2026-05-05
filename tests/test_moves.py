"""Yasal hamle üretimi testleri."""

from __future__ import annotations

import pytest
from tavla_analyzer.core.state import BackgammonState, PLAYER1, PLAYER2, INITIAL_BOARD
from tavla_analyzer.core.moves import (
    BAR_IDX,
    BEAROFF_IDX,
    SingleMove,
    generate_legal_moves,
    apply_move,
)
from tavla_analyzer.core.rules import validate_checker_count


# Geçerli O2 dolgu: 15 pul, home board'da (idx 0-5)
def _make_o2_filler() -> list[int]:
    board = [0] * 24
    board[0] = -3
    board[1] = -3
    board[2] = -3
    board[3] = -3
    board[4] = -3
    return board


class TestBasicMoves:
    def test_initial_position_has_moves(self) -> None:
        s = BackgammonState()
        moves = generate_legal_moves(s, (1, 2))
        assert len(moves) > 0

    def test_doublet_moves(self) -> None:
        s = BackgammonState()
        moves = generate_legal_moves(s, (3, 3))
        assert len(moves) > 0
        for m in moves:
            assert len(m) <= 4

    def test_terminal_state_returns_empty_move(self) -> None:
        s = BackgammonState(board=tuple([0] * 24), borne_off=(15, 0))
        moves = generate_legal_moves(s, (1, 2))
        assert moves == [()]

    def test_apply_move_changes_turn(self) -> None:
        s = BackgammonState()
        moves = generate_legal_moves(s, (1, 2))
        assert len(moves) > 0
        new_state = apply_move(s, moves[0])
        assert new_state.turn == PLAYER2
        assert new_state.move_number == 1

    def test_checker_count_preserved_after_move(self) -> None:
        s = BackgammonState()
        for dice in [(1, 2), (3, 4), (6, 5), (2, 2)]:
            moves = generate_legal_moves(s, dice)
            for m in moves[:3]:
                ns = apply_move(s, m)
                validate_checker_count(ns)

    def test_o1_moves_forward(self) -> None:
        # O1'in tek bir pulu idx=5'te; (3,4) ile idx=8 veya idx=9'a gitmeli
        board = [0] * 24
        board[5] = 1   # O1
        board[0] = -15  # O2 (geçerli checker count için)
        s = BackgammonState(board=tuple(board), turn=PLAYER1)
        moves = generate_legal_moves(s, (3, 4))
        dests = {sm.to_idx for m in moves for sm in m}
        # idx=5+3=8 veya idx=5+4=9, birleşik idx=5+7=12
        assert 8 in dests or 9 in dests or 12 in dests


class TestBarEntry:
    def test_bar_must_enter_first(self) -> None:
        board = list(INITIAL_BOARD)
        s = BackgammonState(board=tuple(board), bar=(1, 0), turn=PLAYER1)
        # Bar'da O1 pul var; tüm hamleler bar'dan başlamalı
        moves = generate_legal_moves(s, (1, 2))
        for m in moves:
            if m:
                assert m[0].from_idx == BAR_IDX

    def test_bar_entry_blocked(self) -> None:
        # O1'in bar giriş noktaları = O2's home = idx 0-5; hepsi O2 ile kapalı
        board = [0] * 24
        for i in range(0, 6):
            board[i] = -2  # O2 kapalı noktalar
        board[23] = -2     # O2'nin kalan 2 pulu
        board[22] = -1     # O2 blot (sadece checker count için)
        s = BackgammonState(board=tuple(board), bar=(1, 0), turn=PLAYER1)
        moves = generate_legal_moves(s, (1, 2))
        # Giremez → pass (boş hamle)
        assert any(len(m) == 0 for m in moves)

    def test_bar_entry_hits_blot(self) -> None:
        # O2 blot at idx=0 (point 1); O1 bar'dan die=1 ile girip vurabilmeli
        board = [0] * 24
        board[0] = -1   # O2 blot
        board[5] = -14  # O2 kalan (checker count)
        s = BackgammonState(board=tuple(board), bar=(1, 0), turn=PLAYER1)
        moves = generate_legal_moves(s, (1, 2))
        has_hit = any(
            any(sm.from_idx == BAR_IDX and sm.to_idx == 0 for sm in m)
            for m in moves
        )
        assert has_hit

    def test_hit_sends_to_bar(self) -> None:
        board = [0] * 24
        board[0] = -1
        board[5] = -14
        s = BackgammonState(board=tuple(board), bar=(1, 0), turn=PLAYER1)
        moves = generate_legal_moves(s, (1, 2))
        hit_move = next(
            m for m in moves
            if any(sm.from_idx == BAR_IDX and sm.to_idx == 0 for sm in m)
        )
        ns = apply_move(s, hit_move)
        assert ns.bar[PLAYER2] == 1  # rakip bara gitti


class TestBearoff:
    def test_bearoff_exact_o1(self) -> None:
        # O1: idx=23 (point 24) → die=1 ile tam bearoff
        board = [0] * 24
        board[23] = 5
        board[22] = 5
        board[21] = 5
        board[0] = -15
        s = BackgammonState(board=tuple(board), turn=PLAYER1)
        moves = generate_legal_moves(s, (1, 2))
        has_bearoff = any(
            any(sm.to_idx == BEAROFF_IDX for sm in m) for m in moves
        )
        assert has_bearoff

    def test_bearoff_overflow_o1(self) -> None:
        # O1 checkers at idx=19,20,21,22 (idx=23 empty)
        # die=1 → exact=idx23 empty → overflow from highest occupied (idx=22)
        board = [0] * 24
        board[19] = 4
        board[20] = 4
        board[21] = 4
        board[22] = 3
        board[0] = -15
        s = BackgammonState(board=tuple(board), turn=PLAYER1)
        moves = generate_legal_moves(s, (1, 2))
        has_overflow = any(
            any(sm.from_idx == 22 and sm.to_idx == BEAROFF_IDX for sm in m)
            for m in moves
        )
        assert has_overflow

    def test_checker_count_after_bearoff(self) -> None:
        board = [0] * 24
        board[23] = 5
        board[22] = 5
        board[21] = 5
        board[0] = -15  # O2 pul sayısı geçerli
        s = BackgammonState(board=tuple(board), turn=PLAYER1)
        moves = generate_legal_moves(s, (1, 2))
        for m in moves:
            ns = apply_move(s, m)
            validate_checker_count(ns)

    def test_bearoff_o2(self) -> None:
        # O2: idx=0 (point 1) → die=1 ile tam bearoff
        board = [0] * 24
        board[0] = -5
        board[1] = -5
        board[2] = -5
        board[23] = 15  # O1
        s = BackgammonState(board=tuple(board), turn=PLAYER2)
        moves = generate_legal_moves(s, (1, 2))
        has_bearoff = any(
            any(sm.to_idx == BEAROFF_IDX for sm in m) for m in moves
        )
        assert has_bearoff


class TestMaxDiceUsage:
    def test_must_use_max_dice(self) -> None:
        s = BackgammonState()
        moves = generate_legal_moves(s, (3, 5))
        max_len = max(len(m) for m in moves)
        for m in moves:
            assert len(m) == max_len

    def test_pass_when_no_moves_possible(self) -> None:
        # O1'in tek pulu idx=0; die=1 → idx=1, die=2 → idx=2; bunlar O2 ile kapalı
        board = [0] * 24
        board[0] = 1   # O1
        board[1] = -2  # O2 kapalı
        board[2] = -2  # O2 kapalı
        board[5] = -13  # O2 kalan
        s = BackgammonState(board=tuple(board), turn=PLAYER1)
        moves = generate_legal_moves(s, (1, 2))
        assert any(len(m) == 0 for m in moves)
