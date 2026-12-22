"""Oyuncunun KENDİ yetenekleri için elle başlatılan sayaç.

Rakip yetenek/ulti takibi Riot kurallarına aykırı olduğundan bilinçli olarak yoktur.
"""

from __future__ import annotations

import time
from collections.abc import Callable

READY_FLASH_SECONDS = 2.5


def effective_cooldown(base: float, ability_haste: float) -> float:
    return base * 100 / (100 + max(0.0, ability_haste))


class CooldownTimer:
    def __init__(self, clock: Callable[[], float] = time.monotonic):
        self._clock = clock
        self._end: float | None = None
        self.duration = 0.0

    def start(self, duration: float) -> None:
        if duration > 0:
            self.duration = duration
            self._end = self._clock() + duration

    def reset(self) -> None:
        self._end = None

    @property
    def remaining(self) -> float:
        return 0.0 if self._end is None else max(0.0, self._end - self._clock())

    @property
    def running(self) -> bool:
        return self.remaining > 0

    @property
    def fraction(self) -> float:
        """Kalan sürenin oranı: 1 = yeni başladı, 0 = hazır."""
        return self.remaining / self.duration if self.duration else 0.0

    @property
    def just_ready(self) -> bool:
        """Süre yeni dolduysa True (görsel uyarı için)."""
        return self._end is not None and 0 <= self._clock() - self._end < READY_FLASH_SECONDS

    @property
    def active(self) -> bool:
        """Yeniden çizim gerekiyor mu?"""
        return self.running or self.just_ready
