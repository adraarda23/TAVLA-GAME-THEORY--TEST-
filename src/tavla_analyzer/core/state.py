"""BackgammonState: Türk Tavlası oyun durumunu temsil eden veri yapısı."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from typing import Optional

# Oyun sabitleri
NUM_POINTS: int = 24
NUM_CHECKERS_PER_PLAYER: int = 15
PLAYER1: int = 0
PLAYER2: int = 1

# Başlangıç pozisyonu (Türk Tavlası standart)
# board[i] > 0 → oyuncu1'in pul sayısı, board[i] < 0 → oyuncu2'nin pul sayısı
# Noktalar 1-indexed, array 0-indexed (board[0] = nokta 1)
INITIAL_BOARD: tuple[int, ...] = tuple(
    [
        2,   # nokta 1: oyuncu1 2 pul
        0, 0, 0, 0,
        -5,  # nokta 6: oyuncu2 5 pul
        0, 0, 0, 0, 0,
        5,   # nokta 12: oyuncu1 5 pul
        0, 0, 0, 0,
        -3,  # nokta 17: oyuncu2 3 pul
        0,
        -5,  # nokta 19: oyuncu2 5 pul
        0, 0, 0,
        3,   # nokta 24: oyuncu1 3 pul (not: standart 24. nokta, ama Türk tavlasında 19)
        0,
    ]
)

# Gerçek başlangıç yerleşimi (Türk Tavlası):
# O1: nokta 1 (idx=0): +2, nokta 12 (idx=11): +5, nokta 17 (idx=16): +3, nokta 19 (idx=18): +5
# O2: nokta 24 (idx=23): -2, nokta 13 (idx=12): -5, nokta 8 (idx=7): -3, nokta 6 (idx=5): -5
_BOARD: list[int] = [0] * NUM_POINTS
_BOARD[0] = 2    # oyuncu1: nokta 1
_BOARD[11] = 5   # oyuncu1: nokta 12
_BOARD[16] = 3   # oyuncu1: nokta 17
_BOARD[18] = 5   # oyuncu1: nokta 19
_BOARD[23] = -2  # oyuncu2: nokta 24
_BOARD[12] = -5  # oyuncu2: nokta 13
_BOARD[7] = -3   # oyuncu2: nokta 8
_BOARD[5] = -5   # oyuncu2: nokta 6
INITIAL_BOARD = tuple(_BOARD)

# Oyuncu home board aralıkları (0-indexed, inclusive)
# O1: noktalar 19-24 → idx 18-23
# O2: noktalar 1-6  → idx 0-5
HOME_BOARD: dict[int, tuple[int, int]] = {
    PLAYER1: (18, 23),  # noktalar 19-24
    PLAYER2: (0, 5),    # noktalar 1-6
}

# Bara giriş noktası: rakibin home board'u
BAR_ENTRY_RANGE: dict[int, tuple[int, int]] = {
    PLAYER1: (0, 5),    # O1 bardan çıkış → O2'nin home board'u (noktalar 1-6)
    PLAYER2: (18, 23),  # O2 bardan çıkış → O1'nin home board'u (noktalar 19-24)
}


class InvalidStateError(Exception):
    """Geçersiz oyun durumu."""


@dataclass
class BackgammonState:
    """Türk Tavlası oyun durumu.

    board: 24 elemanlı tuple; pozitif = oyuncu1 pulları, negatif = oyuncu2 pulları.
    bar: bar'daki pul sayısı; bar[0] = oyuncu1, bar[1] = oyuncu2.
    borne_off: toplamış pul sayısı; borne_off[0] = oyuncu1, borne_off[1] = oyuncu2.
    turn: sıra kimin (PLAYER1=0, PLAYER2=1).
    move_number: toplam hamle sayacı.
    """

    board: tuple[int, ...] = field(default_factory=lambda: INITIAL_BOARD)
    bar: tuple[int, int] = (0, 0)
    borne_off: tuple[int, int] = (0, 0)
    turn: int = PLAYER1
    move_number: int = 0

    def __post_init__(self) -> None:
        if len(self.board) != NUM_POINTS:
            raise InvalidStateError(f"board length must be {NUM_POINTS}, got {len(self.board)}")
        if self.turn not in (PLAYER1, PLAYER2):
            raise InvalidStateError(f"turn must be 0 or 1, got {self.turn}")

    # ------------------------------------------------------------------
    # Temel yardımcılar
    # ------------------------------------------------------------------

    def checkers_on_board(self, player: int) -> int:
        """Tahtadaki pul sayısı."""
        sign = 1 if player == PLAYER1 else -1
        return sum(v * sign for v in self.board if v * sign > 0)

    def all_checkers_home(self, player: int) -> bool:
        """Tüm pullar home board'da mı (bearoff başlayabilir)?"""
        on_bar = self.bar[player]
        if on_bar > 0:
            return False
        home_start, home_end = HOME_BOARD[player]
        sign = 1 if player == PLAYER1 else -1
        for idx, v in enumerate(self.board):
            if v * sign > 0 and not (home_start <= idx <= home_end):
                return False
        return True

    def is_terminal(self) -> bool:
        """Oyun bitti mi?"""
        return self.borne_off[0] == NUM_CHECKERS_PER_PLAYER or self.borne_off[1] == NUM_CHECKERS_PER_PLAYER

    def winner(self) -> Optional[int]:
        """Kazanan oyuncu (terminal değilse None)."""
        if self.borne_off[0] == NUM_CHECKERS_PER_PLAYER:
            return PLAYER1
        if self.borne_off[1] == NUM_CHECKERS_PER_PLAYER:
            return PLAYER2
        return None

    def game_score(self, from_perspective: int) -> float:
        """Oyun puanı: 1=normal, 2=mars, 3=backgammon; negatif = kaybedildi."""
        winner = self.winner()
        if winner is None:
            return 0.0
        loser = 1 - winner
        base = 1.0
        if self.borne_off[loser] == 0:
            # Mars veya backgammon
            loser_on_bar = self.bar[loser]
            home_start, home_end = HOME_BOARD[winner]
            loser_in_winner_home = sum(
                abs(v) for idx, v in enumerate(self.board)
                if (v > 0 and loser == PLAYER1) or (v < 0 and loser == PLAYER2)
                if home_start <= idx <= home_end
            )
            if loser_on_bar > 0 or loser_in_winner_home > 0:
                base = 3.0  # backgammon
            else:
                base = 2.0  # mars
        return base if winner == from_perspective else -base

    def pip_count(self, player: int) -> int:
        """Oyuncunun toplam pip sayısı (düşürülmesi gereken mesafe)."""
        import numpy as _np
        sign = 1 if player == PLAYER1 else -1
        board_arr = _np.array(self.board, dtype=_np.int32)
        masked = board_arr * sign
        occupied = _np.maximum(masked, 0)
        idx = _np.arange(NUM_POINTS, dtype=_np.int32)
        pips = (NUM_POINTS - idx) if player == PLAYER1 else (idx + 1)
        total = int(_np.dot(pips, occupied))
        total += self.bar[player] * (NUM_POINTS + 1)
        return total

    def copy_with(
        self,
        board: Optional[tuple[int, ...]] = None,
        bar: Optional[tuple[int, int]] = None,
        borne_off: Optional[tuple[int, int]] = None,
        turn: Optional[int] = None,
        move_number: Optional[int] = None,
    ) -> "BackgammonState":
        return BackgammonState(
            board=board if board is not None else self.board,
            bar=bar if bar is not None else self.bar,
            borne_off=borne_off if borne_off is not None else self.borne_off,
            turn=turn if turn is not None else self.turn,
            move_number=move_number if move_number is not None else self.move_number,
        )

    def position_hash(self) -> str:
        """Deterministik hash (test + memoization için)."""
        key = (self.board, self.bar, self.borne_off, self.turn)
        return hashlib.md5(str(key).encode()).hexdigest()[:16]

    def __repr__(self) -> str:
        return (
            f"BackgammonState(turn={self.turn}, bar={self.bar}, "
            f"borne_off={self.borne_off}, move={self.move_number})"
        )
