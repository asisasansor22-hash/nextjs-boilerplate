"""Oyun açık değilken arayüzü denemek için YAPAY maç verisi (python main.py --demo)."""

from __future__ import annotations

import time
from typing import Any

_PLAYERS = [
    # ad, şampiyon, takım, pozisyon, seviye, k, d, a, cs, eşyalar
    ("Demo Oyuncu", "Ahri", "ORDER", "MIDDLE", 9, 4, 1, 3, 54, [1056, 3020, 6655]),
    ("Demo Üst", "Garen", "ORDER", "TOP", 9, 1, 2, 1, 58, [1054]),
    ("Demo Orman", "LeeSin", "ORDER", "JUNGLE", 8, 2, 2, 4, 44, []),
    ("Demo Alt", "Jinx", "ORDER", "BOTTOM", 8, 2, 1, 2, 64, [1055]),
    ("Demo Destek", "Thresh", "ORDER", "UTILITY", 7, 0, 2, 6, 9, []),
    ("Rakip Üst", "Aatrox", "CHAOS", "TOP", 9, 2, 1, 1, 61, [1054]),
    ("Rakip Orman", "Vi", "CHAOS", "JUNGLE", 8, 2, 2, 2, 41, []),
    ("Rakip Orta", "Zed", "CHAOS", "MIDDLE", 9, 2, 3, 0, 60, [1055]),
    ("Rakip Alt", "Vayne", "CHAOS", "BOTTOM", 8, 1, 2, 1, 57, [1055]),
    ("Rakip Destek", "Soraka", "CHAOS", "UTILITY", 7, 1, 1, 4, 6, []),
]


_SECOND_SPELL = {"TOP": "SummonerTeleport", "JUNGLE": "SummonerSmite", "MIDDLE": "SummonerDot",
                 "BOTTOM": "SummonerHeal", "UTILITY": "SummonerExhaust"}


def _spells(position: str) -> dict[str, Any]:
    names = ("SummonerFlash", _SECOND_SPELL[position])
    return {
        key: {"displayName": name, "rawDisplayName": f"GeneratedTip_SummonerSpell_{name}_DisplayName"}
        for key, name in zip(("summonerSpellOne", "summonerSpellTwo"), names)
    }


class DemoSource:
    """Canlı API ile aynı biçimde yanıt üretir; böylece aynı ayrıştırıcı çalışır."""

    START_AT = 8 * 60

    def __init__(self) -> None:
        self._t0 = time.monotonic()

    def fetch(self) -> dict[str, Any]:
        elapsed = time.monotonic() - self._t0
        players = []
        for name, champ, team, pos, level, k, d, a, cs, items in _PLAYERS:
            players.append({
                "riotId": f"{name}#DEMO", "riotIdGameName": name, "summonerName": f"{name}#DEMO",
                "championName": champ, "rawChampionName": f"game_character_displayname_{champ}",
                "team": team, "position": pos, "level": level, "isDead": False, "respawnTimer": 0,
                "summonerSpells": _spells(pos),
                "items": [{"itemID": i} for i in items],
                "scores": {"kills": k, "deaths": d, "assists": a, "wardScore": 8.0,
                           "creepScore": cs + int(elapsed / 60 * 7)},
            })
        return {
            "activePlayer": {
                "riotId": "Demo Oyuncu#DEMO", "currentGold": 850 + elapsed * 2,
                "championStats": {"abilityHaste": 20.0, "attackDamage": 77.0},
                "abilities": {"Q": {"abilityLevel": 5}, "W": {"abilityLevel": 1},
                              "E": {"abilityLevel": 2}, "R": {"abilityLevel": 1}},
            },
            "allPlayers": players,
            "events": {"Events": [
                {"EventName": "DragonKill", "KillerName": "Demo Orman"},
                {"EventName": "TurretKilled", "TurretKilled": "Turret_T2_L_03_A"},
            ]},
            "gameData": {"gameTime": self.START_AT + elapsed, "gameMode": "CLASSIC", "mapNumber": 11},
        }

    @classmethod
    def history(cls) -> list[tuple[float, int]]:
        """Grafiğin boş görünmemesi için demo öncesi yapay örnekler."""
        totals = [0, 0, 6, 13, 22, 29, 38, 45, 54]
        return [(m * 60.0, cs) for m, cs in enumerate(totals) if 0 < m * 60 <= cls.START_AT]
