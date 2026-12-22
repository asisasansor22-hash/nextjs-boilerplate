"""Kural tabanlı build ve rün önerisi.

Eşya statları her sürümde Data Dragon'dan yeniden okunur; sıralama arketip ağırlıkları ve
rakip kompozisyonuyla hesaplanır. Çıktı TAHMİNDİR, istatistiksel kazanma oranı değildir.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass, field

from services import knowledge as kb
from services.champion_data import Champion, GameData, Item, Rune, RuneTree

MIN_COMPLETE_ITEM_GOLD = 2000
ARMOR_THREAT = 0.65  # rakip hasarının bu orandan fazlası tek türdeyse "ağırlıklı" sayılır


def damage_type(champion: Champion) -> str:
    """'ad' | 'ap' | 'mixed'"""
    if champion.id in kb.DAMAGE_OVERRIDES:
        return kb.DAMAGE_OVERRIDES[champion.id]
    attack, magic = champion.info.get("attack", 0), champion.info.get("magic", 0)
    if attack == magic:
        return "ap" if "Mage" in champion.tags else "ad"
    return "ap" if magic > attack else "ad"


def archetype(champion: Champion, role: str = "") -> str:
    if champion.id in kb.ARCHETYPE_OVERRIDES:
        return kb.ARCHETYPE_OVERRIDES[champion.id]
    tag = champion.tags[0] if champion.tags else "Fighter"
    ap = damage_type(champion) == "ap"
    if tag == "Marksman":
        return "marksman_crit"
    if tag == "Assassin":
        return "ap_assassin" if ap else "ad_assassin"
    if tag == "Mage":
        return "ap_mage"
    if tag == "Tank":
        return "tank"
    if tag == "Support":
        return "enchanter" if role == "UTILITY" else ("ap_mage" if ap else "tank")
    return "ap_battlemage" if ap else "ad_fighter"


@dataclass(frozen=True)
class TeamProfile:
    ad_share: float
    ap_share: float
    tanks: tuple[str, ...]
    healers: tuple[str, ...]
    shielders: tuple[str, ...]
    hard_cc: tuple[str, ...]
    burst: tuple[str, ...]
    poke: tuple[str, ...]
    magic_burst: bool
    size: int


def profile_team(champions: Iterable[Champion]) -> TeamProfile:
    team = list(champions)
    ad = ap = 0.0
    for champ in team:
        weight = 0.5 if archetype(champ) in ("tank", "enchanter") else 1.0
        kind = damage_type(champ)
        ad += weight * {"ad": 1, "mixed": 0.5, "ap": 0}[kind]
        ap += weight * {"ap": 1, "mixed": 0.5, "ad": 0}[kind]
    total = ad + ap or 1.0

    def names(ids: frozenset[str]) -> tuple[str, ...]:
        return tuple(c.name for c in team if c.id in ids)

    return TeamProfile(
        ad / total, ap / total, tuple(c.name for c in team if archetype(c) == "tank"),
        names(kb.HEALERS), names(kb.SHIELDERS), names(kb.HARD_CC), names(kb.BURST), names(kb.POKE),
        any(c.id in kb.BURST and damage_type(c) != "ad" for c in team), len(team),
    )


@dataclass(frozen=True)
class Advice:
    kind: str  # "saldırı" | "savunma"
    title: str
    reason: str
    items: tuple[Item, ...]


@dataclass(frozen=True)
class RunePage:
    primary: RuneTree
    keystone: Rune
    primary_runes: tuple[Rune, ...]
    secondary: RuneTree
    secondary_runes: tuple[Rune, ...]
    notes: tuple[str, ...]


@dataclass(frozen=True)
class Build:
    archetype: str
    starter: Item | None
    boots: Item | None
    boots_reason: str
    core: tuple[Item, ...]
    later: tuple[Item, ...]
    situational: tuple[Advice, ...] = field(default=())
    runes: RunePage | None = None


def suits(item: Item, arche: str, champion: Champion) -> bool:
    """Eşyanın hasar türü ve statları arketiple bağdaşıyor mu?"""
    has = item.stats.keys().__contains__
    if arche.startswith("ap_"):
        return has("ap") and not has("ad")
    if arche == "enchanter":
        return not has("ad") and (has("ap") or has("hsp") or (has("hp") and item.gold <= 2400))
    if arche == "tank":
        return not (has("ad") or has("ap") or has("crit") or has("as"))
    if arche == "marksman_crit" and has("ap") and not has("ad"):
        return False
    if arche.startswith("marksman_"):
        attacker = any(map(has, ("crit", "as", "lifesteal", "arpen")))
        # Tek seferlik savunma eşyaları: Koruyucu Melek, Maw, Edge of Night.
        return attacker or item.id in (3026, 3156, 3814) or (not champion.is_ranged and has("ad"))
    if has("ap") or has("crit"):
        return False
    return has("ad") or (arche == "ad_fighter" and has("hp"))


class BuildService:
    def __init__(self, data: GameData):
        self.data = data

    # --- eşyalar -----------------------------------------------------------
    def _completed_items(self, map_number: int) -> list[Item]:
        unique: dict[str, Item] = {}
        for item in sorted(self.data.items.values(), key=lambda i: i.id):
            # 10000 üstü kimlikler Arena vb. modların kopyalarıdır.
            if (item.id < 10000 and item.buyable and map_number in item.maps
                    and item.gold >= MIN_COMPLETE_ITEM_GOLD and item.builds_from
                    and not item.builds_into and "boots" not in item.flags
                    and "consumable" not in item.flags):
                unique.setdefault(item.english_name, item)
        return list(unique.values())

    def score(self, item: Item, arche: str, champion: Champion, enemy: TeamProfile) -> float:
        weights = kb.STAT_WEIGHTS[arche]
        value = 0.0
        for stat, amount in item.stats.items():
            weight = weights.get(stat, 0.0)
            if stat in ("mana", "manaregen") and not champion.uses_mana:
                weight = 0.0
            if enemy.size >= 3 and arche in ("tank", "ad_fighter"):
                if stat == "armor":
                    weight *= 0.5 + enemy.ad_share
                elif stat == "mr":
                    weight *= 0.5 + enemy.ap_share
            if stat in ("arpen", "mpenpct") and len(enemy.tanks) >= 2:
                weight *= 1.5
            value += weight * amount * kb.STAT_GOLD.get(stat, 0)
        score = value / item.gold
        signature = kb.SIGNATURE_ITEMS[arche]
        if item.id in signature:
            score += 0.7 - 0.06 * signature.index(item.id)
        if champion.is_ranged and item.components & {3077}:
            score -= 0.4  # Tiamat ailesi menzillilerde zayıf çalışır
        return score

    @staticmethod
    def _conflicts(item: Item, chosen: Iterable[Item]) -> bool:
        for other in chosen:
            if item.components & other.components & kb.EXCLUSIVE_COMPONENTS:
                return True
            if any(item.id in group and other.id in group for group in kb.EXCLUSIVE_ITEMS):
                return True
        return False

    def _boots(self, arche: str, enemy: TeamProfile) -> tuple[Item | None, str]:
        default, armor, mres = kb.BOOTS[arche]
        choice, reason = default, "Arketip için standart tercih"
        if enemy.size >= 3:
            if enemy.ap_share >= ARMOR_THREAT or len(enemy.hard_cc) >= 3:
                choice, reason = mres, "Rakipte büyü hasarı / kitle kontrolü fazla"
            elif enemy.ad_share >= ARMOR_THREAT and armor != default:
                choice, reason = armor, "Rakip hasarı çoğunlukla fiziksel"
            if choice == default:
                reason = "Arketip için standart tercih"
        return self.data.items.get(choice), reason

    def situational(
        self, champion: Champion, arche: str, enemy: TeamProfile, map_number: int = 11
    ) -> tuple[Advice, ...]:
        items = [i for i in self._completed_items(map_number) if suits(i, arche, champion)]

        def best(test: Callable[[Item], bool], count: int = 3) -> tuple[Item, ...]:
            ranked = sorted(
                (i for i in items if test(i)),
                key=lambda i: self.score(i, arche, champion, enemy), reverse=True,
            )
            # Arketiple hiç ilgisi olmayan eşya önerilmez.
            return tuple(i for i in ranked if self.score(i, arche, champion, enemy) > 0.3)[:count]

        def stat(name: str, amount: float) -> Callable[[Item], bool]:
            return lambda item: item.stats.get(name, 0) >= amount

        advice: list[Advice] = []

        def add(kind: str, title: str, reason: str, found: tuple[Item, ...]) -> None:
            if found:
                advice.append(Advice(kind, title, reason, found))

        is_ap = arche.startswith("ap_") or arche == "enchanter"
        if enemy.healers:
            add("saldırı", "İyileşme azaltma", "Can yenileyen: " + ", ".join(enemy.healers),
                best(lambda i: "antiheal" in i.flags))
        if enemy.tanks and arche not in ("tank", "enchanter"):
            add("saldırı", "Direnç delme", "Dayanıklı rakip: " + ", ".join(enemy.tanks),
                best(stat("mpenpct", 1) if is_ap else stat("arpen", 1)))
        if len(enemy.shielders) >= 2 and not is_ap:
            add("saldırı", "Kalkan kırma", "Kalkan veren: " + ", ".join(enemy.shielders),
                best(lambda i: "antishield" in i.flags))
        if enemy.ad_share >= 0.55:
            add("savunma", "Zırh", f"Rakip hasarının tahminî %{enemy.ad_share * 100:.0f}'i fiziksel",
                best(stat("armor", 20)))
        if enemy.ap_share >= 0.45:
            add("savunma", "Büyü direnci", f"Rakip hasarının tahminî %{enemy.ap_share * 100:.0f}'i büyü",
                best(stat("mr", 25)))
        if len(enemy.hard_cc) >= 2:
            add("savunma", "Kitle kontrolüne karşı", "Güçlü CC: " + ", ".join(enemy.hard_cc),
                best(lambda i: bool({"cleanse", "spellshield"} & i.flags) or "tenacity" in i.stats))
        if enemy.burst and arche != "tank":
            add("savunma", "Ani hasara karşı", "Patlama hasarı: " + ", ".join(enemy.burst),
                best(lambda i: "stasis" in i.flags or (
                    i.id in kb.EXCLUSIVE_ITEMS[0] and (i.id != 3156 or enemy.magic_burst))))
        return tuple(advice)

    # --- rünler ------------------------------------------------------------
    def runes(
        self, champion: Champion, arche: str, role: str, enemy: TeamProfile
    ) -> RunePage | None:
        primary_key, keystones, rows, secondary_key, secondary = kb.RUNE_PAGES[arche]
        primary, second = self.data.runes.get(primary_key), self.data.runes.get(secondary_key)
        if not primary or not second or len(primary.slots) < 4:
            return None
        notes: list[str] = []
        if arche == "tank" and role in ("UTILITY", "JUNGLE"):
            keystones = f"{kb.ENGAGE_KEYSTONES} {keystones}"

        def pick(slot: tuple[Rune, ...], wanted: str) -> Rune:
            by_key = {r.key: r for r in slot}
            return next((by_key[k] for k in wanted.split() if k in by_key), slot[0])

        wanted_rows = list(rows)
        if primary_key == "Precision" and len(enemy.tanks) >= 2:
            wanted_rows[2] = f"CutDown {wanted_rows[2]}"
            notes.append("Rakipte birden çok tank var: yüksek canlı hedefe hasar rünü öne alındı.")
        wanted_secondary = secondary.split()
        if secondary_key == "Resolve":
            if enemy.burst:
                wanted_secondary[0] = "BonePlating"
                notes.append("Rakipte ani hasar tehdidi var: ikincil ağaçta koruyucu rün öne alındı.")
            elif enemy.poke:
                wanted_secondary[0] = "SecondWind"
                notes.append("Rakip uzaktan dürtüyor: ikincil ağaçta yenilenme rünü öne alındı.")
        secondary_runes = tuple(
            rune for key in wanted_secondary
            for slot in second.slots[1:] for rune in slot if rune.key == key
        )
        return RunePage(
            primary, pick(primary.slots[0], keystones),
            tuple(pick(slot, wanted) for slot, wanted in zip(primary.slots[1:], wanted_rows)),
            second, secondary_runes, tuple(notes),
        )

    # --- hepsi ---------------------------------------------------------------
    def recommend(
        self, champion: Champion, role: str = "", enemies: Iterable[Champion] = (),
        map_number: int = 11,
    ) -> Build:
        arche = archetype(champion, role)
        enemy = profile_team(enemies)
        ranked = sorted(
            (i for i in self._completed_items(map_number) if suits(i, arche, champion)),
            key=lambda i: self.score(i, arche, champion, enemy), reverse=True,
        )
        chosen: list[Item] = []
        for item in ranked:
            if len(chosen) == 5:
                break
            if not self._conflicts(item, chosen):
                chosen.append(item)
        boots, boots_reason = self._boots(arche, enemy)
        starter_id = kb.SUPPORT_STARTER if role == "UTILITY" else kb.STARTERS[arche]
        # Ormancının başlangıcı evcil hayvandır; üçü de eşdeğer olduğundan önerilmez.
        starter = None if role == "JUNGLE" else self.data.items.get(starter_id)
        return Build(
            arche, starter, boots, boots_reason, tuple(chosen[:3]), tuple(chosen[3:]),
            self.situational(champion, arche, enemy, map_number),
            self.runes(champion, arche, role, enemy),
        )
