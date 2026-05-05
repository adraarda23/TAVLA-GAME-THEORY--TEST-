"""Türk Tavlası kural testleri."""

from __future__ import annotations

import pytest
from tavla_analyzer.core.state import (
    INITIAL_BOARD,
    NUM_CHECKERS_PER_PLAYER,
    PLAYER1,
    PLAYER2,
    BackgammonState,
)
from tavla_analyzer.core.rules import validate_checker_count, bearing_off_allowed
from tavla_analyzer.core.dice import DICE_COMBINATIONS, dice_values, is_doublet


class TestInitialBoard:
    def test_initial_board_length(self) -> None:
        assert len(INITIAL_BOARD) == 24

    def test_initial_board_player1_checkers(self) -> None:
        s = BackgammonState()
        assert s.checkers_on_board(PLAYER1) == NUM_CHECKERS_PER_PLAYER

    def test_initial_board_player2_checkers(self) -> None:
        s = BackgammonState()
        assert s.checkers_on_board(PLAYER2) == NUM_CHECKERS_PER_PLAYER

    def test_initial_board_specific_positions(self) -> None:
        # O1: nokta1=2, nokta12=5, nokta17=3, nokta19=5
        assert INITIAL_BOARD[0] == 2
        assert INITIAL_BOARD[11] == 5
        assert INITIAL_BOARD[16] == 3
        assert INITIAL_BOARD[18] == 5
        # O2: nokta24=-2, nokta13=-5, nokta8=-3, nokta6=-5
        assert INITIAL_BOARD[23] == -2
        assert INITIAL_BOARD[12] == -5
        assert INITIAL_BOARD[7] == -3
        assert INITIAL_BOARD[5] == -5

    def test_validate_checker_count(self) -> None:
        s = BackgammonState()
        validate_checker_count(s)  # exception fırlatmamalı

    def test_bar_starts_empty(self) -> None:
        s = BackgammonState()
        assert s.bar == (0, 0)

    def test_borne_off_starts_zero(self) -> None:
        s = BackgammonState()
        assert s.borne_off == (0, 0)


class TestDice:
    def test_21_combinations(self) -> None:
        assert len(DICE_COMBINATIONS) == 21

    def test_probabilities_sum_to_one(self) -> None:
        total = sum(p for _, p in DICE_COMBINATIONS)
        assert abs(total - 1.0) < 1e-9

    def test_doublet_probability(self) -> None:
        for dice, prob in DICE_COMBINATIONS:
            if dice[0] == dice[1]:
                assert abs(prob - 1 / 36) < 1e-9

    def test_non_doublet_probability(self) -> None:
        for dice, prob in DICE_COMBINATIONS:
            if dice[0] != dice[1]:
                assert abs(prob - 2 / 36) < 1e-9

    def test_doublet_gives_four_moves(self) -> None:
        assert len(dice_values((3, 3))) == 4
        assert all(v == 3 for v in dice_values((3, 3)))

    def test_non_doublet_gives_two_moves(self) -> None:
        assert len(dice_values((3, 5))) == 2

    def test_is_doublet(self) -> None:
        assert is_doublet((4, 4))
        assert not is_doublet((3, 5))


class TestBearingOff:
    def test_all_home_no_bar(self) -> None:
        # O1 tüm pullar home board'da (idx 18-23)
        board = [0] * 24
        board[18] = 5
        board[19] = 5
        board[20] = 5
        s = BackgammonState(board=tuple(board), turn=PLAYER1)
        assert s.all_checkers_home(PLAYER1)

    def test_not_all_home_if_bar(self) -> None:
        board = [0] * 24
        board[18] = 14
        s = BackgammonState(board=tuple(board), bar=(1, 0), turn=PLAYER1)
        assert not s.all_checkers_home(PLAYER1)

    def test_not_all_home_if_outside(self) -> None:
        board = [0] * 24
        board[18] = 14
        board[5] = 1  # dışarıda
        s = BackgammonState(board=tuple(board), turn=PLAYER1)
        assert not s.all_checkers_home(PLAYER1)


class TestTerminal:
    def test_not_terminal_initial(self) -> None:
        s = BackgammonState()
        assert not s.is_terminal()

    def test_terminal_player1_wins(self) -> None:
        s = BackgammonState(
            board=tuple([0] * 24), borne_off=(15, 0), bar=(0, 0)
        )
        assert s.is_terminal()
        assert s.winner() == PLAYER1

    def test_game_score_normal_win(self) -> None:
        board = [0] * 24
        board[5] = -15  # O2 hepsi dışarıda ama toplanmış
        s = BackgammonState(
            board=tuple([0] * 24), borne_off=(15, 14), bar=(0, 0)
        )
        # O2 bir pul topladı → normal kazanç
        score = s.game_score(PLAYER1)
        assert score == 1.0
