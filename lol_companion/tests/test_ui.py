import sys
import time

import fake_ddragon
import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QLabel

from database.storage import Storage
from services import live_client
from services.demo import DemoSource
from ui.overlay import OverlayWindow


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


def spin(app, until, timeout=8):
    end = time.monotonic() + timeout
    while not until():
        assert time.monotonic() < end, "zaman aşımı"
        app.processEvents()
        time.sleep(0.01)


def labels(widget):
    return "\n".join(label.text() for label in widget.findChildren(QLabel) if not label.isHidden())


@pytest.fixture
def make(app, tmp_path, monkeypatch):
    windows = []

    def factory(demo, offline=False, live=None):
        dragon = fake_ddragon.load(tmp_path / "dd", monkeypatch)
        if offline:
            monkeypatch.setattr(type(dragon), "_download",
                                lambda *_: (_ for _ in ()).throw(OSError("ağ yok")))

        def not_running(_self):
            raise live_client.GameNotRunning

        monkeypatch.setattr(live_client.LiveClient, "fetch", live or not_running)
        window = OverlayWindow(Storage(tmp_path / "db.sqlite"), dragon, demo=demo)
        windows.append(window)
        window.show()
        return window

    yield factory
    for window in windows:
        window.close()


def test_live_flow(app, make):
    w = make(demo=True)
    spin(app, lambda: w._snap and w._details.get("Ahri") and w._details.get("Zed"))
    assert w.match.tiles["kda"].value.text() == "4/1/3"
    assert w.farm.total.value.text() == "54"
    assert w.build.champion.currentData() == "Ahri" and not w.build.champion.isEnabled()
    assert w.counter.opponent.currentData() == "Zed"
    counter = labels(w.counter)
    assert "Sıçra" in counter and "300 sn" in counter and "9 / 8 / 7 / 6 / 5 sn" in counter
    assert "Örnek ipucu ." in counter or "Örnek ipucu" in counter
    # Q: 7 sn taban, 20 yetenek hızı
    assert w.skills.spins["Q"].value() == pytest.approx(5.8)
    w.skills.start("Q")
    assert w.skills.buttons["Q"].timer.running
    assert not w.skills.buttons["W"].timer.running
    # Çizim kodu da çalışsın: çalışan sayaç, hazır uyarısı, grafik.
    w.skills.buttons["E"].timer.start(0.001)
    for i in range(w.tabs.count()):
        w.tabs.setCurrentIndex(i)
        assert not w.grab().isNull()
    assert w._storage.recent_matches() == []  # demo geçmişe yazılmaz


def test_idle_manual_selection_and_window_controls(app, make):
    w = make(demo=False)
    spin(app, lambda: w._data)
    w.build.champion.setCurrentIndex(w.build.champion.findData("Jinx"))
    w.counter.opponent.setCurrentIndex(w.counter.opponent.findData("Vayne"))
    assert "Kritik nişancı" in labels(w.build) and "Jinx – Vayne" in labels(w.counter)

    height = w.height()
    w.toggle_compact()
    assert w.height() < 120 and not w.tabs.isVisible()
    w.toggle_compact()
    assert w.height() == height
    w.toggle_lock()
    assert w.windowFlags() & Qt.WindowType.WindowTransparentForInput and w.isVisible()
    w.toggle_lock()
    assert not w.windowFlags() & Qt.WindowType.WindowTransparentForInput
    w.settings.opacity_changed.emit(50)
    assert w._storage.get_setting("opacity") == 50


def test_match_recorded_then_ends(app, make):
    source, running = DemoSource(), [True]

    def fetch(_self):
        if not running[0]:
            raise live_client.GameNotRunning
        return source.fetch()

    w = make(demo=False, live=fetch)
    spin(app, lambda: w._snap and w._data)
    running[0] = False
    spin(app, lambda: w._snap is None)
    assert w._storage.recent_matches()[0]["champion"] == "Ahri"
    assert "4/1/3" in labels(w.farm)
    assert w.build.champion.isEnabled()


def test_offline_keeps_live_data(app, make):
    w = make(demo=True, offline=True)
    spin(app, lambda: w._snap and "indirilemedi" in w.settings.data_status.text())
    assert w.match.tiles["cs"].value.text() == "54"
    assert "indirilemedi" in labels(w.build)


@pytest.mark.skipif(sys.platform != "win32", reason="yalnızca Windows")
def test_windows_hotkey_reaches_overlay(app, make):
    import ctypes

    from ui.hotkeys import _BASE_ID, _WM_HOTKEY

    w = make(demo=True)
    spin(app, lambda: w._snap and w._details.get("Ahri"))
    assert w.hotkeys.failed == []
    thread = ctypes.windll.kernel32.GetCurrentThreadId()
    assert ctypes.windll.user32.PostThreadMessageW(thread, _WM_HOTKEY, _BASE_ID + 2, 0)  # Q
    spin(app, lambda: w.skills.buttons["Q"].timer.running)


def test_trainer_runs_and_saves(app, make):
    w = make(demo=True)
    spin(app, lambda: w._snap)
    assert "77" in w.farm.damage_text.text()
    w.farm.trainer_requested.emit()
    trainer = w.trainer
    assert trainer.isVisible() and trainer.damage.value() == 77
    trainer.start()
    trainer.arena.game.minions[0].hp = 10
    assert not trainer.grab().isNull()
    trainer.arena.clicked.emit(0)
    assert trainer.arena.game.hits == 1
    while not trainer.arena.game.finished:
        trainer.arena.game.advance(0.05)
    trainer._tick()
    assert "Bitti" in trainer.score.text() and trainer.start_button.isEnabled()
    assert w._storage.best_training("Kolay") == pytest.approx(1 / 30)
