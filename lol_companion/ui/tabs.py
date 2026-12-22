"""Overlay sekmeleri. Her sekme yalnızca kendi verisi değiştiğinde yeniden çizilir."""

from __future__ import annotations

from collections.abc import Iterable
from datetime import datetime

from PySide6.QtCore import QSignalBlocker, Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QComboBox, QCompleter, QDoubleSpinBox, QGridLayout, QHBoxLayout, QPushButton, QSlider,
    QVBoxLayout, QWidget,
)

import config
from analysis.cooldown import effective_cooldown
from analysis.cs_analysis import CsTracker, farm_feedback
from analysis.match_analysis import MatchSummary, format_time
from services import knowledge as kb
from services.build_service import Advice, Build
from services.champion_data import Champion, ChampionDetail, GameData, Item, SummonerSpell
from services.counter_service import Matchup
from services.live_client import Player, Snapshot
from ui import theme
from ui.background import ImageStore
from ui.hotkeys import HOTKEYS
from ui.widgets import (
    Card, CooldownButton, CsChart, Icon, StatTile, clear_layout, scroll_page, text,
)


class Tab(QWidget):
    def __init__(self) -> None:
        super().__init__()
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        area, self.page = scroll_page()
        outer.addWidget(area)


def champion_combo() -> QComboBox:
    combo = QComboBox()
    combo.setEditable(True)
    combo.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
    combo.completer().setFilterMode(Qt.MatchFlag.MatchContains)
    combo.completer().setCompletionMode(QCompleter.CompletionMode.PopupCompletion)
    combo.setMinimumWidth(90)
    return combo


def fill_champions(combo: QComboBox, data: GameData, empty_label: str) -> None:
    current = combo.currentData()
    with QSignalBlocker(combo):
        combo.clear()
        combo.addItem(empty_label, "")
        for champ in sorted(data.champions.values(), key=lambda c: c.name.casefold()):
            combo.addItem(champ.name, champ.id)
        combo.setCurrentIndex(max(0, combo.findData(current)))


def select_data(combo: QComboBox, value: str) -> None:
    with QSignalBlocker(combo):
        combo.setCurrentIndex(max(0, combo.findData(value)))


class ItemRow(QWidget):
    """İkon + ad + fiyat; sahip olunan eşya ✓ ile işaretlenir."""

    def __init__(self, item: Item, version: str, images: ImageStore, owned: bool, order: str = ""):
        super().__init__()
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        icon = Icon(28, item.plain_text or item.name, item.name)
        images.apply(icon, version, "item", f"{item.id}.png")
        row.addWidget(icon)
        row.addWidget(text(f"{order}{item.name}"), 1)
        state = text("✓ alındı" if owned else f"{item.gold} altın", "muted", wrap=False)
        if owned:
            state.setStyleSheet(f"color:{theme.GOOD};")
        row.addWidget(state)


def add_advice(layout: QVBoxLayout, advice: Iterable[Advice], version: str, images: ImageStore,
               owned: set[int]) -> None:
    for entry in advice:
        prefix = "⚔ Saldırı" if entry.kind == "saldırı" else "🛡 Savunma"
        layout.addWidget(text(f"{prefix} · {entry.title}"))
        layout.addWidget(text(entry.reason, "muted"))
        for item in entry.items:
            layout.addWidget(ItemRow(item, version, images, item.id in owned))


# --- Maç ---------------------------------------------------------------------------


class MatchTab(Tab):
    def __init__(self, images: ImageStore):
        super().__init__()
        self._images = images
        grid = QGridLayout()
        grid.setSpacing(6)
        self.tiles = {}
        for i, (key, caption) in enumerate([
            ("time", "Süre"), ("kda", "KDA"), ("gold", "Mevcut altın"),
            ("cs", "CS"), ("cspm", "CS/dk"), ("level", "Seviye"),
        ]):
            self.tiles[key] = StatTile(caption)
            grid.addWidget(self.tiles[key], i // 3, i % 3)
        self.page.addLayout(grid)

        self.team_card = Card("Takım", "live")
        self.team_text = text("Maç bekleniyor. Oyuna girdiğinde veriler kendiliğinden gelir.")
        self.team_card.body.addWidget(self.team_text)
        self.page.addWidget(self.team_card)

        self.players_card = Card("Oyuncular", "live")
        self.players_grid = QGridLayout()
        self.players_grid.setHorizontalSpacing(8)
        self.players_grid.setVerticalSpacing(3)
        self.players_grid.setColumnStretch(1, 1)
        self.players_card.body.addLayout(self.players_grid)
        self.players_card.hide()
        self.page.addWidget(self.players_card)
        self.page.addStretch()
        self._rows_key: object = None

    def update_live(self, snap: Snapshot, summary: MatchSummary, data: GameData | None) -> None:
        self.tiles["time"].set(format_time(snap.game_time))
        self.tiles["kda"].set(summary.kda_text)
        self.tiles["kda"].setToolTip(f"Oran: {summary.kda_ratio:.2f}")
        self.tiles["gold"].set(f"{snap.gold:.0f}")
        self.tiles["cs"].set(str(summary.cs))
        self.tiles["cspm"].set(f"{summary.cs_per_min:.1f}")
        self.tiles["level"].set(str(snap.me.level))

        kp = "–" if summary.kill_participation is None else f"%{summary.kill_participation * 100:.0f}"
        lines = [f"Skor: {summary.team_kills} – {summary.enemy_kills}   ·   Skor katılımı: {kp}   ·   "
                 f"Görüş: {snap.me.ward_score:.0f}"]
        lines.append("Hedefler (biz–rakip):  " + "   ".join(
            f"{name} {ours}–{theirs}" for name, (ours, theirs) in summary.objectives.items()))
        foe = summary.lane_opponent
        if foe:
            lines.append(f"{foe.champion_name} ile fark:  CS {snap.me.cs - foe.cs:+d}   ·   "
                         f"seviye {snap.me.level - foe.level:+d}")
        self.team_text.setText("\n".join(lines))
        self._update_players(snap, data)

    def _update_players(self, snap: Snapshot, data: GameData | None) -> None:
        version = data.version if data else ""
        key = (version, snap.me, snap.allies, snap.enemies)
        if key == self._rows_key:
            return
        self._rows_key = key
        clear_layout(self.players_grid)
        row = 0
        for title, players in (("Takımın", (snap.me, *snap.allies)), ("Rakip", snap.enemies)):
            self.players_grid.addWidget(text(title, "muted", wrap=False), row, 0, 1, 5)
            row += 1
            for player in players:
                self._add_player(row, player, player is snap.me, data)
                row += 1
        self.players_card.show()

    def _add_player(self, row: int, player: Player, is_me: bool, data: GameData | None) -> None:
        icon = Icon(22, player.champion_name, player.champion_name)
        champ = data and data.find_champion(player.champion_key, player.champion_name)
        if champ:
            self._images.apply(icon, data.version, "champion", f"{champ.id}.png")
        name = text(("▸ " if is_me else "") + player.champion_name, wrap=False)
        name.setToolTip(player.name)
        if player.is_dead:
            name.setText(name.text() + f"  (ölü {player.respawn_timer:.0f} sn)")
            name.setStyleSheet(f"color:{theme.MUTED};")
        cells = [icon, name, text(f"Sv {player.level}", "muted", wrap=False),
                 text(f"{player.kills}/{player.deaths}/{player.assists}", wrap=False),
                 text(f"{player.cs} CS", "muted", wrap=False)]
        for column, cell in enumerate(cells):
            self.players_grid.addWidget(cell, row, column)


# --- Build ---------------------------------------------------------------------------


class BuildTab(Tab):
    changed = Signal()

    def __init__(self, images: ImageStore):
        super().__init__()
        self._images = images
        row = QHBoxLayout()
        self.champion = champion_combo()
        self.role = QComboBox()
        for key, label in config.ROLES.items():
            self.role.addItem(label, key)
        row.addWidget(self.champion, 2)
        row.addWidget(self.role, 1)
        self.page.addLayout(row)
        self.champion.currentIndexChanged.connect(lambda _i: self.changed.emit())
        self.role.currentIndexChanged.connect(lambda _i: self.changed.emit())
        self.content = QVBoxLayout()
        self.content.setSpacing(8)
        self.page.addLayout(self.content)
        self.page.addStretch()
        self.show_message("Şampiyon verisi yükleniyor…")

    def show_message(self, message: str) -> None:
        clear_layout(self.content)
        self.content.addWidget(text(message, "muted"))

    def show_build(self, champ: Champion, build: Build, data: GameData, owned: set[int],
                   enemy_count: int) -> None:
        clear_layout(self.content)
        version = data.version

        core = Card(f"{champ.name} · {kb.ARCHETYPE_LABELS[build.archetype]}", "estimate")
        source = (f"{enemy_count} rakip şampiyona göre uyarlandı."
                  if enemy_count else "Rakip bilinmiyor: genel öneri.")
        core.body.addWidget(text(f"{source} Yama {version}. Kural tabanlı; kazanma oranı değildir.",
                                 "muted"))
        if build.starter:
            core.body.addWidget(text("Başlangıç", "muted"))
            core.body.addWidget(
                ItemRow(build.starter, version, self._images, build.starter.id in owned))
        if build.boots:
            core.body.addWidget(text(f"Ayakkabı · {build.boots_reason}", "muted"))
            core.body.addWidget(ItemRow(build.boots, version, self._images, build.boots.id in owned))
        order = 1
        for title, items in (("Çekirdek", build.core), ("Devamında", build.later)):
            if items:
                core.body.addWidget(text(title, "muted"))
            for item in items:
                core.body.addWidget(
                    ItemRow(item, version, self._images, item.id in owned, f"{order}. "))
                order += 1
        self.content.addWidget(core)

        if build.situational:
            card = Card("Duruma göre alternatifler", "estimate")
            add_advice(card.body, build.situational, version, self._images, owned)
            self.content.addWidget(card)

        if build.runes:
            page = build.runes
            card = Card("Rünler", "estimate")
            card.body.addWidget(text("Rünler maç başladıktan sonra değiştirilemez; "
                                     "şampiyon seçiminden önce bak.", "muted"))
            for tree, runes in ((page.primary, (page.keystone, *page.primary_runes)),
                                (page.secondary, page.secondary_runes)):
                card.body.addWidget(text(tree.name))
                for rune in runes:
                    line = QHBoxLayout()
                    icon = Icon(24, rune.name, rune.name)
                    self._images.apply(icon, version, "rune", rune.icon)
                    line.addWidget(icon)
                    line.addWidget(text(rune.name + ("  (ana rün)" if rune is page.keystone else "")), 1)
                    card.body.addLayout(line)
            for note in page.notes:
                card.body.addWidget(text("• " + note, "muted"))
            self.content.addWidget(card)


# --- Counter ---------------------------------------------------------------------------


class CounterTab(Tab):
    changed = Signal()

    def __init__(self, images: ImageStore):
        super().__init__()
        self._images = images
        self._live_ids: list[str] | None = None
        row = QHBoxLayout()
        row.addWidget(text("Rakip", "muted", wrap=False))
        self.opponent = champion_combo()
        row.addWidget(self.opponent, 1)
        self.page.addLayout(row)
        self.opponent.currentIndexChanged.connect(lambda _i: self.changed.emit())
        self.content = QVBoxLayout()
        self.content.setSpacing(8)
        self.page.addLayout(self.content)
        self.page.addStretch()

    def set_live_opponents(self, champions: list[Champion], selected: str) -> None:
        """Maçta listeyi yalnızca rakip takıma indirir."""
        ids = [c.id for c in champions]
        if ids == self._live_ids:
            return
        self._live_ids = ids
        with QSignalBlocker(self.opponent):
            self.opponent.clear()
            for champ in champions:
                suffix = "  (koridor rakibin)" if champ.id == selected else ""
                self.opponent.addItem(champ.name + suffix, champ.id)
            self.opponent.setCurrentIndex(max(0, self.opponent.findData(selected)))

    def set_manual(self, data: GameData) -> None:
        self._live_ids = None
        fill_champions(self.opponent, data, "Rakip seç…")

    def show_message(self, message: str) -> None:
        clear_layout(self.content)
        self.content.addWidget(text(message, "muted"))

    def show_matchup(self, me: Champion, foe: Champion, matchup: Matchup, data: GameData,
                     detail: ChampionDetail | None, owned: set[int],
                     spells: list[SummonerSpell]) -> None:
        clear_layout(self.content)
        card = Card(f"{me.name} – {foe.name}", "estimate")
        head = QHBoxLayout()
        icon = Icon(40, foe.name, foe.name)
        self._images.apply(icon, data.version, "champion", f"{foe.id}.png")
        head.addWidget(icon)
        verdict = text(matchup.verdict, "value")
        color = theme.GOOD if matchup.score > 0 else theme.BAD if matchup.score < 0 else theme.TEXT
        verdict.setStyleSheet(f"color:{color}; font-size:16px;")
        head.addWidget(verdict, 1)
        card.body.addLayout(head)
        card.body.addWidget(text("Şampiyon özelliklerine dayalı kaba değerlendirme; "
                                 "kazanma oranı ya da oyuncu becerisi içermez.", "muted"))
        for factor in matchup.factors:
            line = text(("＋ " if factor.score > 0 else "－ ") + factor.text)
            line.setStyleSheet(f"color:{theme.GOOD if factor.score > 0 else theme.BAD};")
            card.body.addWidget(line)
        self.content.addWidget(card)

        if spells or detail:
            self.content.addWidget(self._reference_card(foe, data, detail, spells))

        for title, lines in ((f"{foe.name}: güçlü yönler", matchup.strengths),
                             (f"{foe.name}: zayıf yönler", matchup.weaknesses),
                             ("Oyun tarzı önerisi", matchup.playstyle)):
            card = Card(title, "estimate")
            for line in lines:
                card.body.addWidget(text("• " + line))
            self.content.addWidget(card)
        if matchup.items:
            card = Card("Bu rakibe karşı eşyalar", "estimate")
            add_advice(card.body, matchup.items, data.version, self._images, owned)
            self.content.addWidget(card)
        if detail and detail.enemy_tips:
            card = Card(f"Riot'un {foe.name} ipuçları", "static")
            for tip in detail.enemy_tips:
                card.body.addWidget(text("• " + tip))
            self.content.addWidget(card)


    def _reference_card(self, foe: Champion, data: GameData, detail: ChampionDetail | None,
                        spells: list[SummonerSpell]) -> Card:
        """Sabit bilgi. Rakip süresini SAYMAK Riot kurallarına aykırı: buraya sayaç eklenmez."""
        card = Card(f"{foe.name}: skill ve büyü süreleri", "static")
        card.body.addWidget(text("Yetenek hızı hariç temel süreler; canlı geri sayım değildir.", "muted"))
        rows = [("spell", s.image, s.name, f"{s.cooldown:.0f} sn") for s in spells]
        for s in detail.spells if detail else ():
            times = [f"{c:g}" for c in s.cooldowns]
            shown = times[0] if len(set(times)) == 1 else " / ".join(times)
            rows.append(("spell", s.image, f"{s.slot} · {s.name}", f"{shown} sn"))
        for kind, image, name, times in rows:
            line = QHBoxLayout()
            icon = Icon(24, name, name)
            self._images.apply(icon, data.version, kind, image)
            line.addWidget(icon)
            line.addWidget(text(name), 1)
            line.addWidget(text(times, "muted", wrap=False))
            card.body.addLayout(line)
        return card


# --- Yetenekler ----------------------------------------------------------------------------


class SkillsTab(Tab):
    """Kendi Q/W/E/R yeteneklerin: seviye canlı, sayaç elle başlatılır."""

    def __init__(self) -> None:
        super().__init__()
        self._detail: ChampionDetail | None = None
        self._levels = dict.fromkeys("QWER", 0)
        self._haste = 0.0
        self._haste_live = False

        card = Card("Yeteneklerim", "manual")
        row = QHBoxLayout()
        self.buttons: dict[str, CooldownButton] = {}
        for slot in "QWER":
            button = CooldownButton(slot)
            button.started.connect(self.start)
            self.buttons[slot] = button
            row.addWidget(button)
        card.body.addLayout(row)
        self.points = text("")
        self.points.setStyleSheet(f"color:{theme.ACCENT}; font-weight:600;")
        self.points.hide()
        card.body.addWidget(self.points)
        card.body.addWidget(text(
            "Yeteneği kullandığında tıkla veya Ctrl+Shift+1/2/3/4 bas. Sağ tık sıfırlar. "
            "Riot API'si yeteneğin ne zaman kullanıldığını bildirmediği için başlatma eldir.",
            "muted"))
        self.page.addWidget(card)

        card = Card("Süreler (sn)", "static")
        self.haste_text = text("", "muted")
        card.body.addWidget(self.haste_text)
        grid = QGridLayout()
        grid.setColumnStretch(1, 1)
        self.names, self.spins = {}, {}
        for i, slot in enumerate("QWER"):
            grid.addWidget(text(slot, wrap=False), i, 0)
            self.names[slot] = text("–", "muted")
            grid.addWidget(self.names[slot], i, 1)
            spin = QDoubleSpinBox()
            spin.setRange(0, 300)
            spin.setDecimals(1)
            spin.setSpecialValueText("yok")
            grid.addWidget(spin, i, 2)
            self.spins[slot] = spin
        card.body.addLayout(grid)
        card.body.addWidget(text(
            "Şampiyon ve yetenek seviyesine göre dolar; elle değiştirebilirsin. Yük biriktiren, "
            "vuruşla kısalan veya ultiye özel hızlanan süreler hesaba katılmaz.", "muted"))
        self.page.addWidget(card)
        self.page.addStretch()

        self._tick = QTimer(self)
        self._tick.setInterval(100)
        self._tick.timeout.connect(self._refresh)
        self._apply_durations()

    def set_detail(self, detail: ChampionDetail | None) -> None:
        if detail is self._detail:
            return
        changed = (detail and detail.champion_id) != (self._detail and self._detail.champion_id)
        self._detail = detail
        if changed:
            for button in self.buttons.values():
                button.timer.reset()
                button.update()
        self._apply_durations()

    def update_live(self, snap: Snapshot) -> None:
        for slot, level in snap.ability_levels.items():
            self.buttons[slot].set_level(level)
        unspent = snap.me.level - sum(snap.ability_levels.values())
        self.points.setText(f"▲ {unspent} harcanmamış yetenek puanı")
        self.points.setVisible(unspent > 0)
        if (snap.ability_levels, snap.ability_haste, self._haste_live) != (
                self._levels, self._haste, True):
            self._levels, self._haste = dict(snap.ability_levels), snap.ability_haste
            self._haste_live = True
            self._apply_durations()

    def _apply_durations(self) -> None:
        self.haste_text.setText(
            f"Canlı yetenek hızı: {self._haste:.0f}" if self._haste_live
            else "Maç dışında: 1. seviye, yetenek hızı 0")
        spells = {s.slot: s for s in self._detail.spells} if self._detail else {}
        for slot, spin in self.spins.items():
            spell = spells.get(slot)
            self.names[slot].setText(spell.name if spell else "–")
            base = spell.cooldown_at(self._levels[slot]) if spell else 0.0
            spin.setValue(effective_cooldown(base, self._haste))

    def start(self, slot: str) -> None:
        self.buttons[slot].timer.start(self.spins[slot].value())
        self.buttons[slot].update()
        self._tick.start()

    def reset(self) -> None:
        self._levels, self._haste, self._haste_live = dict.fromkeys("QWER", 0), 0.0, False
        for button in self.buttons.values():
            button.timer.reset()
            button.set_level(0)
            button.update()
        self.points.hide()
        self._apply_durations()

    def _refresh(self) -> None:
        for button in self.buttons.values():
            button.update()
        if not any(b.timer.active for b in self.buttons.values()):
            self._tick.stop()


# --- CS ------------------------------------------------------------------------------------


class FarmTab(Tab):
    target_changed = Signal(float)
    trainer_requested = Signal()

    def __init__(self, target: float):
        super().__init__()
        self._target = target
        self._last: tuple[int, float] | None = None
        self._tracker = CsTracker()
        row = QHBoxLayout()
        self.total, self.rate, self.best = StatTile("Toplam CS"), StatTile("CS/dk"), StatTile("En iyi dk")
        for tile in (self.total, self.rate, self.best):
            row.addWidget(tile)
        self.page.addLayout(row)

        card = Card("Dakika bazında CS", "live")
        self.badge = card.badge
        self.feedback = text("Maç bekleniyor.")
        self.chart = CsChart()
        card.body.addWidget(self.feedback)
        card.body.addWidget(self.chart)
        line = QHBoxLayout()
        line.addWidget(text("Hedef CS/dk", "muted", wrap=False))
        line.addStretch()
        spin = QDoubleSpinBox()
        spin.setRange(1, 12)
        spin.setSingleStep(0.5)
        spin.setDecimals(1)
        spin.setValue(target)
        spin.valueChanged.connect(self._set_target)
        line.addWidget(spin)
        card.body.addLayout(line)
        self.page.addWidget(card)

        card = Card("Son vuruş", "live")
        self.damage_text = text("Saldırı gücün maç başlayınca burada görünür.")
        card.body.addWidget(self.damage_text)
        card.body.addWidget(text(
            "Kule altında (erken oyun, genel kural):\n"
            "• Yakın dövüş minyonu: 2 kule atışı, sonra 1 düz vuruş\n"
            "• Büyücü minyonu: 1 düz vuruş, 1 kule atışı, 1 düz vuruş", "muted"))
        trainer = QPushButton("Son vuruş antrenörünü aç")
        trainer.clicked.connect(lambda _checked=False: self.trainer_requested.emit())
        card.body.addWidget(trainer)
        self.page.addWidget(card)

        self.history = Card("Son maçlar")
        self.history_rows = QVBoxLayout()
        self.history.body.addLayout(self.history_rows)
        self.page.addWidget(self.history)
        self.page.addStretch()

    def _set_target(self, value: float) -> None:
        self._target = value
        self.target_changed.emit(value)
        self._render()

    def update_live(self, cs: int, game_time: float, tracker: CsTracker, damage: float) -> None:
        self.damage_text.setText(
            f"Saldırı gücün: {damage:.0f}. Düz vuruşun bir minyona yaklaşık bu kadar hasar verir "
            "(eşya, rün ve minyon zırhı hariç).")
        self._last, self._tracker = (cs, game_time), tracker
        self._render()

    def _render(self) -> None:
        if self._last is None:
            return
        cs, game_time = self._last
        minutes = self._tracker.per_minute()
        known = [m for m in minutes if m is not None]
        self.total.set(str(cs))
        self.rate.set(f"{cs / (game_time / 60):.1f}" if game_time >= 1 else "0.0")
        self.best.set(str(max(known)) if known else "–")
        self.feedback.setText(farm_feedback(cs, game_time, self._target))
        self.chart.set_data(minutes, self._target)

    def show_history(self, matches: list[dict], data: GameData | None) -> None:
        clear_layout(self.history_rows)
        if not matches:
            self.history_rows.addWidget(text("Henüz kayıtlı maç yok.", "muted"))
        for match in matches:
            champ = data and data.find_champion(match["champion"])
            result = {"Win": "Galibiyet", "Lose": "Mağlubiyet"}.get(match["result"], "Sonuç yok")
            when = datetime.fromtimestamp(match["started_at"]).strftime("%d.%m %H:%M")
            self.history_rows.addWidget(text(
                f"{when}  ·  {champ.name if champ else match['champion']}  ·  {result}  ·  "
                f"{match['kills']}/{match['deaths']}/{match['assists']}  ·  "
                f"{match['cs'] / (match['duration'] / 60):.1f} CS/dk"))


# --- Ayarlar ----------------------------------------------------------------------------------


class SettingsTab(Tab):
    opacity_changed = Signal(int)
    refresh_requested = Signal()

    def __init__(self, opacity: int, failed_hotkeys: list[str]):
        super().__init__()
        card = Card("Görünüm")
        row = QHBoxLayout()
        row.addWidget(text("Şeffaflık", "muted", wrap=False))
        slider = QSlider(Qt.Orientation.Horizontal)
        slider.setRange(30, 100)
        slider.setValue(opacity)
        slider.valueChanged.connect(self.opacity_changed)
        row.addWidget(slider, 1)
        card.body.addLayout(row)
        self.page.addWidget(card)

        card = Card("Oyun verisi", "static")
        self.data_status = text("Yükleniyor…")
        self.refresh = QPushButton("Şimdi güncelle")
        self.refresh.clicked.connect(self.refresh_requested)
        card.body.addWidget(self.data_status)
        card.body.addWidget(self.refresh)
        self.page.addWidget(card)

        card = Card("Kısayollar")
        captions = {"toggle": "Göster / gizle", "lock": "Kilitle (tıklamalar oyuna geçer)",
                    "Q": "Q sayacı", "W": "W sayacı", "E": "E sayacı", "R": "R sayacı"}
        for action, (_vk, label) in HOTKEYS.items():
            note = "  — kullanılamıyor" if label in failed_hotkeys else ""
            card.body.addWidget(text(f"{label}:  {captions[action]}{note}"))
        self.page.addWidget(card)

        card = Card("Hakkında")
        card.body.addWidget(text(f"{config.APP_NAME} {config.APP_VERSION}"))
        card.body.addWidget(text(config.RIOT_DISCLAIMER, "muted"))
        self.page.addWidget(card)
        self.page.addStretch()
