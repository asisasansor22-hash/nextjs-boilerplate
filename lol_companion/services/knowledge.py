"""Elle hazırlanmış oyun bilgisi: öneri motorunun kuralları.

Data Dragon sayısal istatistik verir, "hangi rün kime uyar" veya "kim can yeniler" bilgisini
vermez. O bilgi burada tutulur ve KAZANMA ORANI VERİSİ DEĞİLDİR. Yeni sürümde kaldırılan
eşya/rün kimlikleri otomatik olarak yok sayılır; büyük yamalardan sonra bu dosya gözden
geçirilmelidir.
"""

from __future__ import annotations

# --- şampiyon özellikleri (Data Dragon kimlikleriyle) ---------------------------

HEALERS = frozenset("""Aatrox Briar Darius DrMundo Fiora Gwen Illaoi Irelia Kayn Nami Nidalee Olaf
Samira Senna Seraphine Sona Soraka Swain Sylas Taric Trundle Vladimir Warwick Yuumi Zac
Milio Naafiri""".split())
SHIELDERS = frozenset("""Janna Karma Lulu Lux Milio Orianna Renata Seraphine Sett Shen Sona Taric
Ivern Mordekaiser Rakan Yuumi""".split())
HARD_CC = frozenset("""Alistar Amumu Annie Ashe Bard Blitzcrank Braum Cassiopeia Chogath Fiddlesticks
Galio Gnar Gragas Hecarim JarvanIV Kennen Leona Lissandra Malphite Malzahar Maokai Morgana Nami
Nautilus Neeko Ornn Pantheon Poppy Pyke Rakan Rammus Rell Renata Sejuani Seraphine Sion Skarner
Sona Swain Syndra TahmKench Taric Thresh Veigar Vi Volibear Warwick MonkeyKing Xerath
Zac Zoe Zyra Elise Lux Vex""".split())
BURST = frozenset("""Ahri Akali Akshan Annie Diana Ekko Elise Evelynn Fizz Kassadin Katarina Khazix
Leblanc Lux Malphite Naafiri Nidalee Nocturne Pantheon Pyke Qiyana Rengar Shaco Syndra Talon Veigar
Vex Vi Viego Zed Zoe Aurora""".split())
MOBILE = frozenset("""Aatrox Ahri Akali Akshan Aurora Belveth Camille Corki Diana Ekko Elise Ezreal
Fiora Fizz Gnar Gragas Gwen Hecarim Irelia JarvanIV Jax Kaisa Kalista Kassadin Katarina Kayn Khazix
Kindred Kled Leblanc LeeSin Leona Lucian MasterYi Naafiri Nidalee Nilah Pantheon Qiyana Rakan RekSai
Renekton Rengar Riven Samira Sejuani Shaco Shen Sylas Talon Tristana Tryndamere Vayne Vi Viego
Volibear MonkeyKing XinZhao Yasuo Yone Zac Zed Zeri KSante Ambessa Yunara""".split())
POKE = frozenset("""Ezreal Heimerdinger Hwei Jayce Karma KogMaw Lux Nidalee Seraphine Sona Varus Velkoz
Xerath Ziggs Zoe Zyra Caitlyn Brand Mel Smolder Teemo Kennen""".split())
EARLY_STRONG = frozenset("""Darius Draven Elise JarvanIV Jayce Kalista Leblanc LeeSin Lucian Nidalee
Olaf Pantheon RekSai Renekton Riven Sett Tristana Volibear XinZhao Warwick Caitlyn Blitzcrank Leona
Pyke Nautilus Karma Lulu Sylas Fizz Talon Qiyana Illaoi Kled Ambessa""".split())
LATE_SCALING = frozenset("""AurelionSol Azir Cassiopeia Chogath Gangplank Gwen Jax Jinx Kaisa Karthus
Kassadin Kayle KogMaw MasterYi Nasus Ryze Senna Sivir Smolder Sona Twitch Vayne Veigar Viktor Vladimir
Yasuo Yone Zeri Aphelios Seraphine Viego Belveth Fiora Camille""".split())

# Data Dragon etiketi/puanı yanıltıcı olanlar.
DAMAGE_OVERRIDES = {
    **dict.fromkeys("""Amumu Chogath Diana DrMundo Ekko Elise Evelynn Fiddlesticks Fizz Galio Gragas
Gwen Kassadin Katarina Kayle Lillia Malphite Maokai Mordekaiser Nidalee Ornn Rammus Rumble Sejuani
Shyvana Singed Swain Sylas TahmKench Teemo Zac Akali Alistar Leona Nautilus Rell Aurora Mel Hwei Vex
Blitzcrank Thresh Taric Braum Rakan""".split(), "ap"),
    **dict.fromkeys("""Corki Kaisa Varus KogMaw Volibear Warwick Jax Shaco KSante Skarner Smolder
Udyr""".split(), "mixed"),
    **dict.fromkeys("""Ambessa Briar Naafiri Yunara Belveth Nilah Zaahen Pyke Senna Sion Poppy Shen
Urgot""".split(), "ad"),
}

ARCHETYPE_OVERRIDES = {
    **dict.fromkeys("Kaisa KogMaw Vayne Varus Kalista Belveth MasterYi".split(), "marksman_onhit"),
    **dict.fromkeys("Yasuo Yone Tryndamere Nilah Gangplank Senna".split(), "marksman_crit"),
    **dict.fromkeys("""Akali Fizz Katarina Evelynn Ekko Diana Kassadin Leblanc Ahri Elise Nidalee
Sylas""".split(), "ap_assassin"),
    **dict.fromkeys("""Swain Vladimir Rumble Mordekaiser Lillia Cassiopeia Ryze Singed Gwen
Fiddlesticks Karthus Malzahar Teemo Brand Azir""".split(), "ap_battlemage"),
    **dict.fromkeys("""Aatrox Ambessa Briar Camille Darius Fiora Garen Hecarim Illaoi Irelia Jax
JarvanIV Jayce Kled LeeSin Nasus Olaf Pantheon RekSai Renekton Riven Sett Trundle Udyr Urgot Vi Viego
Volibear Warwick MonkeyKing XinZhao Yorick Gnar Zaahen""".split(), "ad_fighter"),
    **dict.fromkeys("""Alistar Amumu Blitzcrank Braum Chogath DrMundo Galio KSante Leona Malphite Maokai
Nautilus Ornn Poppy Rammus Rell Sejuani Shen Sion Skarner TahmKench Taric Thresh Zac""".split(), "tank"),
    **dict.fromkeys("""Bard Ivern Janna Karma Lulu Milio Nami Rakan Renata Seraphine Sona Soraka
Yuumi Zilean""".split(), "enchanter"),
    **dict.fromkeys("Pyke Naafiri Zed Talon Qiyana Khazix Rengar Nocturne Shaco Kayn".split(),
                    "ad_assassin"),
    "Kayle": "ap_battlemage",
    **dict.fromkeys("Ezreal Corki Smolder".split(), "ad_caster"),
}

ARCHETYPE_LABELS = {
    "marksman_crit": "Kritik nişancı", "marksman_onhit": "Saldırı hızı / isabet",
    "ad_caster": "Yetenek odaklı AD", "ad_assassin": "AD suikastçı", "ad_fighter": "AD dövüşçü",
    "ap_mage": "Patlama büyücüsü",
    "ap_assassin": "AP suikastçı", "ap_battlemage": "Savaş büyücüsü", "tank": "Tank",
    "enchanter": "Büyüleyici destek",
}

# --- eşya kuralları -------------------------------------------------------------

# Statın yaklaşık altın değeri: farklı statları tek ölçekte toplamak için.
STAT_GOLD = {
    "ad": 35, "ap": 20, "hp": 2.67, "armor": 20, "mr": 20, "as": 25, "crit": 40, "critdmg": 25,
    "haste": 50, "lethality": 40, "arpen": 40, "mpen": 45, "mpenpct": 45, "lifesteal": 50,
    "omnivamp": 60, "mana": 1, "ms": 12, "mspct": 60, "hsp": 70, "tenacity": 20,
    "manaregen": 4, "hpregen": 3,
}

STAT_WEIGHTS = {
    "marksman_crit": {"ad": 1, "crit": 1.1, "as": 1, "critdmg": 1, "arpen": .8, "lifesteal": .7,
                      "lethality": .4, "haste": .2, "mspct": .5},
    "marksman_onhit": {"as": 1.2, "ad": .9, "ap": .3, "lifesteal": .7, "mspct": .5, "arpen": .5,
                       "mr": .3, "crit": .2, "hp": .2},
    "ad_caster": {"ad": 1, "haste": 1, "mana": .6, "arpen": .7, "lethality": .5, "as": .3, "hp": .2},
    "ad_assassin": {"ad": 1, "lethality": 1.2, "haste": .9, "arpen": .7, "ms": .4, "mspct": .6},
    "ad_fighter": {"ad": 1, "hp": .9, "haste": .9, "armor": .5, "mr": .5, "omnivamp": .6,
                   "lifesteal": .5, "as": .4, "tenacity": .6, "arpen": .5, "mspct": .4},
    "ap_mage": {"ap": 1.1, "haste": .8, "mpen": 1, "mpenpct": .8, "mana": .6, "mspct": .3, "hp": .2},
    "ap_assassin": {"ap": 1.1, "haste": .8, "mpen": 1.1, "mpenpct": .7, "mana": .3, "mspct": .6,
                    "hp": .2},
    "ap_battlemage": {"ap": 1, "hp": .8, "haste": .9, "mpenpct": .6, "mpen": .6, "omnivamp": .6,
                      "mana": .5, "armor": .3, "mr": .3},
    "tank": {"hp": 1, "armor": 1, "mr": 1, "haste": .8, "tenacity": .6, "hpregen": .4, "mspct": .3},
    "enchanter": {"hsp": 1.2, "haste": 1, "ap": .6, "manaregen": .8, "hp": .4, "mspct": .5,
                  "armor": .3, "mr": .3, "mana": .4},
}

# Pasif etkileri sayısal statlara yansımayan, arketipe iyi oturan eşyalar (öncelik sırasıyla).
SIGNATURE_ITEMS = {
    "marksman_crit": (3031, 6672, 3085, 3094, 3032, 3046, 3036, 6676, 3508, 6675, 3087),
    "marksman_onhit": (3153, 3124, 3302, 6672, 3091, 3085),
    "ad_caster": (3078, 3004, 3161, 6694, 3508, 6692),
    "ad_assassin": (6698, 3142, 6697, 6699, 6701, 3814, 6694, 6696),
    "ad_fighter": (3078, 6610, 3071, 3161, 3053, 6333, 6692, 6631, 3074, 3748),
    "ap_mage": (6655, 4645, 3089, 3157, 3118, 2503, 3135, 4646),
    "ap_assassin": (4646, 4645, 3100, 3157, 3089, 6655, 3152, 3135),
    "ap_battlemage": (6653, 4633, 3116, 6657, 2503, 3157, 3089),
    "tank": (3068, 6664, 3084, 6665, 3075, 3065, 3110, 2502, 2504, 3143),
    "enchanter": (6617, 6616, 3504, 3107, 2065, 6620, 6621, 3190),
}

# Aynı bileşenden türeyen eşyaların pasifleri çakışır; build'de en fazla biri yer alır:
# Sheen, Last Whisper, Tiamat, Tear, Bami's Cinder, Oblivion Orb, Executioner's, Blighting Jewel.
EXCLUSIVE_COMPONENTS = frozenset({3057, 3035, 3077, 3070, 6660, 3916, 3123, 4630})
# Can çizgisi (Lifeline) pasifi olanlar.
EXCLUSIVE_ITEMS = (frozenset({3053, 6673, 3156}), frozenset({3508, 3078, 3100, 6662}))

BOOTS = {  # varsayılan, zırh ağırlıklı, büyü direnci/kitle kontrolü ağırlıklı
    "marksman_crit": (3006, 3047, 3111), "marksman_onhit": (3006, 3047, 3111),
    "ad_caster": (3158, 3047, 3111), "ad_assassin": (3158, 3047, 3111), "ad_fighter": (3047, 3047, 3111),
    "ap_mage": (3020, 3020, 3111), "ap_assassin": (3020, 3020, 3111),
    "ap_battlemage": (3020, 3047, 3111), "tank": (3047, 3047, 3111),
    "enchanter": (3158, 3158, 3158),
}

STARTERS = {
    "marksman_crit": 1055, "marksman_onhit": 1055, "ad_assassin": 1055, "ad_fighter": 1055,
    "ad_caster": 1055,
    "ap_mage": 1056, "ap_assassin": 1056, "ap_battlemage": 1056, "tank": 1054, "enchanter": 3865,
}
SUPPORT_STARTER = 3865

# --- rünler ------------------------------------------------------------------------
# (ana ağaç, ana rün adayları, 3 satırın adayları, ikincil ağaç, ikincil 2 aday)
# Satırda ilk bulunan aday seçilir.
RUNE_PAGES = {
    "marksman_crit": ("Precision", "LethalTempo FleetFootwork PressTheAttack",
                      ("PresenceOfMind Triumph AbsorbLife", "LegendAlacrity LegendBloodline",
                       "CutDown CoupDeGrace"), "Sorcery", "AbsoluteFocus GatheringStorm"),
    "marksman_onhit": ("Precision", "PressTheAttack LethalTempo Conqueror",
                       ("Triumph AbsorbLife", "LegendAlacrity", "CutDown LastStand CoupDeGrace"),
                       "Resolve", "BonePlating Overgrowth"),
    "ad_caster": ("Precision", "PressTheAttack Conqueror",
                  ("PresenceOfMind", "LegendBloodline LegendHaste", "CutDown CoupDeGrace"),
                  "Inspiration", "BiscuitDelivery CosmicInsight"),
    "ad_assassin": ("Domination", "Electrocute DarkHarvest",
                    ("SuddenImpact CheapShot", "SixthSense GrislyMementos",
                     "TreasureHunter RelentlessHunter UltimateHunter"),
                    "Precision", "Triumph CoupDeGrace"),
    "ad_fighter": ("Precision", "Conqueror PressTheAttack",
                   ("Triumph", "LegendHaste LegendAlacrity", "LastStand CoupDeGrace"),
                   "Resolve", "SecondWind Overgrowth"),
    "ap_mage": ("Sorcery", "ArcaneComet SummonAery",
                ("ManaflowBand", "Transcendence", "Scorch GatheringStorm"),
                "Inspiration", "BiscuitDelivery CosmicInsight"),
    "ap_assassin": ("Domination", "Electrocute DarkHarvest",
                    ("SuddenImpact CheapShot TasteOfBlood", "SixthSense GrislyMementos",
                     "UltimateHunter TreasureHunter"), "Sorcery", "ManaflowBand Transcendence"),
    "ap_battlemage": ("Precision", "Conqueror",
                      ("PresenceOfMind Triumph", "LegendHaste LegendAlacrity", "LastStand CutDown"),
                      "Sorcery", "ManaflowBand Transcendence"),
    "tank": ("Resolve", "GraspOfTheUndying Aftershock",
             ("Demolish FontOfLife ShieldBash", "SecondWind Conditioning", "Overgrowth Unflinching"),
             "Precision", "Triumph LegendHaste"),
    "enchanter": ("Sorcery", "SummonAery ArcaneComet",
                  ("ManaflowBand", "Transcendence", "Scorch GatheringStorm"),
                  "Resolve", "BonePlating Revitalize"),
}
ENGAGE_KEYSTONES = "Aftershock Guardian"
