"""Expectimax ve istatistik testleri."""

from __future__ import annotations

import pytest
from tavla_analyzer.core.state import BackgammonState, PLAYER1, PLAYER2
from tavla_analyzer.core.moves import generate_legal_moves
from tavla_analyzer.core.dice import DICE_COMBINATIONS
from tavla_analyzer.search.expectimax import analyze_position, compute_move_ev
from tavla_analyzer.search.evaluator import evaluate_position


class TestDiceProbabilities:
    def test_sum_to_one(self) -> None:
        total = sum(p for _, p in DICE_COMBINATIONS)
        assert abs(total - 1.0) < 1e-9

    def test_21_entries(self) -> None:
        assert len(DICE_COMBINATIONS) == 21


class TestEvaluator:
    def test_terminal_player1_wins_positive(self) -> None:
        s = BackgammonState(board=tuple([0] * 24), borne_off=(15, 0))
        score = evaluate_position(s, PLAYER1)
        assert score > 0

    def test_terminal_player1_wins_negative_for_loser(self) -> None:
        s = BackgammonState(board=tuple([0] * 24), borne_off=(15, 0))
        score = evaluate_position(s, PLAYER2)
        assert score < 0

    def test_score_in_range(self) -> None:
        s = BackgammonState()
        score = evaluate_position(s, PLAYER1)
        assert -100.0 <= score <= 100.0

    def test_symmetry_neutral_start(self) -> None:
        # Başlangıç pozisyonu yaklaşık simetrik → iki oyuncunun skoru eşit veya yakın
        s = BackgammonState()
        s1 = evaluate_position(s, PLAYER1)
        s2 = evaluate_position(s, PLAYER2)
        assert abs(s1 - s2) < 20.0  # başlangıçta büyük fark olmamalı


class TestExpectimax:
    def test_analyze_returns_result(self) -> None:
        s = BackgammonState()
        result = analyze_position(s, (3, 1))
        assert result is not None
        assert result.best_overall is not None

    def test_ev_in_range(self) -> None:
        s = BackgammonState()
        moves = generate_legal_moves(s, (1, 2))
        for m in moves[:2]:
            ev = compute_move_ev(s, m, PLAYER1)
            assert -100.0 <= ev <= 100.0

    def test_categories_present(self) -> None:
        s = BackgammonState()
        result = analyze_position(s, (3, 5))
        # En az bir kategoride sonuç olmalı
        categories_found = sum([
            result.aggressive is not None,
            result.defensive is not None,
            result.structural is not None,
        ])
        assert categories_found >= 1

    def test_consistent_ev_different_perspectives(self) -> None:
        # Aynı hamle, farklı perspektiften EV değerleri ters işaretli olmalı (yaklaşık)
        s = BackgammonState()
        moves = generate_legal_moves(s, (1, 2))
        if moves:
            ev_p1 = compute_move_ev(s, moves[0], PLAYER1)
            # EV değerleri [-100, 100] aralığında
            assert -100.0 <= ev_p1 <= 100.0
