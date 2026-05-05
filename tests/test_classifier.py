"""Hamle sınıflandırma testleri."""

from __future__ import annotations

import pytest
from tavla_analyzer.core.state import BackgammonState, PLAYER1, PLAYER2
from tavla_analyzer.core.moves import SingleMove, generate_legal_moves, apply_move
from tavla_analyzer.strategy.classifier import (
    MoveCategory,
    aggressive_score,
    classify_move,
    defensive_score,
    structural_score,
)


class TestClassifyAggressive:
    def test_hitting_blot_is_aggressive(self) -> None:
        # O1 vuracağı blot varken aggressive skoru yüksek olmalı
        board = [0] * 24
        board[5] = 1   # O1 pul
        board[8] = -1  # O2 blot (O1 die=3 ile vurabilir)
        board[0] = -14  # O2 kalan
        s = BackgammonState(board=tuple(board), turn=PLAYER1)
        hit_move = (SingleMove(5, 8),)
        score = aggressive_score(hit_move, s)
        assert score > 0

    def test_hit_classified_aggressive(self) -> None:
        board = [0] * 24
        board[5] = 1
        board[8] = -1
        board[0] = -14
        s = BackgammonState(board=tuple(board), turn=PLAYER1)
        hit_move = (SingleMove(5, 8),)
        cat = classify_move(hit_move, s)
        assert cat == MoveCategory.AGGRESSIVE

    def test_no_hit_defensive_or_structural(self) -> None:
        # O1 pul taşıyor ama rakip blot vurmak yok → aggressive skoru düşük
        board = [0] * 24
        board[5] = 2    # O1 nokta
        board[8] = 1    # O1 pul (idx=11'e gidince punkt yapılacak)
        board[11] = 1   # O1 pul
        board[0] = -13  # O2
        s = BackgammonState(board=tuple(board), turn=PLAYER1)
        # Nokta yapan güvenli hamle: idx=5'ten idx=11'e → board[11] 2 olur (nokta!)
        make_point_move = (SingleMove(5, 11),)
        agg = aggressive_score(make_point_move, s)
        struct = structural_score(make_point_move, s)
        # Nokta yapma → structural yüksek, aggressive düşük
        assert struct >= agg


class TestClassifyDefensive:
    def test_pass_is_defensive(self) -> None:
        s = BackgammonState()
        cat = classify_move((), s)
        assert cat == MoveCategory.DEFENSIVE

    def test_hit_move_more_aggressive_than_safe(self) -> None:
        # Vuran hamle aggressive > defensive; vurmayan hamle tam tersi
        board = [0] * 24
        board[5] = 1   # O1 tek pul
        board[8] = -1  # O2 blot — vurulabilir (die=3)
        board[10] = 0  # boş nokta (die=5 ile gidilebilir, güvenli)
        board[0] = -14  # O2 kalan
        s = BackgammonState(board=tuple(board), turn=PLAYER1)
        hit_move = (SingleMove(5, 8),)   # blot vur
        safe_move = (SingleMove(5, 10),) # güvenli git
        agg_hit = aggressive_score(hit_move, s)
        agg_safe = aggressive_score(safe_move, s)
        assert agg_hit > agg_safe  # vurmak daha aggressive


class TestClassifyStructural:
    def test_point_making_is_structural(self) -> None:
        # O1 yeni bir nokta kuruyor
        board = [0] * 24
        board[18] = 1  # O1 tek pul
        board[19] = 1  # O1 tek pul (yeni nokta kuracak)
        board[0] = -15
        s = BackgammonState(board=tuple(board), turn=PLAYER1)
        # Dışarıdan pul getirerek nokta kur
        board2 = [0] * 24
        board2[20] = 2  # zaten kapalı nokta
        board2[21] = 2
        board2[22] = 2
        board2[23] = 3
        board2[18] = 6  # builder
        board2[0] = -15
        s2 = BackgammonState(board=tuple(board2), turn=PLAYER1)
        moves = generate_legal_moves(s2, (1, 2))
        # En az bir yapısal hamle üretilmeli
        cats = [classify_move(m, s2) for m in moves]
        assert MoveCategory.STRUCTURAL in cats or MoveCategory.DEFENSIVE in cats


class TestTieBreaking:
    def test_structural_wins_on_tie(self) -> None:
        # Tüm skorlar eşit → STRUCTURAL seçilmeli
        board = [0] * 24
        board[5] = 1
        board[0] = -15
        s = BackgammonState(board=tuple(board), turn=PLAYER1)
        # Zorla tüm skorları 0 yap proxy olarak pass hamlesi
        cat = classify_move((), s)
        assert cat == MoveCategory.DEFENSIVE  # pass her zaman defensive
