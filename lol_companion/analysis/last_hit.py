"""Son vuruş antrenörünün simülasyonu. Oyundan tamamen bağımsızdır; değerler yaklaşıktır."""

from __future__ import annotations

import random
from dataclasses import dataclass, field

WAVES = 5
ATTACK_COOLDOWN = 0.7
# tür -> (azami can, dalga başına adet)
MINION_TYPES = {"yakın": (477, 3), "büyücü": (296, 3)}


@dataclass(frozen=True)
class Level:
    name: str
    marked_waves: int  # kaç dalgada "vurulabilir" işareti görünür
    speed: float


LEVELS = (Level("Kolay", WAVES, 1.0), Level("Orta", 2, 1.2), Level("Zor", 0, 1.5))


@dataclass
class Minion:
    kind: str
    max_hp: float
    hp: float
    next_hit: float
    killable_for: float = 0.0
    state: str = "canlı"  # "canlı" | "alındı" | "kaçtı"


@dataclass
class LastHitGame:
    level: Level
    attack_damage: float
    rng: random.Random = field(default_factory=random.Random)
    wave: int = 0
    hits: int = 0
    missed: int = 0
    early: int = 0
    cooldown: float = 0.0
    reactions: list[float] = field(default_factory=list)
    minions: list[Minion] = field(default_factory=list)

    def __post_init__(self) -> None:
        self._spawn()

    def _spawn(self) -> None:
        self.wave += 1
        self.minions = [
            Minion(kind, hp, hp * self.rng.uniform(0.5, 1.0), self.rng.uniform(0.2, 0.7))
            for kind, (hp, count) in MINION_TYPES.items() for _ in range(count)
        ]

    @property
    def finished(self) -> bool:
        return self.wave == WAVES and all(m.state != "canlı" for m in self.minions)

    @property
    def show_marks(self) -> bool:
        return self.wave <= self.level.marked_waves

    @property
    def accuracy(self) -> float:
        total = self.hits + self.missed
        return self.hits / total if total else 0.0

    @property
    def average_reaction(self) -> float | None:
        """Minyon vurulabilir olduktan sonra geçen ortalama süre."""
        return sum(self.reactions) / len(self.reactions) if self.reactions else None

    def killable(self, minion: Minion) -> bool:
        return minion.state == "canlı" and minion.hp <= self.attack_damage

    def advance(self, seconds: float) -> None:
        self.cooldown = max(0.0, self.cooldown - seconds)
        for minion in self.minions:
            if minion.state != "canlı":
                continue
            if self.killable(minion):
                minion.killable_for += seconds
            minion.next_hit -= seconds * self.level.speed
            if minion.next_hit <= 0:
                minion.next_hit += self.rng.uniform(0.4, 0.7)
                minion.hp -= self.rng.uniform(10, 22)
                if minion.hp <= 0:
                    minion.hp, minion.state = 0, "kaçtı"
                    self.missed += 1
        if self.wave < WAVES and all(m.state != "canlı" for m in self.minions):
            self._spawn()

    def attack(self, index: int) -> bool:
        """Düz vuruş. Son vuruş alındıysa True."""
        minion = self.minions[index]
        if self.cooldown > 0 or minion.state != "canlı":
            return False
        self.cooldown = ATTACK_COOLDOWN
        if self.killable(minion):
            minion.hp, minion.state = 0, "alındı"
            self.hits += 1
            self.reactions.append(minion.killable_for)
            return True
        minion.hp -= self.attack_damage
        self.early += 1
        return False
