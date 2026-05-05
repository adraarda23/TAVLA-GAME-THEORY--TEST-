"""Analiz sonuçlarını faz ve zar kategorisine göre topla ve istatistik üret."""

from __future__ import annotations

import multiprocessing
from dataclasses import dataclass

from tqdm import tqdm

from tavla_analyzer.analysis.monte_carlo import PositionSample
from tavla_analyzer.analysis.statistics import (
    ComparisonResult,
    PhaseStatsSummary,
    compare_strategies,
    compute_strategy_stats,
)
from tavla_analyzer.core.dice import DICE_COMBINATIONS, dice_category
from tavla_analyzer.search.expectimax import analyze_position
from tavla_analyzer.strategy.classifier import MoveCategory


@dataclass
class RawRecord:
    """Tek bir (pozisyon, zar, kategori) ölçümü."""

    phase: str
    dice_cat: str
    aggressive_ev: float | None
    defensive_ev: float | None
    structural_ev: float | None
    best_category: str


def _analyze_one(args: tuple[PositionSample, tuple[int, int]]) -> RawRecord | None:
    """Worker fonksiyonu — tek pozisyon + zar analizi."""
    sample, dice = args
    try:
        result = analyze_position(sample.state, dice)
        agg_ev = result.aggressive.ev if result.aggressive else None
        def_ev = result.defensive.ev if result.defensive else None
        str_ev = result.structural.ev if result.structural else None
        best = result.best_overall.value if result.best_overall else ""
        return RawRecord(
            phase=sample.phase.value,
            dice_cat=dice_category(dice),
            aggressive_ev=agg_ev,
            defensive_ev=def_ev,
            structural_ev=str_ev,
            best_category=best,
        )
    except Exception:
        return None


def run_batch_analysis(
    samples: list[PositionSample],
    num_workers: int = 4,
    show_progress: bool = True,
) -> list[RawRecord]:
    """Tüm pozisyon × zar kombinasyonlarını paralel analiz et."""
    # Her pozisyon için tüm 21 zar kombinasyonu
    tasks: list[tuple[PositionSample, tuple[int, int]]] = []
    for sample in samples:
        for dice_combo, _ in DICE_COMBINATIONS:
            tasks.append((sample, dice_combo))

    records: list[RawRecord] = []
    if num_workers <= 1:
        iterable = tqdm(tasks, desc="Analiz ediliyor", disable=not show_progress)
        for task in iterable:
            r = _analyze_one(task)
            if r:
                records.append(r)
    else:
        with multiprocessing.Pool(processes=num_workers) as pool:
            iterable = tqdm(
                pool.imap_unordered(_analyze_one, tasks, chunksize=50),
                total=len(tasks),
                desc="Analiz ediliyor (parallel)",
                disable=not show_progress,
            )
            for r in iterable:
                if r:
                    records.append(r)

    return records


def aggregate_statistics(records: list[RawRecord]) -> list[PhaseStatsSummary]:
    """Kayıtları faz × zar kategorisine göre gruplandır ve istatistik üret."""
    # Gruplama
    groups: dict[tuple[str, str], dict[str, list[float]]] = {}
    for rec in records:
        key = (rec.phase, rec.dice_cat)
        if key not in groups:
            groups[key] = {
                MoveCategory.AGGRESSIVE: [],
                MoveCategory.DEFENSIVE: [],
                MoveCategory.STRUCTURAL: [],
            }
        if rec.aggressive_ev is not None:
            groups[key][MoveCategory.AGGRESSIVE].append(rec.aggressive_ev)
        if rec.defensive_ev is not None:
            groups[key][MoveCategory.DEFENSIVE].append(rec.defensive_ev)
        if rec.structural_ev is not None:
            groups[key][MoveCategory.STRUCTURAL].append(rec.structural_ev)

    summaries: list[PhaseStatsSummary] = []
    for (phase, dice_cat), evs in groups.items():
        agg_stats = compute_strategy_stats(evs[MoveCategory.AGGRESSIVE]) if evs[MoveCategory.AGGRESSIVE] else None
        def_stats = compute_strategy_stats(evs[MoveCategory.DEFENSIVE]) if evs[MoveCategory.DEFENSIVE] else None
        str_stats = compute_strategy_stats(evs[MoveCategory.STRUCTURAL]) if evs[MoveCategory.STRUCTURAL] else None

        # Karşılaştırmalar
        comparisons: list[ComparisonResult] = []
        pairs = [
            (MoveCategory.AGGRESSIVE, evs[MoveCategory.AGGRESSIVE],
             MoveCategory.DEFENSIVE, evs[MoveCategory.DEFENSIVE]),
            (MoveCategory.AGGRESSIVE, evs[MoveCategory.AGGRESSIVE],
             MoveCategory.STRUCTURAL, evs[MoveCategory.STRUCTURAL]),
            (MoveCategory.DEFENSIVE, evs[MoveCategory.DEFENSIVE],
             MoveCategory.STRUCTURAL, evs[MoveCategory.STRUCTURAL]),
        ]
        for a_cat, a_vals, b_cat, b_vals in pairs:
            if a_vals and b_vals:
                comparisons.append(compare_strategies(a_cat, a_vals, b_cat, b_vals))

        # En iyi strateji (ortalama EV'ye göre)
        best = ""
        best_mean = float("-inf")
        for cat, st in [(MoveCategory.AGGRESSIVE, agg_stats),
                        (MoveCategory.DEFENSIVE, def_stats),
                        (MoveCategory.STRUCTURAL, str_stats)]:
            if st and st.mean > best_mean:
                best_mean = st.mean
                best = cat

        summaries.append(PhaseStatsSummary(
            phase=phase,
            dice_category=dice_cat,
            aggressive=agg_stats,
            defensive=def_stats,
            structural=str_stats,
            comparisons=comparisons,
            best_strategy=best,
        ))

    summaries.sort(key=lambda s: (s.phase, s.dice_category))
    return summaries
