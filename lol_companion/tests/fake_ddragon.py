"""Data Dragon ile aynı dosya biçiminde küçük, UYDURMA test verisi (gerçek oyun değerleri değildir)."""

import json
from pathlib import Path

VERSION = "99.1.1"


def _champ(cid, key, tags, attack, magic, rng):
    return {"id": cid, "key": str(key), "name": cid, "tags": tags, "partype": "Mana",
            "info": {"attack": attack, "magic": magic, "defense": 4}, "stats": {"attackrange": rng}}


CHAMPIONS = {c["id"]: c for c in [
    _champ("Ahri", 103, ["Mage", "Assassin"], 3, 8, 550), _champ("Zed", 238, ["Assassin"], 9, 1, 125),
    _champ("Jinx", 222, ["Marksman"], 9, 4, 525), _champ("Garen", 86, ["Fighter", "Tank"], 7, 1, 175),
    _champ("LeeSin", 64, ["Fighter"], 8, 3, 125), _champ("Thresh", 412, ["Support"], 5, 6, 450),
    _champ("Aatrox", 266, ["Fighter"], 8, 3, 175), _champ("Vi", 254, ["Fighter"], 8, 3, 125),
    _champ("Vayne", 67, ["Marksman"], 10, 1, 550), _champ("Soraka", 16, ["Support"], 2, 7, 550),
    _champ("Ornn", 516, ["Tank"], 5, 3, 175), _champ("MonkeyKing", 62, ["Fighter"], 8, 2, 175),
]}


def _item(name, gold, stats="", extra="", tags=(), frm=("1001",), into=(), maps=("11",)):
    return {"name": name, "description": f"<mainText><stats>{stats}</stats><br>{extra}</mainText>",
            "plaintext": "", "from": list(frm), "into": list(into), "tags": list(tags), "stats": {},
            "gold": {"total": gold, "purchasable": True}, "maps": {m: True for m in maps}}


def _s(*pairs):
    return "<br>".join(f"<attention>{v}</attention> {n}" for v, n in pairs)


ITEMS = {
    "1001": _item("Boots", 300, tags=["Boots"], frm=()),
    "3020": _item("Sorcerer's Shoes", 1100, _s((12, "Magic Penetration")), tags=["Boots"]),
    "3111": _item("Mercury's Treads", 1200, _s((20, "Magic Resist")), tags=["Boots"]),
    "3047": _item("Plated Steelcaps", 1200, _s((25, "Armor")), tags=["Boots"]),
    "3006": _item("Berserker's Greaves", 1100, _s(("25%", "Attack Speed")), tags=["Boots"]),
    "1056": _item("Doran's Ring", 400, frm=()), "1055": _item("Doran's Blade", 450, frm=()),
    "3057": _item("Sheen", 900, into=["3100", "3078"]),
    "3916": _item("Oblivion Orb", 800, extra="applies 40% Wounds", into=["3165"]),
    "6655": _item("Luden's Companion", 2750, _s((100, "Ability Power"), (10, "Ability Haste"))),
    "4645": _item("Shadowflame", 3200, _s((110, "Ability Power"), (15, "Magic Penetration"))),
    "3089": _item("Rabadon's Deathcap", 3500, _s((130, "Ability Power"))),
    "3157": _item("Zhonya's Hourglass", 3250, _s((105, "Ability Power"), (50, "Armor")), "Stasis"),
    "3135": _item("Void Staff", 3000, _s((95, "Ability Power"), ("40%", "Magic Penetration"))),
    "3165": _item("Morellonomicon", 2850, _s((75, "Ability Power"), (350, "Health")),
                  "applies 40% Wounds", frm=["3916"]),
    "3102": _item("Banshee's Veil", 3000, _s((105, "Ability Power"), (40, "Magic Resist")), "Spell Shield"),
    "3100": _item("Lich Bane", 2900, _s((100, "Ability Power")), frm=["3057"]),
    "3078": _item("Trinity Force", 3333, _s((36, "Attack Damage"), (333, "Health")), frm=["3057"]),
    "3031": _item("Infinity Edge", 3450, _s((75, "Attack Damage"), ("25%", "Critical Strike Chance"))),
    "3085": _item("Runaan's Hurricane", 2650, _s(("40%", "Attack Speed"), ("25%", "Critical Strike Chance"))),
    "3036": _item("Lord Dominik's Regards", 3300, _s((35, "Attack Damage"), ("35%", "Armor Penetration"))),
    "3068": _item("Sunfire Aegis", 2700, _s((350, "Health"), (50, "Armor"))),
    "3065": _item("Spirit Visage", 2700, _s((400, "Health"), (50, "Magic Resist"))),
    "3071": _item("Black Cleaver", 3000, _s((40, "Attack Damage"), (400, "Health"))),
    "3075": _item("Thornmail", 2450, _s((150, "Health"), (75, "Armor")), "apply 40% Wounds"),
    "3110": _item("Frozen Heart", 2500, _s((75, "Armor"), (400, "Mana"), (20, "Ability Haste"))),
    "3033": _item("Mortal Reminder", 3000, _s((35, "Attack Damage"), ("30%", "Armor Penetration"),
                                               ("25%", "Critical Strike Chance")), "applies 40% Wounds"),
    "3046": _item("Phantom Dancer", 2650, _s(("65%", "Attack Speed"), ("25%", "Critical Strike Chance"))),
    "3748": _item("Titanic Hydra", 3300, _s((40, "Attack Damage"), (600, "Health"))),
    "3142": _item("Youmuu's Ghostblade", 2800, _s((55, "Attack Damage"), (18, "Lethality"))),
    "6617": _item("Moonstone Renewer", 2200, _s((25, "Ability Power"), (200, "Health"))),
    "3504": _item("Ardent Censer", 2200, _s((45, "Ability Power"), ("10%", "Heal and Shield Power"))),
    "226655": _item("Luden's Companion", 2750, _s((100, "Ability Power"))),
    "3190": _item("ARAM Only", 2600, _s((200, "Ability Power")), maps=("12",)),
}


def _tree(tid, key, slots):
    return {"id": tid, "key": key, "name": key, "icon": f"perk-images/{key}.png", "slots": [
        {"runes": [{"id": tid * 100 + i * 10 + j, "key": k, "name": k, "icon": f"perk-images/{k}.png"}
                   for j, k in enumerate(row.split())]} for i, row in enumerate(slots)]}


RUNES = [
    _tree(80, "Precision", ["PressTheAttack LethalTempo FleetFootwork Conqueror",
                            "AbsorbLife Triumph PresenceOfMind",
                            "LegendAlacrity LegendHaste LegendBloodline", "CoupDeGrace CutDown LastStand"]),
    _tree(81, "Domination", ["Electrocute DarkHarvest HailOfBlades", "CheapShot TasteOfBlood SuddenImpact",
                             "SixthSense GrislyMementos DeepWard",
                             "TreasureHunter RelentlessHunter UltimateHunter"]),
    _tree(82, "Sorcery", ["SummonAery ArcaneComet PhaseRush", "AxiomArcanist ManaflowBand NimbusCloak",
                          "Transcendence Celerity AbsoluteFocus", "Scorch Waterwalking GatheringStorm"]),
    _tree(84, "Resolve", ["GraspOfTheUndying Aftershock Guardian", "Demolish FontOfLife ShieldBash",
                          "Conditioning SecondWind BonePlating", "Overgrowth Revitalize Unflinching"]),
    _tree(83, "Inspiration", ["GlacialAugment UnsealedSpellbook FirstStrike",
                              "HextechFlashtraption MagicalFootwear CashBack",
                              "TripleTonic TimeWarpTonic BiscuitDelivery",
                              "CosmicInsight ApproachVelocity JackOfAllTrades"]),
]

SPELLS = {k: {"id": k, "name": n, "cooldown": [c], "image": {"full": f"{k}.png"}} for k, n, c in [
    ("SummonerFlash", "Sıçra", 300), ("SummonerDot", "Tutuştur", 180), ("SummonerSmite", "Çarp", 15)]}


def detail(cid):
    spells = [{"name": f"{cid} {s}", "cooldown": cd, "image": {"full": f"{cid}{s}.png"}}
              for s, cd in zip("QWER", ([7] * 5, [9, 8, 7, 6, 5], [12] * 5, [130, 105, 80]))]
    return {"data": {cid: {"spells": spells, "allytips": [], "enemytips": ["Örnek <b>ipucu</b>."]}}}


def files():
    out = {"api/versions.json": [VERSION, "98.1.1"]}
    for loc in ("tr_TR", "en_US"):
        base = f"cdn/{VERSION}/data/{loc}"
        out[f"{base}/champion.json"] = {"data": CHAMPIONS}
        out[f"{base}/item.json"] = {"data": ITEMS}
        out[f"{base}/runesReforged.json"] = RUNES
        out[f"{base}/summoner.json"] = {"data": SPELLS}
        for cid in CHAMPIONS:
            out[f"{base}/champion/{cid}.json"] = detail(cid)
    return out


def install(monkeypatch=None):
    """DataDragon indirmesini bu veriye yönlendirir."""
    from services.champion_data import DataDragon

    content = {k: json.dumps(v).encode() for k, v in files().items()}

    def download(_self, path):
        if path not in content:
            raise OSError(f"404 {path}")
        return content[path]

    if monkeypatch:
        monkeypatch.setattr(DataDragon, "_download", download)
    else:
        DataDragon._download = download


def load(tmp: Path, monkeypatch):
    from services.champion_data import DataDragon

    install(monkeypatch)
    return DataDragon(tmp)
