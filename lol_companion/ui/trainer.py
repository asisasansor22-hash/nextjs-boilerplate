"""Son vuruş antrenörü penceresi: oyundan bağımsız mini oyun, oyuna hiçbir şekilde dokunmaz."""

from __future__ import annotations

import time

from PySide6.QtCore import QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import (
    QComboBox, QDoubleSpinBox, QHBoxLayout, QPushButton, QVBoxLayout, QWidget,
)

from analysis.last_hit import ATTACK_COOLDOWN, LEVELS, WAVES, LastHitGame, Level
from database.storage import Storage
from ui import theme
from ui.widgets import text


class Arena(QWidget):
    clicked = Signal(int)

    def __init__(self) -> None:
        super().__init__()
        self.setMinimumSize(560, 260)
        self.setCursor(Qt.CursorShape.CrossCursor)
        self.game: LastHitGame | None = None

    def _circle(self, index: int) -> QRectF:
        column, row = index % 3, index // 3
        cell_w, cell_h = self.width() / 3, self.height() / 2
        size = 56 if row == 0 else 46
        return QRectF(cell_w * (column + 0.5) - size / 2, cell_h * (row + 0.5) - size / 2 + 8, size, size)

    def mousePressEvent(self, event) -> None:
        if self.game is None:
            return
        for i in range(len(self.game.minions)):
            if self._circle(i).adjusted(-10, -22, 10, 10).contains(event.position()):
                self.clicked.emit(i)
                return

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), QColor(theme.SURFACE))
        if self.game is None:
            painter.setPen(QColor(theme.MUTED))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter,
                             "Başlat'a bas. Can, düz vuruşunun altına inince minyona tıkla.")
            return
        font = QFont(self.font())
        font.setPixelSize(12)
        font.setBold(True)
        painter.setFont(font)
        for i, minion in enumerate(self.game.minions):
            circle = self._circle(i)
            if minion.state != "canlı":
                painter.setPen(QColor(theme.GOOD if minion.state == "alındı" else theme.MUTED))
                painter.drawText(circle, Qt.AlignmentFlag.AlignCenter,
                                 "+1" if minion.state == "alındı" else "kaçtı")
                continue
            marked = self.game.show_marks and self.game.killable(minion)
            painter.setPen(QPen(QColor(theme.ACCENT if marked else theme.BORDER), 4 if marked else 2))
            painter.setBrush(QColor(theme.SURFACE_HI))
            painter.drawEllipse(circle)
            painter.setPen(QColor(theme.TEXT))
            painter.drawText(circle, Qt.AlignmentFlag.AlignCenter,
                             "VUR!" if marked else minion.kind[0].upper())
            bar = QRectF(circle.center().x() - 34, circle.top() - 14, 68, 7)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(theme.BG))
            painter.drawRect(bar)
            painter.setBrush(QColor(theme.BAD))
            painter.drawRect(QRectF(bar.left(), bar.top(), bar.width() * minion.hp / minion.max_hp, 7))
        # Vuruş bekleme çubuğu
        ready = 1 - self.game.cooldown / ATTACK_COOLDOWN
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(theme.GOOD if ready >= 1 else theme.MUTED))
        painter.drawRect(QRectF(0, self.height() - 4, self.width() * ready, 4))


class TrainerWindow(QWidget):
    def __init__(self, storage: Storage, attack_damage: float, parent: QWidget | None = None):
        super().__init__(parent, Qt.WindowType.Window)
        self._storage = storage
        self.setObjectName("trainer")
        self.setWindowTitle("Son vuruş antrenörü")
        self.setStyleSheet(theme.QSS + f"#trainer {{ background:{theme.BG}; }}")
        layout = QVBoxLayout(self)
        layout.setSpacing(8)
        row = QHBoxLayout()
        self.level = QComboBox()
        for level in LEVELS:
            self.level.addItem(level.name, level)
        self.damage = QDoubleSpinBox()
        self.damage.setRange(40, 300)
        self.damage.setDecimals(0)
        self.damage.setValue(attack_damage)
        self.start_button = QPushButton("Başlat")
        self.start_button.clicked.connect(self.start)
        for widget in (text("Zorluk", "muted", wrap=False), self.level,
                       text("Saldırı gücü", "muted", wrap=False), self.damage):
            row.addWidget(widget)
        row.addStretch()
        row.addWidget(self.start_button)
        layout.addLayout(row)
        self.arena = Arena()
        self.arena.clicked.connect(self._attack)
        layout.addWidget(self.arena, 1)
        self.score = text("")
        layout.addWidget(self.score)
        self.best = text("", "muted")
        layout.addWidget(self.best)
        layout.addWidget(text(
            "Kolay: işaret hep görünür · Orta: ilk 2 dalgada görünür · Zor: işaret yok, daha hızlı. "
            "Bu bir simülasyondur; minyon canı ve hızı oyundakiyle birebir değildir.", "muted"))

        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._tick)
        self._last = 0.0
        self.level.currentIndexChanged.connect(lambda _i: self._show_best())
        self._show_best()

    def _show_best(self) -> None:
        level: Level = self.level.currentData()
        best = self._storage.best_training(level.name)
        self.best.setText(
            f"{level.name} rekorun: %{best * 100:.0f}" if best is not None
            else f"{level.name}: henüz kayıt yok")

    def start(self) -> None:
        self.arena.game = LastHitGame(self.level.currentData(), self.damage.value())
        self._set_running(True)
        self._last = time.monotonic()
        self._timer.start()

    def _set_running(self, running: bool) -> None:
        for widget in (self.level, self.damage, self.start_button):
            widget.setEnabled(not running)

    def _attack(self, index: int) -> None:
        if self._timer.isActive():
            self.arena.game.attack(index)

    def _tick(self) -> None:
        now = time.monotonic()
        # Pencere takılırsa minyonlar bir anda ölmesin.
        self.arena.game.advance(min(0.1, now - self._last))
        self._last = now
        self._render()

    def _render(self) -> None:
        game = self.arena.game
        self.arena.update()
        parts = [f"Dalga {game.wave}/{WAVES}", f"Alınan {game.hits}", f"Kaçan {game.missed}",
                 f"Erken vuruş {game.early}"]
        if game.finished:
            self._timer.stop()
            self._set_running(False)
            self._storage.add_training(game.level.name, game.accuracy, game.average_reaction)
            self._show_best()
            parts = [f"Bitti: %{game.accuracy * 100:.0f} isabet", *parts[1:]]
            if game.average_reaction is not None:
                parts.append(f"ortalama tepki {game.average_reaction:.2f} sn")
        self.score.setText("  ·  ".join(parts))

    def closeEvent(self, event) -> None:
        self._timer.stop()
        self._set_running(False)
        self.arena.game = None
        event.accept()
