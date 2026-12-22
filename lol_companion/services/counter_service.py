"""Kural tabanlı eşleşme analizi. Kazanma oranı verisi kullanmaz; sonuç TAHMİNDİR."""

from __future__ import annotations

from dataclasses import dataclass

from services import knowledge as kb
from services.build_service import Advice, BuildService, archetype, damage_type, profile_team
from services.champion_data import Champion

SQUISHY = {"marksman_crit", "marksman_onhit", "ad_assassin", "ap_mage", "ap_assassin", "enchanter"}


@dataclass(frozen=True)
class Factor:
    score: int  # + bizim lehimize, - rakip lehine
    text: str


@dataclass(frozen=True)
class Matchup:
    verdict: str
    score: int
    factors: tuple[Factor, ...]
    strengths: tuple[str, ...]
    weaknesses: tuple[str, ...]
    playstyle: tuple[str, ...]
    items: tuple[Advice, ...]


def _traits(champ: Champion) -> tuple[list[str], list[str]]:
    """Rakibin güçlü ve zayıf yönleri."""
    strong, weak = [], []
    arche = archetype(champ)
    if champ.id in kb.BURST:
        strong.append("Kısa sürede yüksek patlama hasarı")
    if champ.id in kb.MOBILE:
        strong.append("Yüksek hareketlilik / atılma")
    else:
        weak.append("Sınırlı hareketlilik: baskına ve yetenek isabetine açık")
    if champ.id in kb.HARD_CC:
        strong.append("Güçlü kitle kontrolü")
    if champ.id in kb.HEALERS:
        strong.append("Can yenileme ile uzun takas")
        weak.append("İyileşme azaltan eşyalardan etkilenir")
    if champ.id in kb.POKE:
        strong.append("Uzaktan dürtme")
    if champ.id in kb.EARLY_STRONG:
        strong.append("Erken oyunda güçlü")
    if champ.id in kb.LATE_SCALING:
        strong.append("Geç oyunda ölçeklenir")
        weak.append("Erken oyunda baskıya açık")
    if arche == "tank":
        strong.append("Yüksek dayanıklılık")
        weak.append("Tek başına hasarı sınırlı, direnç delmeden etkilenir")
    if arche in SQUISHY:
        weak.append("Dayanıksız: yakalanınca çabuk düşer")
    if not champ.is_ranged:
        weak.append("Yakın dövüş: minyona yaklaşırken cezalandırılabilir")
    return strong, weak


def _factors(me: Champion, foe: Champion) -> list[Factor]:
    factors: list[Factor] = []

    def compare(mine: bool, theirs: bool, plus: str, minus: str) -> None:
        if mine and not theirs:
            factors.append(Factor(1, plus))
        elif theirs and not mine:
            factors.append(Factor(-1, minus))

    my_range, foe_range = me.stats.get("attackrange", 0), foe.stats.get("attackrange", 0)
    if abs(my_range - foe_range) >= 75:
        better = my_range > foe_range
        factors.append(Factor(
            1 if better else -1,
            f"Menzil {'üstünlüğü sende' if better else 'üstünlüğü rakipte'} "
            f"({my_range:.0f} / {foe_range:.0f})",
        ))
    compare(me.id in kb.EARLY_STRONG, foe.id in kb.EARLY_STRONG,
            "Erken seviyelerde daha güçlüsün", "Rakip erken seviyelerde daha güçlü")
    my_arche, foe_arche = archetype(me), archetype(foe)
    compare(me.id in kb.BURST and foe_arche in SQUISHY, foe.id in kb.BURST and my_arche in SQUISHY,
            "Patlama hasarın dayanıksız rakibi cezalandırır",
            "Rakibin patlama hasarı dayanıksız şampiyonunu cezalandırır")
    compare(me.id in kb.MOBILE, foe.id in kb.MOBILE,
            "Takasa girip çıkmak senin için daha kolay", "Rakip takasa daha kolay girip çıkar")
    compare(me.id in kb.HARD_CC, foe.id in kb.HARD_CC,
            "Kitle kontrolü avantajı sende", "Kitle kontrolü avantajı rakipte")
    compare(me.id in kb.HEALERS, foe.id in kb.HEALERS,
            "Uzun takaslarda can yenileyebilirsin", "Rakip uzun takaslarda can yeniler")
    return factors


def _playstyle(me: Champion, foe: Champion) -> list[str]:
    tips = []
    if foe.id in kb.EARLY_STRONG and me.id not in kb.EARLY_STRONG:
        tips.append("İlk seviyelerde takastan kaçın, CS güvenliğini ve dalgayı kulene yakın tutmayı öne al.")
    elif me.id in kb.EARLY_STRONG and foe.id not in kb.EARLY_STRONG:
        tips.append("Erken üstünlüğünü dalga baskısı ve kısa takaslarla değerlendir.")
    if foe.id in kb.LATE_SCALING and me.id not in kb.LATE_SCALING:
        tips.append("Rakip geç oyunda güçlenir: hedeflere ve koridor baskısına erken yatırım yap.")
    if foe.id in kb.BURST:
        tips.append("6. seviyeden sonra canın düşükken menzilinde kalma.")
    if foe.id in kb.POKE:
        tips.append("Yetenek atışlarını minyon arkasında karşıla, yan adımla kaçın.")
    if foe.id in kb.HEALERS:
        tips.append("Uzun takas yerine kısa ve net takas seç; iyileşme azaltmayı erken düşün.")
    if foe.id not in kb.MOBILE:
        tips.append("Kaçış aracı sınırlı: orman desteğiyle baskına uygun hedef.")
    if me.is_ranged and not foe.is_ranged:
        tips.append("Rakip son vuruşa yaklaştığında düz saldırıyla cezalandır.")
    return tips or ["Belirgin bir asimetri yok: dalga yönetimi ve görüş kontrolü belirleyici olur."]


def analyze(service: BuildService, me: Champion, foe: Champion, role: str = "") -> Matchup:
    factors = _factors(me, foe)
    score = sum(f.score for f in factors)
    if score >= 2:
        verdict = "Avantajlı görünüyor"
    elif score == 1:
        verdict = "Hafif avantajlı"
    elif score == 0:
        verdict = "Dengeli"
    elif score == -1:
        verdict = "Hafif dezavantajlı"
    else:
        verdict = "Zor eşleşme"
    strong, weak = _traits(foe)
    strong.insert(0, {"ad": "Fiziksel hasar", "ap": "Büyü hasarı", "mixed": "Karma hasar"}[damage_type(foe)])
    return Matchup(
        verdict, score, tuple(factors), tuple(strong), tuple(weak), tuple(_playstyle(me, foe)),
        service.situational(me, archetype(me, role), profile_team([foe])),
    )
