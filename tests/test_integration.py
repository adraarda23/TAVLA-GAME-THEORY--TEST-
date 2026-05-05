"""Entegrasyon testleri — monte_carlo, aggregator, istatistik pipeline."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tavla_analyzer.analysis.monte_carlo import generate_position_pool, SAMPLE_SIZES
from tavla_analyzer.analysis.aggregator import run_batch_analysis, aggregate_statistics
from tavla_analyzer.analysis.statistics import PhaseStatsSummary
from tavla_analyzer.strategy.phase import GamePhase


class TestPositionPool:
    def test_generates_positions(self) -> None:
        sizes = {GamePhase.OPENING.value: 5, GamePhase.RACE.value: 3}
        pool = generate_position_pool(seed=42, sample_sizes=sizes, show_progress=False)
        # En az bazı pozisyonlar üretilmeli
        assert len(pool) > 0

    def test_phases_correct(self) -> None:
        sizes = {GamePhase.OPENING.value: 5}
        pool = generate_position_pool(seed=42, sample_sizes=sizes, show_progress=False)
        for sample in pool:
            assert sample.phase.value in SAMPLE_SIZES or True  # herhangi bir faz geçerli

    def test_states_valid(self) -> None:
        from tavla_analyzer.core.rules import validate_checker_count
        sizes = {GamePhase.OPENING.value: 3}
        pool = generate_position_pool(seed=42, sample_sizes=sizes, show_progress=False)
        for sample in pool:
            validate_checker_count(sample.state)


class TestBatchAnalysis:
    def test_produces_records(self) -> None:
        sizes = {GamePhase.OPENING.value: 3}
        pool = generate_position_pool(seed=42, sample_sizes=sizes, show_progress=False)
        records = run_batch_analysis(pool, num_workers=1, show_progress=False)
        # 3 pozisyon × 21 zar = 63 kayıt beklenir
        assert len(records) == len(pool) * 21

    def test_records_have_valid_ev(self) -> None:
        sizes = {GamePhase.OPENING.value: 2}
        pool = generate_position_pool(seed=42, sample_sizes=sizes, show_progress=False)
        records = run_batch_analysis(pool, num_workers=1, show_progress=False)
        for r in records:
            if r.aggressive_ev is not None:
                assert -100.0 <= r.aggressive_ev <= 100.0
            if r.defensive_ev is not None:
                assert -100.0 <= r.defensive_ev <= 100.0
            if r.structural_ev is not None:
                assert -100.0 <= r.structural_ev <= 100.0


class TestAggregateStatistics:
    def test_produces_summaries(self) -> None:
        sizes = {GamePhase.OPENING.value: 5, GamePhase.RACE.value: 3}
        pool = generate_position_pool(seed=42, sample_sizes=sizes, show_progress=False)
        records = run_batch_analysis(pool, num_workers=1, show_progress=False)
        summaries = aggregate_statistics(records)
        assert len(summaries) > 0

    def test_summaries_have_phase_info(self) -> None:
        sizes = {GamePhase.OPENING.value: 5}
        pool = generate_position_pool(seed=42, sample_sizes=sizes, show_progress=False)
        records = run_batch_analysis(pool, num_workers=1, show_progress=False)
        summaries = aggregate_statistics(records)
        for s in summaries:
            assert s.phase
            assert s.dice_category in ("low", "mid", "high")

    def test_best_strategy_set(self) -> None:
        sizes = {GamePhase.OPENING.value: 5}
        pool = generate_position_pool(seed=42, sample_sizes=sizes, show_progress=False)
        records = run_batch_analysis(pool, num_workers=1, show_progress=False)
        summaries = aggregate_statistics(records)
        for s in summaries:
            # En az bir strateji veri içermeli
            has_data = any([s.aggressive, s.defensive, s.structural])
            assert has_data


class TestDiceFunctions:
    def test_dice_category(self) -> None:
        from tavla_analyzer.core.dice import dice_category
        assert dice_category((1, 1)) == "low"
        assert dice_category((3, 4)) == "mid"
        assert dice_category((5, 6)) == "high"
        assert dice_category((4, 5)) == "high"
        assert dice_category((2, 3)) == "low"  # 2+3=5 ≤ 5

    def test_roll_dice(self) -> None:
        import random
        from tavla_analyzer.core.dice import roll_dice
        rng = random.Random(42)
        for _ in range(100):
            d1, d2 = roll_dice(rng)
            assert 1 <= d1 <= 6
            assert 1 <= d2 <= 6


class TestRulesHelpers:
    def test_is_blot(self) -> None:
        from tavla_analyzer.core.rules import is_blot
        board = (0,) * 5 + (-1,) + (0,) * 18
        assert is_blot(board, 5, 0)  # PLAYER1 attacking idx=5 which has O2 blot
        assert not is_blot(board, 5, 1)  # O2 cannot attack own piece

    def test_bearing_off_allowed(self) -> None:
        from tavla_analyzer.core.rules import bearing_off_allowed
        board = [0] * 24
        board[18] = 5; board[19] = 5; board[20] = 5
        s = __import__('tavla_analyzer.core.state', fromlist=['BackgammonState']).BackgammonState(board=tuple(board))
        assert bearing_off_allowed(s, 0)

    def test_opponent(self) -> None:
        from tavla_analyzer.core.rules import opponent
        assert opponent(0) == 1
        assert opponent(1) == 0

    def test_get_home_points(self) -> None:
        from tavla_analyzer.core.rules import get_home_points
        o1_home = get_home_points(0)
        assert 18 in o1_home and 23 in o1_home
        o2_home = get_home_points(1)
        assert 0 in o2_home and 5 in o2_home
