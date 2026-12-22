"""Data Dragon: şampiyon, eşya, rün ve görsel verisi. Diskte sürüm bazında önbelleklenir."""

from __future__ import annotations

import html
import json
import logging
import os
import re
import shutil
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import requests

import config

log = logging.getLogger(__name__)

_VERSION_RE = re.compile(r"^\d+(\.\d+)+$")
_NAME_RE = re.compile(r"^[A-Za-z0-9_.+%-]+(/[A-Za-z0-9_.+%-]+)*$")


class DataUnavailable(Exception):
    """Ne ağdan ne de önbellekten veri alınabildi."""


@dataclass(frozen=True)
class Champion:
    id: str
    key: int
    name: str
    tags: tuple[str, ...]
    info: dict[str, float]
    stats: dict[str, float]
    uses_mana: bool

    @property
    def is_ranged(self) -> bool:
        return self.stats.get("attackrange", 0) >= 300


@dataclass(frozen=True)
class Item:
    id: int
    name: str
    english_name: str
    gold: int
    stats: dict[str, float]
    flags: frozenset[str]
    components: frozenset[int]  # tüm alt bileşenler (özyinelemeli)
    builds_from: tuple[int, ...]
    builds_into: tuple[int, ...]
    maps: frozenset[int]
    buyable: bool
    plain_text: str


@dataclass(frozen=True)
class Rune:
    id: int
    key: str
    name: str
    icon: str


@dataclass(frozen=True)
class RuneTree:
    id: int
    key: str
    name: str
    icon: str
    slots: tuple[tuple[Rune, ...], ...]  # 0 = ana rünler


@dataclass(frozen=True)
class Spell:
    slot: str
    name: str
    cooldowns: tuple[float, ...]
    image: str

    def cooldown_at(self, level: int) -> float:
        if not self.cooldowns:
            return 0.0
        return self.cooldowns[min(max(level, 1), len(self.cooldowns)) - 1]


@dataclass(frozen=True)
class SummonerSpell:
    id: str
    name: str
    cooldown: float
    image: str


@dataclass(frozen=True)
class ChampionDetail:
    champion_id: str
    spells: tuple[Spell, ...]
    ally_tips: tuple[str, ...]
    enemy_tips: tuple[str, ...]


@dataclass
class GameData:
    version: str
    champions: dict[str, Champion]
    items: dict[int, Item]
    runes: dict[str, RuneTree]
    spells: dict[str, SummonerSpell] = field(default_factory=dict)
    from_cache: bool = False
    _lookup: dict[str, str] = field(default_factory=dict, repr=False)

    def __post_init__(self) -> None:
        for champ in self.champions.values():
            self._lookup[champ.id.casefold()] = champ.id
            self._lookup.setdefault(champ.name.casefold(), champ.id)

    def find_spell(self, name: str) -> SummonerSpell | None:
        """Kimlikle ya da görünen adla arar (ör. yükseltilmiş Çarp kimlikleri değişebilir)."""
        if name in self.spells:
            return self.spells[name]
        folded = name.casefold()
        return next((s for s in self.spells.values() if s.name.casefold() == folded), None)

    def find_champion(self, *names: str) -> Champion | None:
        for name in names:
            found = self._lookup.get(name.casefold())
            if found:
                return self.champions[found]
        return None


# --- eşya açıklaması ayrıştırma ----------------------------------------------

_STAT_NAMES = {
    "attack damage": "ad", "ability power": "ap", "health": "hp", "armor": "armor",
    "magic resist": "mr", "attack speed": "as", "critical strike chance": "crit",
    "critical strike damage": "critdmg", "ability haste": "haste", "lethality": "lethality",
    "armor penetration": "arpen", "life steal": "lifesteal", "omnivamp": "omnivamp",
    "mana": "mana", "base mana regen": "manaregen", "base health regen": "hpregen",
    "heal and shield power": "hsp", "tenacity": "tenacity",
}
_FALLBACK_STATS = {
    "FlatPhysicalDamageMod": ("ad", 1), "FlatMagicDamageMod": ("ap", 1), "FlatHPPoolMod": ("hp", 1),
    "FlatArmorMod": ("armor", 1), "FlatSpellBlockMod": ("mr", 1),
    "PercentAttackSpeedMod": ("as", 100), "FlatCritChanceMod": ("crit", 100),
    "PercentLifeStealMod": ("lifesteal", 100), "FlatMPPoolMod": ("mana", 1),
}


def _strip_tags(text: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", text))).strip()


def parse_item_stats(description: str, raw_stats: dict[str, float]) -> dict[str, float]:
    """İngilizce açıklamanın <stats> bölümünü okur; yoksa `stats` alanına döner."""
    result: dict[str, float] = {}
    block = re.search(r"<stats>(.*?)</stats>", description, re.S | re.I)
    for line in re.split(r"<br\s*/?>", block[1]) if block else []:
        match = re.match(r"\+?([\d.]+)\s*(%?)\s*(.+)", _strip_tags(line))
        if not match:
            continue
        name = match[3].strip().lower()
        if name in ("magic penetration", "move speed", "movement speed"):
            base = "mpen" if name.startswith("magic") else "ms"
            result[base + ("pct" if match[2] else "")] = float(match[1])
        elif name in _STAT_NAMES:
            result[_STAT_NAMES[name]] = float(match[1])
    if not result:
        for key, value in raw_stats.items():
            if key in _FALLBACK_STATS:
                stat, scale = _FALLBACK_STATS[key]
                result[stat] = float(value) * scale
    return result


def _item_flags(description: str, tags: list[str]) -> frozenset[str]:
    text = _strip_tags(description).lower()
    flags = {tag.lower() for tag in tags}
    checks = {
        "antiheal": r"\bwounds\b",
        "antishield": r"shield reaver|reduces? (the )?(target'?s? )?shields?",
        "cleanse": r"removes? (all )?(crowd control|stuns)|quicksilver",
        "spellshield": r"spell shield",
        "stasis": r"stasis",
    }
    flags.update(flag for flag, pattern in checks.items() if re.search(pattern, text))
    return frozenset(flags)


def parse_items(display: dict[str, Any], english: dict[str, Any]) -> dict[int, Item]:
    raw_items: dict[str, Any] = english["data"]

    def components(item_id: str, seen: frozenset[str] = frozenset()) -> set[int]:
        found: set[int] = set()
        for child in raw_items.get(item_id, {}).get("from", []):
            if child not in seen:
                found.add(int(child))
                found |= components(child, seen | {child})
        return found

    items: dict[int, Item] = {}
    for item_id, raw in raw_items.items():
        shown = display["data"].get(item_id, raw)
        gold = raw.get("gold", {})
        description = raw.get("description", "")
        items[int(item_id)] = Item(
            id=int(item_id),
            name=_strip_tags(shown.get("name") or raw.get("name", "?")),
            english_name=_strip_tags(raw.get("name", "?")),
            gold=int(gold.get("total", 0)),
            stats=parse_item_stats(description, raw.get("stats", {})),
            flags=_item_flags(description, raw.get("tags", [])),
            components=frozenset(components(item_id)),
            builds_from=tuple(int(i) for i in raw.get("from", [])),
            builds_into=tuple(int(i) for i in raw.get("into", [])),
            maps=frozenset(int(m) for m, ok in raw.get("maps", {}).items() if ok),
            buyable=bool(gold.get("purchasable")) and raw.get("inStore", True)
            and not raw.get("requiredChampion") and not raw.get("requiredAlly"),
            plain_text=_strip_tags(shown.get("plaintext", "")),
        )
    return items


def parse_champions(display: dict[str, Any], english: dict[str, Any]) -> dict[str, Champion]:
    champions = {}
    for champ_id, raw in english["data"].items():
        champions[champ_id] = Champion(
            id=champ_id, key=int(raw["key"]),
            name=display["data"].get(champ_id, raw)["name"],
            tags=tuple(raw.get("tags", [])), info=raw.get("info", {}), stats=raw.get("stats", {}),
            uses_mana=raw.get("partype", "") == "Mana",
        )
    return champions


def parse_runes(raw_trees: list[dict[str, Any]]) -> dict[str, RuneTree]:
    return {
        t["key"]: RuneTree(
            t["id"], t["key"], t["name"], t["icon"],
            tuple(
                tuple(Rune(r["id"], r["key"], r["name"], r["icon"]) for r in slot["runes"])
                for slot in t["slots"]
            ),
        )
        for t in raw_trees
    }


def parse_spells(raw: dict[str, Any]) -> dict[str, SummonerSpell]:
    return {
        key: SummonerSpell(key, s["name"], float((s.get("cooldown") or [0])[0]), s["image"]["full"])
        for key, s in raw["data"].items()
    }


def parse_detail(raw: dict[str, Any], champion_id: str) -> ChampionDetail:
    data = raw["data"][champion_id]
    return ChampionDetail(
        champion_id,
        tuple(
            Spell(slot, s["name"], tuple(float(c) for c in s.get("cooldown", [])), s["image"]["full"])
            for slot, s in zip("QWER", data.get("spells", []))
        ),
        tuple(_strip_tags(t) for t in data.get("allytips", []) if t),
        tuple(_strip_tags(t) for t in data.get("enemytips", []) if t),
    )


# --- indirme ve önbellek --------------------------------------------------------


class DataDragon:
    def __init__(self, cache_dir: Path, base_url: str = config.DDRAGON_BASE):
        self._cache = cache_dir
        self._base = base_url
        self._cache.mkdir(parents=True, exist_ok=True)

    def _download(self, path: str) -> bytes:
        # Görseller birden çok iş parçacığından istenir; Session paylaşılmıyor.
        response = requests.get(f"{self._base}/{path}", timeout=config.HTTP_TIMEOUT)
        response.raise_for_status()
        return response.content

    def _cached(self, path: str, validate_json: bool = False) -> Path:
        if not _NAME_RE.match(path) or ".." in path:
            raise ValueError(f"Geçersiz yol: {path}")
        target = self._cache / path
        if target.exists():
            return target
        content = self._download(path)
        if validate_json:
            json.loads(content)
        target.parent.mkdir(parents=True, exist_ok=True)
        # Yarım kalmış dosya bırakmamak için geçici dosyadan taşınır.
        fd, tmp = tempfile.mkstemp(dir=target.parent)
        with os.fdopen(fd, "wb") as handle:
            handle.write(content)
        os.replace(tmp, target)
        return target

    def _json(self, version: str, locale: str, name: str) -> Any:
        path = self._cached(f"cdn/{version}/data/{locale}/{name}.json", validate_json=True)
        return json.loads(path.read_text("utf-8"))

    def _load(self, version: str) -> GameData:
        display, logic = config.DISPLAY_LOCALE, config.LOGIC_LOCALE
        return GameData(
            version,
            parse_champions(self._json(version, display, "champion"),
                            self._json(version, logic, "champion")),
            parse_items(self._json(version, display, "item"), self._json(version, logic, "item")),
            parse_runes(self._json(version, display, "runesReforged")),
            parse_spells(self._json(version, display, "summoner")),
        )

    def _cached_versions(self) -> list[str]:
        root = self._cache / "cdn"
        names = [p.name for p in root.iterdir() if _VERSION_RE.match(p.name)] if root.exists() else []
        return sorted(names, key=lambda v: [int(n) for n in v.split(".")], reverse=True)

    def sync(self) -> GameData:
        """Güncel sürümü yükler; ağ yoksa diskteki en yeni sürüme döner."""
        try:
            version = str(json.loads(self._download("api/versions.json"))[0])
            if not _VERSION_RE.match(version):
                raise ValueError(f"Beklenmeyen sürüm: {version}")
            data = self._load(version)
        except Exception as exc:
            log.warning("Data Dragon güncellenemedi: %s", exc)
            for cached in self._cached_versions():
                try:
                    data = self._load(cached)
                except Exception:
                    continue
                data.from_cache = True
                return data
            raise DataUnavailable(str(exc)) from exc
        for old in self._cached_versions():
            if old != version:
                shutil.rmtree(self._cache / "cdn" / old, ignore_errors=True)
        return data

    def champion_detail(self, version: str, champion_id: str) -> ChampionDetail:
        raw = self._json(version, config.DISPLAY_LOCALE, f"champion/{champion_id}")
        return parse_detail(raw, champion_id)

    def image(self, version: str, kind: str, name: str) -> Path:
        """kind: champion | item | spell | rune (rün görselleri sürümden bağımsızdır)."""
        path = f"cdn/img/{name}" if kind == "rune" else f"cdn/{version}/img/{kind}/{name}"
        return self._cached(path)
