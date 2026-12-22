"""Ağ işlerini arka planda çalıştırıp sonucu arayüz iş parçacığına döndürür."""

from __future__ import annotations

import logging
import weakref
from collections.abc import Callable
from pathlib import Path
from typing import Any

from PySide6.QtCore import QObject, QRunnable, Qt, QThreadPool, Signal, Slot
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QLabel

from services.champion_data import DataDragon

log = logging.getLogger(__name__)


class _Job(QRunnable):
    def __init__(self, runner: BackgroundRunner, token: int, work: Callable[[], Any]):
        super().__init__()
        self._runner, self._token, self._work = runner, token, work

    def run(self) -> None:
        try:
            result, error = self._work(), None
        except Exception as exc:
            result, error = None, exc
        try:
            self._runner.finished.emit(self._token, result, error)
        except RuntimeError:
            pass  # uygulama kapanırken alıcı silinmiş olabilir


class BackgroundRunner(QObject):
    finished = Signal(int, object, object)

    def __init__(self, parent: QObject | None = None):
        super().__init__(parent)
        self._pool = QThreadPool(self)
        self._pool.setMaxThreadCount(4)
        self._callbacks: dict[int, tuple[Callable, Callable | None]] = {}
        self._next = 0
        self.finished.connect(self._dispatch, Qt.ConnectionType.QueuedConnection)

    def submit(
        self, work: Callable[[], Any], done: Callable[[Any], None],
        failed: Callable[[Exception], None] | None = None,
    ) -> None:
        self._next += 1
        self._callbacks[self._next] = (done, failed)
        self._pool.start(_Job(self, self._next, work))

    @Slot(int, object, object)
    def _dispatch(self, token: int, result: Any, error: Exception | None) -> None:
        done, failed = self._callbacks.pop(token, (None, None))
        if error is not None:
            log.info("Arka plan işi başarısız: %s", error)
            if failed:
                failed(error)
        elif done:
            done(result)

    def shutdown(self) -> None:
        self._callbacks.clear()
        self._pool.clear()
        self._pool.waitForDone(3000)


class ImageStore:
    """Data Dragon görsellerini gerektiğinde indirir ve bellekte tutar."""

    def __init__(self, runner: BackgroundRunner, ddragon: DataDragon):
        self._runner, self._ddragon = runner, ddragon
        self._pixmaps: dict[tuple[str, str, str], QPixmap] = {}
        self._waiting: dict[tuple[str, str, str], list[weakref.ref[QLabel]]] = {}

    def apply(self, label: QLabel, version: str, kind: str, name: str) -> None:
        key = (version, kind, name)
        label.setProperty("imageKey", "|".join(key))
        if key in self._pixmaps:
            self._set(label, self._pixmaps[key])
            return
        waiting = self._waiting.setdefault(key, [])
        waiting.append(weakref.ref(label))
        if len(waiting) == 1:
            self._runner.submit(
                lambda: self._ddragon.image(version, kind, name),
                lambda path: self._loaded(key, path),
                lambda _exc: self._waiting.pop(key, None),
            )

    def _loaded(self, key: tuple[str, str, str], path: Path) -> None:
        pixmap = QPixmap(str(path))
        labels = self._waiting.pop(key, [])
        if pixmap.isNull():
            return
        self._pixmaps[key] = pixmap
        for ref in labels:
            label = ref()
            try:
                # Etiket bu arada başka bir görsele geçmiş olabilir.
                if label is not None and label.property("imageKey") == "|".join(key):
                    self._set(label, pixmap)
            except RuntimeError:
                pass  # Qt nesnesi silinmiş

    @staticmethod
    def _set(label: QLabel, pixmap: QPixmap) -> None:
        ratio = label.devicePixelRatioF()
        scaled = pixmap.scaled(
            label.size() * ratio, Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        scaled.setDevicePixelRatio(ratio)
        label.setPixmap(scaled)
