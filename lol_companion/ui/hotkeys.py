"""Genel kısayollar: Windows'un resmî RegisterHotKey işlevi.

Klavye dinleme kancası (hook) kurulmaz ve oyuna hiçbir tuş gönderilmez.
"""

from __future__ import annotations

import logging
import sys

from PySide6.QtCore import QAbstractNativeEventFilter, QCoreApplication, QObject, Signal

log = logging.getLogger(__name__)

HOTKEYS = {  # eylem -> (sanal tuş kodu, görünen ad); hepsi Ctrl+Shift ile
    "toggle": (ord("H"), "Ctrl+Shift+H"),
    "lock": (ord("L"), "Ctrl+Shift+L"),
    "Q": (ord("1"), "Ctrl+Shift+1"),
    "W": (ord("2"), "Ctrl+Shift+2"),
    "E": (ord("3"), "Ctrl+Shift+3"),
    "R": (ord("4"), "Ctrl+Shift+4"),
}
_WM_HOTKEY = 0x0312
_MODIFIERS = 0x0002 | 0x0004 | 0x4000  # Ctrl | Shift | tekrar yok
_BASE_ID = 0x4C43


class _Filter(QAbstractNativeEventFilter):
    def __init__(self, owner: GlobalHotkeys):
        super().__init__()
        self._owner = owner

    def nativeEventFilter(self, event_type, message):
        if bytes(event_type) in (b"windows_generic_MSG", b"windows_dispatcher_MSG"):
            from ctypes import wintypes

            msg = wintypes.MSG.from_address(int(message))
            if msg.message == _WM_HOTKEY and self._owner.handle(int(msg.wParam)):
                return True, 0
        return False, 0


class GlobalHotkeys(QObject):
    triggered = Signal(str)

    def __init__(self, parent: QObject | None = None):
        super().__init__(parent)
        self.failed: list[str] = []
        self._ids: dict[int, str] = {}
        self._filter: _Filter | None = None
        if sys.platform != "win32":
            self.failed = [label for _vk, label in HOTKEYS.values()]
            return
        import ctypes

        self._user32 = ctypes.WinDLL("user32", use_last_error=True)
        for offset, (action, (vk, label)) in enumerate(HOTKEYS.items()):
            if self._user32.RegisterHotKey(None, _BASE_ID + offset, _MODIFIERS, vk):
                self._ids[_BASE_ID + offset] = action
            else:
                self.failed.append(label)
                log.warning("Kısayol kaydedilemedi: %s", label)
        self._filter = _Filter(self)
        QCoreApplication.instance().installNativeEventFilter(self._filter)

    def handle(self, hotkey_id: int) -> bool:
        action = self._ids.get(hotkey_id)
        if action:
            self.triggered.emit(action)
        return action is not None

    def close(self) -> None:
        if self._filter is not None:
            for hotkey_id in self._ids:
                self._user32.UnregisterHotKey(None, hotkey_id)
            QCoreApplication.instance().removeNativeEventFilter(self._filter)
            self._filter = None
