"""Riot Live Client Data API istemcisi (yalnızca bu bilgisayardaki 127.0.0.1:2999)."""

from __future__ import annotations

import logging
import re
import threading
import warnings
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

import requests
from PySide6.QtCore import QThread, Signal
from urllib3.exceptions import InsecureRequestWarning

import config

log = logging.getLogger(__name__)


class GameNotRunning(Exception):
    """Oyun açık değil."""


class GameLoading(Exception):
    """API yanıt veriyor ama maç verisi henüz hazır değil."""


@dataclass(frozen=True)
class Player:
    name: str
    aliases: tuple[str, ...]
    champion_name: str
    champion_key: str  # Data Dragon kimliğine çevrilecek ham ad, örn. "MonkeyKing"
    team: str
    position: str
    level: int
    kills: int
    deaths: int
    assists: int
    cs: int
    ward_score: float
    items: tuple[int, ...]
    spells: tuple[str, ...]  # sihirdar büyüsü kimlikleri, örn. "SummonerFlash"
    is_dead: bool
    respawn_timer: float


@dataclass(frozen=True)
class Snapshot:
    game_time: float
    mode: str
    map_number: int
    me: Player
    allies: tuple[Player, ...]
    enemies: tuple[Player, ...]
    gold: float
    ability_haste: float
    attack_damage: float
    ability_levels: dict[str, int]
    events: tuple[dict[str, Any], ...] = field(default=())
    result: str = ""  # "Win" / "Lose" / ""


def _num(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _aliases(raw: dict[str, Any]) -> tuple[str, ...]:
    names = (raw.get("riotId"), raw.get("summonerName"), raw.get("riotIdGameName"))
    return tuple(dict.fromkeys(str(n) for n in names if n))


def _spell_ids(raw: dict[str, Any]) -> tuple[str, ...]:
    """rawDisplayName: "GeneratedTip_SummonerSpell_SummonerFlash_DisplayName" """
    spells = _dict(raw.get("summonerSpells"))
    found = []
    for key in ("summonerSpellOne", "summonerSpellTwo"):
        spell = _dict(spells.get(key))
        match = re.search(r"SummonerSpell_(.+?)_(?:DisplayName|Description)",
                          str(spell.get("rawDisplayName") or ""))
        name = match[1] if match else str(spell.get("displayName") or "")
        if name:
            found.append(name)
    return tuple(found)


def _parse_player(raw: dict[str, Any]) -> Player:
    scores = _dict(raw.get("scores"))
    aliases = _aliases(raw)
    champion = str(raw.get("championName") or "?")
    raw_champion = str(raw.get("rawChampionName") or "")
    position = str(raw.get("position") or "").upper()
    return Player(
        name=str(raw.get("riotIdGameName") or (aliases[0] if aliases else "?")),
        aliases=aliases,
        champion_name=champion,
        champion_key=raw_champion.rsplit("_", 1)[-1] or champion,
        team=str(raw.get("team") or ""),
        position=position if position in config.ROLES else "",
        level=int(_num(raw.get("level"))),
        kills=int(_num(scores.get("kills"))),
        deaths=int(_num(scores.get("deaths"))),
        assists=int(_num(scores.get("assists"))),
        cs=int(_num(scores.get("creepScore"))),
        ward_score=_num(scores.get("wardScore")),
        items=tuple(int(_num(_dict(i).get("itemID"))) for i in raw.get("items") or []),
        spells=_spell_ids(raw),
        is_dead=bool(raw.get("isDead")),
        respawn_timer=_num(raw.get("respawnTimer")),
    )


def parse_snapshot(payload: Any) -> Snapshot:
    """allgamedata yanıtını doğrular. Oynayan oyuncu bulunamazsa GameLoading fırlatır."""
    payload = _dict(payload)
    active = _dict(payload.get("activePlayer"))
    raw_players = [p for p in payload.get("allPlayers") or [] if isinstance(p, dict)]
    game = _dict(payload.get("gameData"))
    active_names = _aliases(active)
    if not active_names or not raw_players:
        raise GameLoading("Maç verisi henüz hazır değil (ya da izleyici modu)")

    players = [_parse_player(p) for p in raw_players]
    # Önce tam Riot ID, sonra diğer adlar: oyun adı iki oyuncuda aynı olabilir.
    me = next((p for name in active_names for p in players if name in p.aliases), None)
    if me is None:
        raise GameLoading("Aktif oyuncu listede bulunamadı")

    abilities = _dict(active.get("abilities"))
    events = tuple(
        e for e in _dict(payload.get("events")).get("Events") or [] if isinstance(e, dict)
    )
    result = next((str(e.get("Result", "")) for e in events if e.get("EventName") == "GameEnd"), "")
    return Snapshot(
        game_time=_num(game.get("gameTime")),
        mode=str(game.get("gameMode") or ""),
        map_number=int(_num(game.get("mapNumber"), 11)),
        me=me,
        allies=tuple(p for p in players if p is not me and p.team == me.team),
        enemies=tuple(p for p in players if p.team != me.team),
        gold=_num(active.get("currentGold")),
        ability_haste=_num(_dict(active.get("championStats")).get("abilityHaste")),
        attack_damage=_num(_dict(active.get("championStats")).get("attackDamage")),
        ability_levels={k: int(_num(_dict(abilities.get(k)).get("abilityLevel"))) for k in "QWER"},
        events=events,
        result=result,
    )


class LiveClient:
    def __init__(self, base_url: str = config.LIVE_API_BASE):
        self._url = f"{base_url}/allgamedata"
        self._session = requests.Session()
        self._session.trust_env = False  # yerel istek sistem vekil sunucusuna gitmesin

    def fetch(self) -> Any:
        try:
            with warnings.catch_warnings():
                # Oyun istemcisi kendinden imzalı sertifika kullanır. Doğrulama yalnızca
                # bu yerel (127.0.0.1) adres için kapalıdır; Data Dragon'da açıktır.
                warnings.simplefilter("ignore", InsecureRequestWarning)
                response = self._session.get(self._url, timeout=(1, 3), verify=False)
        except requests.RequestException as exc:
            raise GameNotRunning(str(exc)) from exc
        if response.status_code != 200:
            raise GameLoading(f"HTTP {response.status_code}")
        try:
            return response.json()
        except ValueError as exc:
            raise GameLoading("Geçersiz JSON") from exc


class LiveWorker(QThread):
    """API'yi arka planda yoklar; arayüz hiçbir zaman ağ beklemez."""

    snapshot = Signal(object)
    status = Signal(str)  # "idle" | "loading" | "error"

    def __init__(self, fetch: Callable[[], Any] | None = None, parent=None):
        super().__init__(parent)
        self._fetch = fetch or LiveClient().fetch
        self._stop = threading.Event()

    def run(self) -> None:
        while not self._stop.is_set():
            delay = config.POLL_IDLE_SECONDS
            try:
                self.snapshot.emit(parse_snapshot(self._fetch()))
                delay = config.POLL_IN_GAME_SECONDS
            except GameNotRunning:
                self.status.emit("idle")
            except GameLoading:
                self.status.emit("loading")
            except Exception:  # beklenmedik API değişikliği uygulamayı düşürmemeli
                log.exception("Canlı veri işlenemedi")
                self.status.emit("error")
            self._stop.wait(delay)

    def stop(self) -> None:
        self._stop.set()
        self.wait(5000)
