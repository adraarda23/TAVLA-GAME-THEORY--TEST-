"""Monte Carlo pozisyon havuzu üretici."""

from __future__ import annotations

import random
from dataclasses import dataclass

from tqdm import tqdm

from tavla_analyzer.core.dice import roll_dice
from tavla_analyzer.core.moves import apply_move, generate_legal_moves
from tavla_analyzer.core.state import PLAYER1, PLAYER2, BackgammonState
from tavla_analyzer.strategy.phase import GamePhase, detect_phase

# Faz başına hedef sample sayıları
SAMPLE_SIZES: dict[str, int] = {
    GamePhase.OPENING: 200,
    GamePhase.EARLY_MIDGAME: 500,
    GamePhase.MIDGAME: 1000,
    GamePhase.TRANSITION: 500,
    GamePhase.RACE: 300,
    GamePhase.BEAROFF: 300,
    GamePhase.HOLDING: 300,
    GamePhase.BLITZ: 200,
    GamePhase.BACKGAME: 100,
    GamePhase.PRIME: 300,
}
TOTAL_POSITIONS = sum(SAMPLE_SIZES.values())


@dataclass
class PositionSample:
    """Örneklenmiş bir pozisyon."""

    state: BackgammonState
    phase: GamePhase
    game_id: int
    move_at: int


def _play_random_game(
    rng: random.Random,
    max_moves: int = 400,
) -> list[tuple[BackgammonState, int]]:
    """Basit random self-play oyunu; tüm pozisyon snapshot'larını döndür."""
    snapshots: list[tuple[BackgammonState, int]] = []
    state = BackgammonState()
    for move_num in range(max_moves):
        if state.is_terminal():
            break
        snapshots.append((state, move_num))
        dice = roll_dice(rng)
        moves = generate_legal_moves(state, dice)
        if not moves:
            state = state.copy_with(
                turn=PLAYER2 if state.turn == PLAYER1 else PLAYER1,
                move_number=state.move_number + 1,
            )
            continue
        chosen = rng.choice(moves)
        state = apply_move(state, chosen)
    return snapshots


def generate_position_pool(
    seed: int = 42,
    sample_sizes: dict[str, int] | None = None,
    show_progress: bool = True,
) -> list[PositionSample]:
    """Faz dengeli pozisyon havuzu üret.

    Her fazdan istenilen sayıda pozisyon toplanana kadar rastgele oyunlar oynar.
    """
    if sample_sizes is None:
        sample_sizes = SAMPLE_SIZES

    rng = random.Random(seed)
    buckets: dict[str, list[PositionSample]] = {p: [] for p in sample_sizes}
    targets = {p: n for p, n in sample_sizes.items()}
    total_target = sum(targets.values())

    game_id = 0
    pbar = tqdm(total=total_target, desc="Pozisyon örnekleniyor", disable=not show_progress)
    filled = 0

    MAX_GAMES = 200_000
    while any(len(buckets[p]) < targets[p] for p in targets):
        snapshots = _play_random_game(rng)
        for state, move_at in snapshots:
            phase = detect_phase(state)
            phase_key = phase.value
            if phase_key in buckets and len(buckets[phase_key]) < targets[phase_key]:
                sample = PositionSample(
                    state=state,
                    phase=phase,
                    game_id=game_id,
                    move_at=move_at,
                )
                buckets[phase_key].append(sample)
                filled += 1
                pbar.update(1)
                if filled >= total_target:
                    break
        game_id += 1
        if game_id > MAX_GAMES:
            # Nadir fazlar için yeterli örnek bulunamadı; mevcut ile devam et
            break

    pbar.close()
    result: list[PositionSample] = []
    for samples in buckets.values():
        result.extend(samples)
    return result
