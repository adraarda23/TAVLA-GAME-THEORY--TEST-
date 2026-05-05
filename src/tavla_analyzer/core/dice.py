"""Zar olasılıkları ve kombinasyonları — Türk Tavlası.

Türk Tavlası'nda standart 2 zar kullanılır. Çift zar (doublet) durumunda
4 hamle hakkı vardır. Küp (doubling cube) YOKTUR.
"""

from __future__ import annotations

import random
from typing import Iterator

# 21 unique zar kombinasyonu: (d1, d2) ile d1 <= d2
# Çift (d1==d2): olasılık 1/36  → sadece 1 yol
# Farklı (d1!=d2): olasılık 2/36 → 2 yol (d1,d2) + (d2,d1)
DICE_COMBINATIONS: tuple[tuple[tuple[int, int], float], ...] = tuple(
    sorted(
        [
            ((d1, d2), 1 / 36 if d1 == d2 else 2 / 36)
            for d1 in range(1, 7)
            for d2 in range(d1, 7)
        ],
        key=lambda x: x[0],
    )
)

assert len(DICE_COMBINATIONS) == 21, "21 unique kombinasyon olmalı"
assert abs(sum(p for _, p in DICE_COMBINATIONS) - 1.0) < 1e-9, "Olasılıklar toplamı 1 olmalı"


def is_doublet(dice: tuple[int, int]) -> bool:
    """Çift zar mı?"""
    return dice[0] == dice[1]


def dice_values(dice: tuple[int, int]) -> list[int]:
    """Kullanılabilir zar değerleri listesi.

    Çift zar → her değer 4 kez; normal → iki farklı değer.
    """
    if is_doublet(dice):
        return [dice[0]] * 4
    return list(dice)


def roll_dice(rng: random.Random) -> tuple[int, int]:
    """Rastgele iki zar at."""
    d1 = rng.randint(1, 6)
    d2 = rng.randint(1, 6)
    return (d1, d2)


def all_dice_combinations() -> Iterator[tuple[tuple[int, int], float]]:
    """Tüm 21 zar kombinasyonunu ve olasılıklarını döndür."""
    yield from DICE_COMBINATIONS


def dice_category(dice: tuple[int, int]) -> str:
    """Zar tipini kategorize et (raporlama için).

    low  : toplam <= 5
    mid  : toplam 6-8
    high : toplam >= 9
    """
    total = dice[0] + dice[1]
    if total <= 5:
        return "low"
    elif total <= 8:
        return "mid"
    return "high"
