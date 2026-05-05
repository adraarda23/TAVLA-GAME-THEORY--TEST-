"""İstatistiksel analiz testleri."""

from __future__ import annotations

import pytest
import numpy as np
from tavla_analyzer.analysis.statistics import (
    compare_strategies,
    compute_strategy_stats,
)


class TestStrategyStats:
    def test_empty_returns_zeros(self) -> None:
        s = compute_strategy_stats([])
        assert s.n == 0
        assert s.mean == 0.0

    def test_single_value(self) -> None:
        s = compute_strategy_stats([5.0])
        assert s.n == 1
        assert s.mean == 5.0

    def test_mean_correct(self) -> None:
        data = [1.0, 2.0, 3.0, 4.0, 5.0]
        s = compute_strategy_stats(data)
        assert abs(s.mean - 3.0) < 1e-9

    def test_ci_contains_mean(self) -> None:
        data = list(range(1, 101))  # 1..100
        s = compute_strategy_stats(data)
        assert s.ci_lower <= s.mean <= s.ci_upper

    def test_win_rate(self) -> None:
        data = [1.0, -1.0, 1.0, -1.0]
        s = compute_strategy_stats(data)
        assert abs(s.win_rate - 0.5) < 1e-9


class TestCompare:
    def test_clearly_different_distributions(self) -> None:
        rng = np.random.RandomState(0)
        a = list(rng.normal(10.0, 1.0, 50))   # mean=10, std=1
        b = list(rng.normal(-10.0, 1.0, 50))  # mean=-10, std=1
        result = compare_strategies("A", a, "B", b)
        assert result.significant
        assert result.p_value < 0.001
        assert result.cohens_d > 1.0  # büyük effect size

    def test_same_distribution_not_significant(self) -> None:
        rng = np.random.RandomState(42)
        a = list(rng.normal(0, 1, 100))
        b = list(rng.normal(0, 1, 100))
        result = compare_strategies("A", a, "B", b)
        # Aynı dağılım → çoğunlukla anlamlı değil
        # (p < 0.05 olabilir ama beklenmez, seed ile kontrol)
        assert result.p_value > 0.01 or not result.significant

    def test_insufficient_data(self) -> None:
        result = compare_strategies("A", [1.0], "B", [2.0])
        assert not result.significant
        assert result.p_value == 1.0

    def test_cohens_d_zero_for_equal_means(self) -> None:
        a = [0.0, 1.0, 2.0]
        b = [0.0, 1.0, 2.0]
        result = compare_strategies("A", a, "B", b)
        assert abs(result.cohens_d) < 1e-9

    def test_recommendation_string_not_empty(self) -> None:
        a = [5.0] * 30
        b = [3.0] * 30
        result = compare_strategies("AGG", a, "DEF", b)
        assert len(result.recommendation) > 0
