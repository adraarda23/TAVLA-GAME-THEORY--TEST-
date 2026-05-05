"""Yasal hamle üretici — Türk Tavlası.

Yön kuralları:
  O1 (PLAYER1): low → high (idx artar, bearoff at idx=24)
  O2 (PLAYER2): high → low (idx azalır, bearoff at idx=-1)

Bir Move = SingleMove listesi.
SingleMove = (from_idx, to_idx)
  - from_idx == BAR_IDX  → bardan giriş
  - to_idx  == BEAROFF_IDX → toplamadan çıkış
  Diğer durumlar: 0-indexed board indeksleri (0..23).
"""

from __future__ import annotations

from typing import NamedTuple

from tavla_analyzer.core.dice import dice_values
from tavla_analyzer.core.rules import (
    get_bar_entry_points,
    is_point_open,
    opponent,
)
from tavla_analyzer.core.state import (
    NUM_POINTS,
    PLAYER1,
    BackgammonState,
)

BAR_IDX: int = -1
BEAROFF_IDX: int = 24

# Erken terminasyon: bu kadar farklı hamle bulununca üretimi durdur.
# Daha büyük bir sayı = daha doğru ama daha yavaş.
MAX_MOVES_LIMIT: int = 50


class SingleMove(NamedTuple):
    """Tek bir pul hareketi."""

    from_idx: int  # BAR_IDX veya 0..23
    to_idx: int    # BEAROFF_IDX veya 0..23


Move = tuple[SingleMove, ...]

_EMPTY_MOVE: Move = ()


def _sign(player: int) -> int:
    return 1 if player == PLAYER1 else -1


def _move_destination(player: int, from_idx: int, die: int) -> int:
    """Hamle sonrası varış indeksi.

    O1 (PLAYER1): low→high → from_idx + die
    O2 (PLAYER2): high→low → from_idx - die
    """
    if player == PLAYER1:
        return from_idx + die
    return from_idx - die


def _is_bearoff_destination(player: int, dest: int) -> bool:
    """dest bearoff bölgesine giriyor mu?"""
    if player == PLAYER1:
        return dest >= NUM_POINTS   # >= 24
    return dest < 0                  # < 0


def _apply_single(
    board: list[int],
    bar: list[int],
    borne_off: list[int],
    player: int,
    sm: "SingleMove",
) -> tuple[list[int], list[int], list[int]]:
    """Tek hamleyi uygula, yeni (board, bar, borne_off) döndür."""
    b = board[:]
    br = bar[:]
    bo = borne_off[:]
    sign = _sign(player)
    opp = opponent(player)
    opp_sign = _sign(opp)

    if sm.from_idx == BAR_IDX:
        br[player] -= 1
    else:
        b[sm.from_idx] -= sign

    if sm.to_idx == BEAROFF_IDX:
        bo[player] += 1
    else:
        # Rakip blot vuruldu mu?
        if b[sm.to_idx] * opp_sign == 1:
            b[sm.to_idx] = 0
            br[opp] += 1
        b[sm.to_idx] += sign

    return b, br, bo


def _bearoff_exact_idx(player: int, die: int) -> int:
    """Tam bearoff için beklenen kaynak indeksi.

    O1 home 18-23, bearoff at 24:  die=1 → idx=23, die=6 → idx=18  →  idx = 24-die
    O2 home  0-5,  bearoff at -1:  die=1 → idx=0,  die=6 → idx=5   →  idx = die-1
    """
    if player == PLAYER1:
        return NUM_POINTS - die      # 24 - die
    return die - 1


def _generate_moves_recursive(
    board: list[int],
    bar: list[int],
    borne_off: list[int],
    player: int,
    remaining_dice: list[int],
    current_move: list[SingleMove],
    all_complete: list[Move],
    max_dice_used: list[int],
    limit: int = MAX_MOVES_LIMIT,
) -> None:
    """Backtracking ile tüm yasal hamleleri üret — maksimum dice kullanımı zorunlu."""
    if not remaining_dice:
        _record(current_move, all_complete, max_dice_used)
        return
    # Erken çıkış: yeterli hamle toplandıysa
    if len(all_complete) >= limit * 2:
        return

    sign = _sign(player)
    can_move = False

    # --- BAR ÖNCELİĞİ ---
    if bar[player] > 0:
        entry_pts = get_bar_entry_points(player)
        for die in sorted(set(remaining_dice)):
            if player == PLAYER1:
                target = die - 1              # O1: die=1→idx=0, die=6→idx=5
            else:
                target = NUM_POINTS - die     # O2: die=1→idx=23, die=6→idx=18

            if target not in entry_pts:
                continue
            if not (0 <= target < NUM_POINTS):
                continue
            if is_point_open(tuple(board), target, player):
                sm = SingleMove(BAR_IDX, target)
                nb, nbr, nbo = _apply_single(board, bar, borne_off, player, sm)
                new_dice = _remove_one(remaining_dice, die)
                can_move = True
                current_move.append(sm)
                _generate_moves_recursive(
                    nb, nbr, nbo, player, new_dice, current_move, all_complete, max_dice_used, limit
                )
                current_move.pop()

        if not can_move:
            _record(current_move, all_complete, max_dice_used)
        return

    # --- NORMAL HAMLE veya BEAROFF ---
    all_home = _all_checkers_home(board, bar, player)

    for die in sorted(set(remaining_dice)):
        for idx in range(NUM_POINTS):
            if board[idx] * sign <= 0:
                continue

            dest = _move_destination(player, idx, die)

            if _is_bearoff_destination(player, dest) and all_home:
                # Bearoff: tam veya overflow
                exact_idx = _bearoff_exact_idx(player, die)
                if idx == exact_idx:
                    # Tam bearoff
                    sm = SingleMove(idx, BEAROFF_IDX)
                    nb, nbr, nbo = _apply_single(board, bar, borne_off, player, sm)
                    new_dice = _remove_one(remaining_dice, die)
                    can_move = True
                    current_move.append(sm)
                    _generate_moves_recursive(
                        nb, nbr, nbo, player, new_dice, current_move, all_complete, max_dice_used
                    )
                    current_move.pop()
                elif not _has_checker_at(board, exact_idx, player):
                    # Overflow: exact nokta boş, en yakın dolu noktadan çıkar
                    if _is_overflow_valid(player, idx, exact_idx):
                        sm = SingleMove(idx, BEAROFF_IDX)
                        nb, nbr, nbo = _apply_single(board, bar, borne_off, player, sm)
                        new_dice = _remove_one(remaining_dice, die)
                        can_move = True
                        current_move.append(sm)
                        _generate_moves_recursive(
                            nb, nbr, nbo, player, new_dice, current_move, all_complete, max_dice_used
                        )
                        current_move.pop()
            elif 0 <= dest < NUM_POINTS:
                if is_point_open(tuple(board), dest, player):
                    sm = SingleMove(idx, dest)
                    nb, nbr, nbo = _apply_single(board, bar, borne_off, player, sm)
                    new_dice = _remove_one(remaining_dice, die)
                    can_move = True
                    current_move.append(sm)
                    _generate_moves_recursive(
                        nb, nbr, nbo, player, new_dice, current_move, all_complete, max_dice_used
                    )
                    current_move.pop()

    if not can_move:
        _record(current_move, all_complete, max_dice_used)


def _is_overflow_valid(player: int, idx: int, exact_idx: int) -> bool:
    """Overflow bearoff geçerli mi?

    O1 (low→high): exact_idx boş, checker_idx < exact_idx  →  çıkaramayız
                   exact_idx boş, checker_idx > exact_idx  →  overflow, çıkar
    O2 (high→low): exact_idx boş, checker_idx > exact_idx  →  çıkaramayız
                   exact_idx boş, checker_idx < exact_idx  →  overflow, çıkar
    """
    if player == PLAYER1:
        # Sadece exact_idx'ten farther away olanlar değil, closer olanlar için overflow
        # exact_idx = 24-die; overflow = checker on idx > exact_idx (closer to off)
        return idx > exact_idx
    else:
        # exact_idx = die-1; overflow = checker on idx < exact_idx (closer to off)
        return idx < exact_idx


def _has_checker_at(board: list[int], idx: int, player: int) -> bool:
    if idx < 0 or idx >= NUM_POINTS:
        return False
    return board[idx] * _sign(player) > 0


def _record(
    current_move: list[SingleMove],
    all_complete: list[Move],
    max_dice_used: list[int],
) -> None:
    n = len(current_move)
    if n > max_dice_used[0]:
        max_dice_used[0] = n
        all_complete.clear()
    if n == max_dice_used[0]:
        all_complete.append(tuple(current_move))


def _remove_one(lst: list[int], val: int) -> list[int]:
    new = lst[:]
    new.remove(val)
    return new


def _all_checkers_home(board: list[int], bar: list[int], player: int) -> bool:
    if bar[player] > 0:
        return False
    sign = _sign(player)
    home_start, home_end = (18, 23) if player == PLAYER1 else (0, 5)
    for idx, v in enumerate(board):
        if v * sign > 0 and not (home_start <= idx <= home_end):
            return False
    return True


def generate_legal_moves(
    state: BackgammonState,
    dice: tuple[int, int],
    limit: int = MAX_MOVES_LIMIT,
) -> list[Move]:
    """Verilen durum ve zar için yasal hamle dizilerini üret.

    Kurallar:
    - Bardan çıkış önceliklidir
    - Maksimum dice kullanımı zorunludur
    - Terminal pozisyonda [()] döner
    - limit: en fazla bu kadar unique hamle döner (performans için)
    """
    if state.is_terminal():
        return [_EMPTY_MOVE]

    values = dice_values(dice)
    board = list(state.board)
    bar = list(state.bar)
    borne_off = list(state.borne_off)
    player = state.turn

    all_complete: list[Move] = []
    max_dice_used: list[int] = [0]

    _generate_moves_recursive(
        board, bar, borne_off, player, values, [], all_complete, max_dice_used,
        limit=limit,
    )

    if not all_complete:
        return [_EMPTY_MOVE]

    seen: dict[Move, None] = {}
    result: list[Move] = []
    for m in all_complete:
        if m not in seen:
            seen[m] = None
            result.append(m)
            if len(result) >= limit:
                break
    return result


def apply_move(state: BackgammonState, move: Move) -> BackgammonState:
    """Hamleyi uygula ve yeni state döndür."""
    board = list(state.board)
    bar = list(state.bar)
    borne_off = list(state.borne_off)
    player = state.turn

    for sm in move:
        board, bar, borne_off = _apply_single(board, bar, borne_off, player, sm)

    return state.copy_with(
        board=tuple(board),
        bar=(bar[0], bar[1]),
        borne_off=(borne_off[0], borne_off[1]),
        turn=opponent(player),
        move_number=state.move_number + 1,
    )
