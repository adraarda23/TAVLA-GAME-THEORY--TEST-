"""İstatistiksel analiz: CI, hypothesis testing, effect size."""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
from scipy import stats


@dataclass
class StrategyStats:
    """Bir strateji için istatistiksel özet."""

    mean: float
    std: float
    median: float
    n: int
    ci_lower: float
    ci_upper: float
    win_rate: float  # EV > 0 oranı


@dataclass
class ComparisonResult:
    """İki strateji arasındaki karşılaştırma."""

    a_name: str
    b_name: str
    t_statistic: float
    p_value: float
    cohens_d: float
    significant: bool  # p < 0.05
    recommendation: str


@dataclass
class PhaseStatsSummary:
    """Bir (faz, zar_tipi) çifti için tam istatistik."""

    phase: str
    dice_category: str
    aggressive: StrategyStats | None
    defensive: StrategyStats | None
    structural: StrategyStats | None
    comparisons: list[ComparisonResult] = field(default_factory=list)
    best_strategy: str = ""


def compute_strategy_stats(ev_values: list[float]) -> StrategyStats:
    """EV değerleri listesinden istatistik üret."""
    if not ev_values:
        return StrategyStats(0.0, 0.0, 0.0, 0, 0.0, 0.0, 0.0)

    arr = np.array(ev_values, dtype=float)
    n = len(arr)
    mean = float(np.mean(arr))
    std = float(np.std(arr, ddof=1)) if n > 1 else 0.0
    median = float(np.median(arr))
    win_rate = float(np.mean(arr > 0))

    # 95% CI (t-distribution)
    if n > 1:
        se = std / math.sqrt(n)
        t_crit = float(stats.t.ppf(0.975, df=n - 1))
        ci_lower = mean - t_crit * se
        ci_upper = mean + t_crit * se
    else:
        ci_lower = mean
        ci_upper = mean

    return StrategyStats(
        mean=mean,
        std=std,
        median=median,
        n=n,
        ci_lower=ci_lower,
        ci_upper=ci_upper,
        win_rate=win_rate,
    )


def compare_strategies(
    a_name: str,
    a_values: list[float],
    b_name: str,
    b_values: list[float],
) -> ComparisonResult:
    """İki strateji arasında iki örnekli t-testi ve Cohen's d hesapla."""
    if len(a_values) < 2 or len(b_values) < 2:
        return ComparisonResult(
            a_name=a_name,
            b_name=b_name,
            t_statistic=0.0,
            p_value=1.0,
            cohens_d=0.0,
            significant=False,
            recommendation="Yetersiz veri",
        )

    a_arr = np.array(a_values, dtype=float)
    b_arr = np.array(b_values, dtype=float)

    t_stat, p_val = stats.ttest_ind(a_arr, b_arr, equal_var=False)

    # Cohen's d
    pooled_std = math.sqrt(
        (np.std(a_arr, ddof=1) ** 2 + np.std(b_arr, ddof=1) ** 2) / 2
    )
    if pooled_std < 1e-9:
        d = 0.0
    else:
        d = float((np.mean(a_arr) - np.mean(b_arr)) / pooled_std)

    significant = bool(p_val < 0.05)

    if not significant:
        rec = f"{a_name} ile {b_name} arasında anlamlı fark yok (p={p_val:.3f})"
    elif np.mean(a_arr) > np.mean(b_arr):
        mag = "büyük" if abs(d) > 0.8 else "orta" if abs(d) > 0.5 else "küçük"
        rec = f"{a_name}, {b_name}'den anlamlı şekilde daha avantajlı (p={p_val:.3f}, d={d:.2f}, etki={mag})"
    else:
        mag = "büyük" if abs(d) > 0.8 else "orta" if abs(d) > 0.5 else "küçük"
        rec = f"{b_name}, {a_name}'den anlamlı şekilde daha avantajlı (p={p_val:.3f}, d={d:.2f}, etki={mag})"

    return ComparisonResult(
        a_name=a_name,
        b_name=b_name,
        t_statistic=float(t_stat),
        p_value=float(p_val),
        cohens_d=d,
        significant=significant,
        recommendation=rec,
    )
