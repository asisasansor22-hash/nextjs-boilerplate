"""CS (minyon skoru) hesapları."""

from __future__ import annotations

from bisect import bisect_right

# Bir dakika sınırındaki değere güvenmek için en yakın önceki örneğin azami yaşı (sn).
MAX_SAMPLE_AGE = 20


def cs_per_minute(cs: int, game_time: float) -> float:
    return cs / (game_time / 60) if game_time >= 1 else 0.0


class CsTracker:
    """Maç boyunca (süre, cs) örneklerini tutar, dakika bazında kazanımı çıkarır."""

    def __init__(self, samples: list[tuple[float, int]] | None = None):
        self._times: list[float] = []
        self._cs: list[int] = []
        for t, cs in samples or []:
            self.add(t, cs)

    def add(self, game_time: float, cs: int) -> None:
        if self._times and game_time <= self._times[-1]:
            return
        self._times.append(game_time)
        self._cs.append(cs)

    def _at(self, t: float) -> int | None:
        if t <= 0:
            return 0
        i = bisect_right(self._times, t) - 1
        if i < 0 or t - self._times[i] > MAX_SAMPLE_AGE:
            return None
        return self._cs[i]

    def per_minute(self) -> list[int | None]:
        """Tamamlanan her dakikada kazanılan CS. Ölçülmemiş dakika None olur, tahmin edilmez."""
        if not self._times:
            return []
        result: list[int | None] = []
        for minute in range(int(self._times[-1] // 60)):
            start, end = self._at(minute * 60), self._at((minute + 1) * 60)
            result.append(None if start is None or end is None else max(0, end - start))
        return result


def farm_feedback(cs: int, game_time: float, target: float) -> str:
    """Hedef CS/dk değerine göre kısa durum metni. İlk minyonlar geç geldiği için 3 dk beklenir."""
    if game_time < 180:
        return "Değerlendirme için 3. dakika bekleniyor."
    rate = cs_per_minute(cs, game_time)
    gap = round(target * game_time / 60 - cs)
    if gap <= 0:
        return f"Hedefin üzerindesin ({rate:.1f} / {target:.1f} CS/dk)."
    return f"Hedefin {gap} CS gerisindesin ({rate:.1f} / {target:.1f} CS/dk)."
