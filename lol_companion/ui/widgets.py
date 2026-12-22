"""Yeniden kullanılan küçük bileşenler."""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QLayout, QScrollArea, QSizePolicy, QToolTip, QVBoxLayout, QWidget,
)

from analysis.cooldown import CooldownTimer
from ui import theme

BADGES = {"live": ("CANLI", theme.GOOD), "estimate": ("TAHMİN", theme.WARN),
          "static": ("DATA DRAGON", theme.SERIES), "manual": ("ELLE", theme.MUTED),
          "demo": ("DEMO", theme.BAD)}


def text(content: str = "", kind: str = "", wrap: bool = True) -> QLabel:
    label = QLabel(content)
    label.setTextFormat(Qt.TextFormat.PlainText)
    label.setWordWrap(wrap)
    if kind:
        label.setObjectName(kind)
    return label


class Badge(QLabel):
    """Verinin kaynağını gösterir: canlı / tahmin / Data Dragon."""

    def __init__(self, kind: str):
        super().__init__()
        self.set_kind(kind)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)

    def set_kind(self, kind: str) -> None:
        label, color = BADGES[kind]
        self.setText(label)
        self.setStyleSheet(
            f"color:{color}; border:1px solid {color}; border-radius:4px;"
            "padding:0 4px; font-size:9px; font-weight:600;"
        )


class Card(QFrame):
    def __init__(self, title: str = "", badge: str = ""):
        super().__init__()
        self.setObjectName("card")
        self.body = QVBoxLayout(self)
        self.body.setContentsMargins(10, 8, 10, 10)
        self.body.setSpacing(6)
        self.badge: Badge | None = None
        if title:
            row = QHBoxLayout()
            row.addWidget(text(title, "section", wrap=False))
            row.addStretch()
            if badge:
                self.badge = Badge(badge)
                row.addWidget(self.badge)
            self.body.addLayout(row)


class StatTile(QFrame):
    def __init__(self, caption: str):
        super().__init__()
        self.setObjectName("card")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 6, 10, 7)
        layout.setSpacing(0)
        layout.addWidget(text(caption, "muted", wrap=False))
        self.value = text("–", "value", wrap=False)
        layout.addWidget(self.value)

    def set(self, value: str) -> None:
        self.value.setText(value)


class Icon(QLabel):
    def __init__(self, size: int = 32, tooltip: str = "", fallback: str = ""):
        super().__init__(fallback[:2])
        self.setFixedSize(size, size)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setToolTip(tooltip)
        self.setStyleSheet(
            f"background:{theme.SURFACE_HI}; border-radius:5px; color:{theme.MUTED};")


def clear_layout(layout: QLayout) -> None:
    while (entry := layout.takeAt(0)) is not None:
        if (widget := entry.widget()) is not None:
            widget.hide()
            widget.deleteLater()
        elif (child := entry.layout()) is not None:
            clear_layout(child)


def scroll_page() -> tuple[QScrollArea, QVBoxLayout]:
    area = QScrollArea()
    area.setWidgetResizable(True)
    area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    page = QWidget()
    page.setObjectName("page")
    layout = QVBoxLayout(page)
    layout.setContentsMargins(8, 8, 8, 8)
    layout.setSpacing(8)
    area.setWidget(page)
    area.viewport().setStyleSheet("background: transparent;")
    return area, layout


class CooldownButton(QWidget):
    """Tıklanınca başlayan dairesel geri sayım. Sağ tık sıfırlar."""

    started = Signal(str)

    def __init__(self, slot: str):
        super().__init__()
        self.slot = slot
        self.timer = CooldownTimer()
        self.level = 0
        self.setFixedSize(76, 96)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAccessibleName(f"{slot} yeteneği bekleme süresi")
        self.setToolTip("Sol tık: başlat / yeniden başlat\nSağ tık: sıfırla")

    def set_level(self, level: int) -> None:
        if level != self.level:
            self.level = level
            self.update()

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.started.emit(self.slot)
        elif event.button() == Qt.MouseButton.RightButton:
            self.timer.reset()
            self.update()

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        circle = QRectF(8, 6, 60, 60)
        remaining, ready = self.timer.remaining, self.timer.just_ready
        color = QColor(theme.GOOD if ready or not remaining else theme.ACCENT)

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(theme.GOOD) if ready else QColor(theme.SURFACE_HI))
        painter.drawEllipse(circle)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(QColor(theme.BORDER), 4))
        painter.drawEllipse(circle)
        painter.setPen(QPen(color, 4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        if remaining:
            painter.drawArc(circle, 90 * 16, int(self.timer.fraction * 360 * 16))
        elif self.level or ready:
            painter.drawEllipse(circle)

        painter.setPen(QColor(theme.BG) if ready else QColor(theme.TEXT))
        font = QFont(self.font())
        font.setPixelSize(20)
        font.setBold(True)
        painter.setFont(font)
        label = self.slot
        if remaining:
            label = f"{remaining:.1f}" if remaining < 10 else f"{remaining:.0f}"
        painter.drawText(circle, Qt.AlignmentFlag.AlignCenter, label)

        font.setPixelSize(11)
        font.setBold(ready)
        painter.setFont(font)
        painter.setPen(QColor(theme.GOOD if ready else theme.MUTED))
        caption = "HAZIR!" if ready else (
            f"{self.slot} · Sv {self.level}" if self.level else f"{self.slot} · Sv –")
        painter.drawText(QRectF(0, 72, 76, 20), Qt.AlignmentFlag.AlignCenter, caption)


class CsChart(QWidget):
    """Her dakikada kazanılan CS (çubuk) ve hedef (kesikli çizgi)."""

    LEFT, RIGHT, TOP, BOTTOM = 26, 8, 20, 20

    def __init__(self) -> None:
        super().__init__()
        self.setMinimumHeight(150)
        self.setMouseTracking(True)
        self._values: list[int | None] = []
        self._target = 0.0
        self._hover = -1

    def set_data(self, values: list[int | None], target: float) -> None:
        if (values, target) == (self._values, self._target):
            return
        self._values, self._target = list(values), target
        known = [v for v in values if v is not None]
        self.setAccessibleName("Dakika bazında CS grafiği")
        self.setAccessibleDescription(", ".join(
            f"{i + 1}. dakika: {'veri yok' if v is None else v}" for i, v in enumerate(values)))
        self._max = max([10, target * 1.2, *known])
        self.update()

    def _slot_width(self) -> float:
        return (self.width() - self.LEFT - self.RIGHT) / max(10, len(self._values))

    def mouseMoveEvent(self, event) -> None:
        index = int((event.position().x() - self.LEFT) // self._slot_width())
        if not 0 <= index < len(self._values):
            index = -1
        if index != self._hover:
            self._hover = index
            self.update()
        if index >= 0:
            value = self._values[index]
            QToolTip.showText(
                event.globalPosition().toPoint(),
                f"{index}:00–{index + 1}:00\n" + ("Ölçülmedi" if value is None else f"{value} CS"),
                self)
        else:
            QToolTip.hideText()

    def leaveEvent(self, _event) -> None:
        self._hover = -1
        self.update()

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        font = QFont(self.font())
        font.setPixelSize(10)
        painter.setFont(font)
        muted = QColor(theme.MUTED)
        if not self._values:
            painter.setPen(muted)
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter,
                             "Tamamlanan ilk dakikadan sonra dolar")
            return
        bottom = self.height() - self.BOTTOM
        height = bottom - self.TOP
        right = self.width() - self.RIGHT

        def y(value: float) -> float:
            return bottom - height * value / self._max

        step = 5 if self._max <= 20 else 10
        for tick in range(0, int(self._max) + 1, step):
            painter.setPen(QPen(QColor(theme.BORDER), 1))
            painter.drawLine(QPointF(self.LEFT, y(tick)), QPointF(right, y(tick)))
            painter.setPen(muted)
            painter.drawText(QRectF(0, y(tick) - 7, self.LEFT - 5, 14),
                             Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, str(tick))

        slot = self._slot_width()
        bar = max(2.0, min(20.0, slot - 2))
        label_every = 1 if slot >= 18 else 5
        for i, value in enumerate(self._values):
            x = self.LEFT + slot * i + (slot - bar) / 2
            if (i + 1) % label_every == 0:
                painter.setPen(muted)
                painter.drawText(QRectF(x - 10, bottom + 3, bar + 20, 14),
                                 Qt.AlignmentFlag.AlignCenter, str(i + 1))
            if value is None:
                painter.setPen(muted)
                painter.drawText(QRectF(x - 6, bottom - 15, bar + 12, 14),
                                 Qt.AlignmentFlag.AlignCenter, "?")
            elif value > 0:
                color = QColor(theme.SERIES)
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(color.lighter(125) if i == self._hover else color)
                top, radius = y(value), min(4.0, bar / 2)
                path = QPainterPath()
                path.addRoundedRect(QRectF(x, top, bar, bottom - top), radius, radius)
                flat = QPainterPath()  # taban köşeleri düz
                flat.addRect(QRectF(x, max(top + radius, bottom - radius), bar,
                                    min(radius, bottom - top)))
                painter.drawPath(path.united(flat))

        painter.setPen(QPen(QColor(theme.TEXT), 1, Qt.PenStyle.DashLine))
        painter.drawLine(QPointF(self.LEFT, y(self._target)), QPointF(right, y(self._target)))
        painter.setPen(muted)
        painter.drawText(QRectF(self.LEFT, 0, right - self.LEFT, 14),
                         Qt.AlignmentFlag.AlignRight, f"- - hedef {self._target:.1f} CS/dk")
