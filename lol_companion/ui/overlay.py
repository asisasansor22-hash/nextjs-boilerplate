"""Ana overlay penceresi: veri kaynaklarını sekmelere bağlar."""

from __future__ import annotations

import logging

from PySide6.QtCore import QRect, Qt, QTimer
from PySide6.QtGui import QAction, QColor, QGuiApplication, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import (
    QApplication, QFrame, QHBoxLayout, QMenu, QSizeGrip, QSystemTrayIcon, QTabWidget, QToolButton,
    QVBoxLayout, QWidget,
)

import config
from analysis.cs_analysis import CsTracker
from analysis.match_analysis import format_time, summarize
from database.storage import Storage
from services import counter_service
from services.build_service import BuildService
from services.champion_data import Champion, ChampionDetail, DataDragon, GameData, SummonerSpell
from services.demo import DemoSource
from services.live_client import LiveWorker, Snapshot
from ui import theme
from ui.background import BackgroundRunner, ImageStore
from ui.hotkeys import GlobalHotkeys
from ui.tabs import (
    BuildTab, CounterTab, FarmTab, MatchTab, SettingsTab, SkillsTab, fill_champions, select_data,
)
from ui.trainer import TrainerWindow
from ui.widgets import Badge, text

log = logging.getLogger(__name__)

DEFAULT_SIZE = (390, 560)
COMPACT_HEIGHT = 74


def app_icon() -> QIcon:
    custom = config.ASSETS_DIR / "icons" / "app.png"
    if custom.exists():
        return QIcon(str(custom))
    pixmap = QPixmap(64, 64)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(theme.ACCENT))
    painter.drawRoundedRect(4, 4, 56, 56, 14, 14)
    painter.setPen(QColor(theme.BG))
    font = painter.font()
    font.setPixelSize(32)
    font.setBold(True)
    painter.setFont(font)
    painter.drawText(pixmap.rect(), Qt.AlignmentFlag.AlignCenter, "LC")
    painter.end()
    return QIcon(pixmap)


class Header(QFrame):
    """Sürüklenebilir başlık."""

    def __init__(self, window: QWidget):
        super().__init__()
        self.setObjectName("header")
        self._window = window

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            handle = self._window.windowHandle()
            if handle:
                handle.startSystemMove()


class OverlayWindow(QWidget):
    def __init__(self, storage: Storage, ddragon: DataDragon, demo: bool = False):
        super().__init__()
        self._storage, self._ddragon, self._demo = storage, ddragon, demo
        self._runner = BackgroundRunner(self)
        self._images = ImageStore(self._runner, ddragon)
        self._data: GameData | None = None
        self._builds: BuildService | None = None
        self._details: dict[str, ChampionDetail | None] = {}
        self._snap: Snapshot | None = None
        self._match_id: int | None = None
        self._match_key: object = None
        self._last_sample = -1e9
        self._tracker = CsTracker()
        self._build_key: object = None
        self._counter_key: object = None
        self._locked = self._compact = self._closing = False
        self._full_height = DEFAULT_SIZE[1]
        self.trainer: TrainerWindow | None = None

        self.setWindowTitle(config.APP_NAME)
        self.setWindowIcon(app_icon())
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool
                            | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setStyleSheet(theme.QSS)

        self.hotkeys = GlobalHotkeys(self)
        self.hotkeys.triggered.connect(self._on_hotkey)
        self._build_ui()
        self._build_tray()
        self._restore_geometry()

        self._geometry_timer = QTimer(self)
        self._geometry_timer.setSingleShot(True)
        self._geometry_timer.setInterval(800)
        self._geometry_timer.timeout.connect(self._save_geometry)

        self.farm.show_history(self._storage.recent_matches(), None)
        self.load_game_data()
        self.worker = LiveWorker(DemoSource().fetch if demo else None, self)
        self.worker.snapshot.connect(self.on_snapshot)
        self.worker.status.connect(self.on_status)
        self.worker.start()

    # --- kurulum -------------------------------------------------------------
    def _build_ui(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        root = QFrame()
        root.setObjectName("root")
        outer.addWidget(root)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(1, 1, 1, 1)
        layout.setSpacing(0)

        header = Header(self)
        row = QHBoxLayout(header)
        row.setContentsMargins(10, 5, 6, 5)
        row.setSpacing(4)
        self.title = text(config.APP_NAME, "title", wrap=False)
        row.addWidget(self.title)
        self.live_badge = Badge("demo" if self._demo else "live")
        self.live_badge.setVisible(self._demo)
        row.addWidget(self.live_badge)
        row.addStretch()
        self.lock_button = self._header_button("🔓", "Kilitle: tıklamalar oyuna geçer "
                                               "(Ctrl+Shift+L ile açılır)", self.toggle_lock)
        self.compact_button = self._header_button("▁", "Küçült / büyüt", self.toggle_compact)
        hide = self._header_button("–", "Gizle (Ctrl+Shift+H)", self.toggle_visible)
        close = self._header_button("✕", "Kapat", self.close)
        for button in (self.lock_button, self.compact_button, hide, close):
            row.addWidget(button)
        layout.addWidget(header)

        self.status = text("Oyun bekleniyor…", "muted", wrap=False)
        self.status.setContentsMargins(10, 4, 10, 4)
        layout.addWidget(self.status)

        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)
        self.tabs.tabBar().setExpanding(False)
        self.tabs.tabBar().setDrawBase(False)
        self.match = MatchTab(self._images)
        self.build = BuildTab(self._images)
        self.counter = CounterTab(self._images)
        self.skills = SkillsTab()
        self.farm = FarmTab(float(self._setting("cs_target")))
        self.settings = SettingsTab(int(self._setting("opacity")), self.hotkeys.failed)
        for widget, name in ((self.match, "Maç"), (self.farm, "CS"), (self.skills, "Skill"),
                             (self.build, "Build"), (self.counter, "Counter"),
                             (self.settings, "Ayar")):
            self.tabs.addTab(widget, name)
        layout.addWidget(self.tabs, 1)

        self.grip = QSizeGrip(self)
        layout.addWidget(self.grip, 0, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignBottom)

        select_data(self.build.role, self._setting("last_role"))
        self.build.changed.connect(self._manual_change)
        self.counter.changed.connect(self._refresh_advice)
        self.farm.target_changed.connect(lambda v: self._storage.set_setting("cs_target", v))
        self.farm.trainer_requested.connect(self.open_trainer)
        self.settings.opacity_changed.connect(self._set_opacity)
        self.settings.refresh_requested.connect(self.load_game_data)
        self.setWindowOpacity(int(self._setting("opacity")) / 100)

    def _header_button(self, symbol: str, tooltip: str, action) -> QToolButton:
        button = QToolButton()
        button.setObjectName("headerButton")
        button.setText(symbol)
        button.setToolTip(tooltip)
        button.clicked.connect(lambda _checked=False: action())
        return button

    def _build_tray(self) -> None:
        self.tray = QSystemTrayIcon(app_icon(), self)
        self.tray.setToolTip(config.APP_NAME)
        self._tray_menu = QMenu()
        self._tray_menu.setStyleSheet(theme.QSS)
        for label, action in (("Göster / gizle", self.toggle_visible),
                              ("Kilitle / kilidi aç", self.toggle_lock), ("Çıkış", self.close)):
            entry = QAction(label, self)
            entry.triggered.connect(lambda _checked=False, run=action: run())
            self._tray_menu.addAction(entry)
        self.tray.setContextMenu(self._tray_menu)
        self.tray.activated.connect(
            lambda reason: self.toggle_visible()
            if reason == QSystemTrayIcon.ActivationReason.Trigger else None)
        self.tray.show()

    def _setting(self, key: str):
        return self._storage.get_setting(key, config.DEFAULT_SETTINGS[key])

    # --- pencere davranışı -------------------------------------------------------
    def _restore_geometry(self) -> None:
        self.setMinimumSize(320, 240)
        saved = self._setting("geometry")
        if isinstance(saved, list) and len(saved) == 4:
            rect = QRect(*(int(v) for v in saved))
            # Çıkarılmış bir monitörde kalmasın.
            if any(s.availableGeometry().intersects(rect) for s in QGuiApplication.screens()):
                self.setGeometry(rect)
                return
        area = QGuiApplication.primaryScreen().availableGeometry()
        self.resize(*DEFAULT_SIZE)
        self.move(area.right() - DEFAULT_SIZE[0] - 20, area.top() + 80)

    def _save_geometry(self) -> None:
        height = self._full_height if self._compact else self.height()
        self._storage.set_setting("geometry", [self.x(), self.y(), self.width(), height])

    def moveEvent(self, event) -> None:
        super().moveEvent(event)
        if hasattr(self, "_geometry_timer"):
            self._geometry_timer.start()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        if hasattr(self, "_geometry_timer"):
            self._geometry_timer.start()

    def _set_opacity(self, value: int) -> None:
        self.setWindowOpacity(value / 100)
        self._storage.set_setting("opacity", value)

    def _change_flag(self, flag: Qt.WindowType, on: bool) -> None:
        if bool(self.windowFlags() & flag) == on:
            return
        visible, geometry = self.isVisible(), self.geometry()
        self.setWindowFlag(flag, on)  # Qt bayrak değişince pencereyi gizler
        self.setGeometry(geometry)
        if visible:
            self.show()

    def toggle_visible(self) -> None:
        if not self.isVisible():
            self.show()
            self.raise_()
        elif self.tray.isVisible() or not self.hotkeys.failed:
            self.hide()
        else:
            self.showMinimized()  # geri getirmenin başka yolu yok

    def toggle_lock(self) -> None:
        self._locked = not self._locked
        self.lock_button.setText("🔒" if self._locked else "🔓")
        self._change_flag(Qt.WindowType.WindowTransparentForInput, self._locked)
        self.grip.setVisible(not self._locked and not self._compact)

    def toggle_compact(self) -> None:
        self._compact = not self._compact
        if self._compact:
            self._full_height = self.height()
        self.tabs.setVisible(not self._compact)
        self.grip.setVisible(not self._compact and not self._locked)
        self.compact_button.setText("▢" if self._compact else "▁")
        self.setMinimumHeight(0 if self._compact else 240)
        self.layout().activate()
        self.resize(self.width(), COMPACT_HEIGHT if self._compact else self._full_height)

    def open_trainer(self) -> None:
        if self.trainer is None:
            damage = self._snap.attack_damage if self._snap else 0
            self.trainer = TrainerWindow(self._storage, damage or 60)
        self.trainer.show()
        self.trainer.raise_()
        self.trainer.activateWindow()

    def _on_hotkey(self, action: str) -> None:
        if action == "toggle":
            self.toggle_visible()
        elif action == "lock":
            self.toggle_lock()
        else:
            self.skills.start(action)

    # --- Data Dragon ------------------------------------------------------------------
    def load_game_data(self) -> None:
        self.settings.refresh.setEnabled(False)
        self.settings.data_status.setText("Data Dragon denetleniyor…")
        self._runner.submit(self._ddragon.sync, self._data_ready, self._data_failed)

    def _data_ready(self, data: GameData) -> None:
        self._data, self._builds = data, BuildService(data)
        self._details.clear()
        self._build_key = self._counter_key = None
        self.settings.refresh.setEnabled(True)
        self.settings.data_status.setText(
            f"Yama {data.version} · {len(data.champions)} şampiyon"
            + ("\nBağlantı kurulamadı: önbellekteki sürüm, güncel olmayabilir."
               if data.from_cache else " · güncel"))
        fill_champions(self.build.champion, data, "Şampiyon seç…")
        if self._snap is None:
            if not self.build.champion.currentData():
                select_data(self.build.champion, self._setting("last_champion"))
            self.counter.set_manual(data)
        self.farm.show_history(self._storage.recent_matches(), data)
        self._refresh_advice()

    def _data_failed(self, _error: Exception) -> None:
        self.settings.refresh.setEnabled(True)
        if self._data is not None:
            self.settings.data_status.setText(
                f"Güncelleme başarısız. Yama {self._data.version} kullanılmaya devam ediyor.")
            return
        message = ("Şampiyon ve eşya verisi indirilemedi. İnternet bağlantısını denetleyip "
                   "Ayar sekmesinden yeniden dene. Canlı maç bilgileri bundan etkilenmez.")
        self.settings.data_status.setText(message)
        self.build.show_message(message)
        self.counter.show_message(message)

    def _detail(self, champ: Champion) -> ChampionDetail | None:
        """Ayrıntıyı döndürür; yoksa arka planda ister ve gelince sekmeleri yeniler."""
        if champ.id not in self._details:
            self._details[champ.id] = None
            version = self._data.version

            def done(detail: ChampionDetail) -> None:
                if self._data and self._data.version == version:
                    self._details[champ.id] = detail
                    self._refresh_advice()

            self._runner.submit(
                lambda: self._ddragon.champion_detail(version, champ.id), done)
        return self._details[champ.id]

    # --- canlı veri -----------------------------------------------------------------------
    def on_status(self, status: str) -> None:
        if status == "idle" and self._snap is not None:
            self._end_match()
        self.live_badge.setVisible(self._demo)
        self.status.setText({
            "idle": "Oyun bekleniyor…", "loading": "Maç yükleniyor…",
            "error": "Canlı veri okunamadı, yeniden deneniyor…"}[status])

    def on_snapshot(self, snap: Snapshot) -> None:
        # Oyun süresi geri gittiyse yeni bir maçtır.
        key = (snap.me.aliases, snap.me.champion_key)
        if self._match_key != key or (self._snap and snap.game_time < self._snap.game_time - 5):
            self._start_match(snap, key)
        self._snap = snap
        summary = summarize(snap)
        self.live_badge.show()
        self.status.setText(
            f"{format_time(snap.game_time)}   ·   {summary.kda_text}   ·   "
            f"{summary.cs} CS ({summary.cs_per_min:.1f}/dk)   ·   {snap.gold:.0f} altın")
        self._tracker.add(snap.game_time, snap.me.cs)
        self._store(snap)
        self.match.update_live(snap, summary, self._data)
        self.farm.update_live(snap.me.cs, snap.game_time, self._tracker,
                              snap.attack_damage)
        self.skills.update_live(snap)
        self._refresh_advice()

    def _start_match(self, snap: Snapshot, key: object) -> None:
        self._match_key, self._last_sample = key, -1e9
        self._build_key = self._counter_key = None
        self.skills.reset()
        samples: list[tuple[float, int]] = []
        if self._demo:
            samples = DemoSource.history()
        else:
            self._match_id = self._storage.open_match(
                snap.me.aliases[0], snap.me.champion_key, snap.me.position, snap.mode, snap.game_time)
            samples = self._storage.samples(self._match_id)
        self._tracker = CsTracker(samples)
        if snap.me.position:
            select_data(self.build.role, snap.me.position)
        self.build.champion.setEnabled(False)
        # Oyun sırasında overlay'e tıklamak odağı oyundan almasın.
        self._change_flag(Qt.WindowType.WindowDoesNotAcceptFocus, True)

    def _store(self, snap: Snapshot) -> None:
        if self._match_id is None:
            return
        if snap.result or snap.game_time - self._last_sample >= config.SAMPLE_INTERVAL_SECONDS:
            self._last_sample = snap.game_time
            me = snap.me
            self._storage.record(self._match_id, snap.game_time, me.cs, snap.gold, me.level,
                                 me.kills, me.deaths, me.assists, snap.result)

    def _end_match(self) -> None:
        self._snap = self._match_key = self._match_id = None
        self._build_key = self._counter_key = None
        self.build.champion.setEnabled(True)
        self._change_flag(Qt.WindowType.WindowDoesNotAcceptFocus, False)
        if self._data:
            self.counter.set_manual(self._data)
        self.farm.show_history(self._storage.recent_matches(), self._data)
        self._refresh_advice()

    # --- öneriler ----------------------------------------------------------------------------
    def _manual_change(self) -> None:
        if self._snap is None:
            self._storage.set_setting("last_champion", self.build.champion.currentData() or "")
            self._storage.set_setting("last_role", self.build.role.currentData())
        self._refresh_advice()

    def _live_champions(self) -> tuple[Champion | None, list[Champion]]:
        data, snap = self._data, self._snap
        me = data.find_champion(snap.me.champion_key, snap.me.champion_name)
        enemies = [data.find_champion(p.champion_key, p.champion_name) for p in snap.enemies]
        return me, [c for c in enemies if c]

    def _refresh_advice(self) -> None:
        if self._data is None or self._builds is None:
            return
        data, snap = self._data, self._snap
        role = self.build.role.currentData()
        if snap:
            me, enemies = self._live_champions()
            owned, map_number = set(snap.me.items), snap.map_number
            if me:
                select_data(self.build.champion, me.id)
            foe_player = summarize(snap).lane_opponent
            foe = foe_player and data.find_champion(foe_player.champion_key, foe_player.champion_name)
            self.counter.set_live_opponents(enemies, foe.id if foe else "")
        else:
            me = data.champions.get(self.build.champion.currentData() or "")
            owned, map_number = set(), 11
        opponent = data.champions.get(self.counter.opponent.currentData() or "")
        if not snap:
            enemies = [opponent] if opponent else []

        self.skills.set_detail(self._detail(me) if me else None)

        key = (data.version, me, role, tuple(c.id for c in enemies), frozenset(owned), map_number)
        if repr(key) != self._build_key:
            self._build_key = repr(key)
            if me:
                build = self._builds.recommend(me, role, enemies, map_number)
                self.build.show_build(me, build, data, owned, len(enemies))
            elif snap:
                self.build.show_message("Bu şampiyon Data Dragon verisinde bulunamadı.")
            else:
                self.build.show_message(
                    "Şampiyonunu ve koridorunu seç. Oyuna girdiğinde ikisi de otomatik tanınır.")

        detail = self._detail(opponent) if opponent else None
        key = (data.version, me, opponent, role, detail is not None, frozenset(owned))
        if repr(key) != self._counter_key:
            self._counter_key = repr(key)
            if me and opponent:
                matchup = counter_service.analyze(self._builds, me, opponent, role)
                self.counter.show_matchup(me, opponent, matchup, data, detail, owned,
                                          self._enemy_spells(opponent))
            else:
                self.counter.show_message(
                    "Build sekmesinden kendi şampiyonunu, buradan rakibini seç. "
                    "Maçta rakipler otomatik listelenir.")

    def _enemy_spells(self, champ: Champion) -> list[SummonerSpell]:
        """Skor tablosunda zaten görünen sihirdar büyüleri (yalnızca maçta bilinir)."""
        for player in self._snap.enemies if self._snap else ():
            if self._data.find_champion(player.champion_key, player.champion_name) == champ:
                return [s for s in map(self._data.find_spell, player.spells) if s]
        return []

    # --- kapanış --------------------------------------------------------------------------------
    def closeEvent(self, event) -> None:
        if not self._closing:
            self._closing = True
            self._geometry_timer.stop()
            self._save_geometry()
            if self.trainer is not None:
                self.trainer.close()
            self.worker.stop()
            self._runner.shutdown()
            self.hotkeys.close()
            self.tray.hide()
        event.accept()
        QApplication.quit()
