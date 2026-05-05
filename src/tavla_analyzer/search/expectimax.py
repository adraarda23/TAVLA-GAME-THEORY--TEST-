"""Pozisyon değerlendirme motoru.

Değerlendirme yaklaşımı:
- Hızlı mod (batch analizi için, varsayılan): 0.5-ply
  Hamle sonrası pozisyon doğrudan değerlendirilir + blot exposure cezası.
  Karmaşıklık: O(N_moves × eval_cost) — 1ms/pozisyon altında.
- Tam mod (tek pozisyon analizi için): 1-ply expectimax
  Rakibin optimal yanıtı simüle edilir.
  Karmaşıklık: O(N_moves × 21_dice × N_opp_moves × eval_cost) — ~3s/pozisyon.

Araştırma amacı (stratejileri karşılaştırmak) için 0.5-ply yeterlidir:
stratejiler arası sıralama korunur, mutlak EV değerleri yaklaşıktır.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from tavla_analyzer.core.dice import DICE_COMBINATIONS
from tavla_analyzer.core.moves import Move, apply_move, generate_legal_moves
from tavla_analyzer.core.rules import opponent
from tavla_analyzer.core.state import NUM_POINTS, BackgammonState
from tavla_analyzer.search.evaluator import evaluate_position
from tavla_analyzer.strategy.classifier import MoveCategory, classify_move


@dataclass
class CategoryEV:
    """Bir kategori için beklenen değer özeti."""

    category: MoveCategory
    best_move: Move
    ev: float
    move_count: int


@dataclass
class PositionAnalysis:
    """Tek pozisyon için tam analiz sonucu."""

    state_hash: str
    aggressive: CategoryEV | None = None
    defensive: CategoryEV | None = None
    structural: CategoryEV | None = None
    best_overall: MoveCategory | None = None
    all_moves_ev: dict[Move, float] = field(default_factory=dict)


def _blot_exposure_penalty(state: BackgammonState, perspective: int) -> float:
    """Kalan blot'ların vurulma riski cezası.

    Her blot için 6 komşu noktada rakip pul sayısını hesapla.
    Yüksek risk = negatif katkı.
    """
    opp = opponent(perspective)
    opp_sign = 1 if opp == 0 else -1
    sign = 1 if perspective == 0 else -1
    penalty = 0.0
    board = state.board
    for idx in range(NUM_POINTS):
        if board[idx] * sign != 1:  # sadece blot'lar
            continue
        # Rakip nereden vurabilir?
        for die in range(1, 7):
            if perspective == 0:
                attacker = idx + die   # O2 (high→low): from idx+die hits idx
            else:
                attacker = idx - die   # O1 (low→high): from idx-die hits idx
            if 0 <= attacker < NUM_POINTS and board[attacker] * opp_sign >= 1:
                penalty -= 0.5 * (1.0 / die)  # yakın tehdit daha ağır
    return penalty


def compute_move_ev(
    state: BackgammonState,
    move: Move,
    perspective: int,
    fast: bool = True,
) -> float:
    """Hamlenin beklenen değerini hesapla.

    fast=True (varsayılan): 0.5-ply — hamle sonrası eval + blot cezası.
    fast=False: 1-ply expectimax — rakibin optimal yanıtını simüle eder.
    """
    after = apply_move(state, move)
    if after.is_terminal():
        return evaluate_position(after, perspective)

    if fast:
        return evaluate_position(after, perspective) + _blot_exposure_penalty(after, perspective)

    # Full 1-ply
    return _opponent_expected_value(after, perspective)


def _opponent_expected_value(state: BackgammonState, perspective: int) -> float:
    """1-ply: rakibin tüm zarlar için optimal yanıtı."""
    opp = opponent(perspective)
    total_ev = 0.0
    for dice_combo, prob in DICE_COMBINATIONS:
        opp_moves = generate_legal_moves(state, dice_combo, limit=20)
        if not opp_moves or not opp_moves[0]:
            total_ev += prob * evaluate_position(state, perspective)
            continue
        best_ev_opp = float("-inf")
        best_after = state
        for m in opp_moves:
            after = apply_move(state, m)
            ev_opp = evaluate_position(after, opp)
            if ev_opp > best_ev_opp:
                best_ev_opp = ev_opp
                best_after = after
        total_ev += prob * evaluate_position(best_after, perspective)
    return total_ev


def analyze_position(
    state: BackgammonState,
    dice: tuple[int, int],
) -> PositionAnalysis:
    """Verilen pozisyon ve zar için 3 kategori EV analizini yap."""
    perspective = state.turn
    moves = generate_legal_moves(state, dice)

    analysis = PositionAnalysis(state_hash=state.position_hash())

    cat_best: dict[MoveCategory, tuple[Move, float]] = {}
    cat_counts: dict[MoveCategory, int] = {c: 0 for c in MoveCategory}

    for move in moves:
        cat = classify_move(move, state)
        ev = compute_move_ev(state, move, perspective)
        analysis.all_moves_ev[move] = ev
        cat_counts[cat] += 1

        if cat not in cat_best or ev > cat_best[cat][1]:
            cat_best[cat] = (move, ev)

    for cat, (best_move, ev) in cat_best.items():
        cev = CategoryEV(
            category=cat,
            best_move=best_move,
            ev=ev,
            move_count=cat_counts[cat],
        )
        if cat == MoveCategory.AGGRESSIVE:
            analysis.aggressive = cev
        elif cat == MoveCategory.DEFENSIVE:
            analysis.defensive = cev
        else:
            analysis.structural = cev

    available = [
        (cat, data.ev)
        for cat, data in [
            (MoveCategory.AGGRESSIVE, analysis.aggressive),
            (MoveCategory.DEFENSIVE, analysis.defensive),
            (MoveCategory.STRUCTURAL, analysis.structural),
        ]
        if data is not None
    ]
    if available:
        analysis.best_overall = max(available, key=lambda x: x[1])[0]

    return analysis
