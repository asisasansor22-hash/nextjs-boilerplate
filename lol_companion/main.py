"""LoL Companion giriş noktası."""

from __future__ import annotations

import argparse
import logging
import sys
from logging.handlers import RotatingFileHandler


def main() -> int:
    if sys.version_info < (3, 12):
        print("Python 3.12 veya üzeri gerekli.", file=sys.stderr)
        return 1

    from PySide6.QtCore import QLockFile
    from PySide6.QtWidgets import QApplication, QMessageBox

    import config
    from database.storage import Storage
    from services.champion_data import DataDragon
    from ui.overlay import OverlayWindow

    parser = argparse.ArgumentParser(description=config.APP_NAME)
    parser.add_argument("--demo", action="store_true",
                        help="oyun olmadan, yapay maç verisiyle arayüzü dener")
    args = parser.parse_args()

    home = config.data_dir()
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        handlers=[RotatingFileHandler(home / "app.log", maxBytes=500_000, backupCount=1,
                                      encoding="utf-8")],
    )

    app = QApplication(sys.argv[:1])
    app.setApplicationName(config.APP_NAME)
    app.setQuitOnLastWindowClosed(False)

    lock = QLockFile(str(home / "app.lock"))
    if not lock.tryLock(100):
        QMessageBox.information(None, config.APP_NAME, "Uygulama zaten çalışıyor (bildirim alanına bak).")
        return 0

    storage = Storage(home / "companion.db")
    window = OverlayWindow(storage, DataDragon(home / "ddragon"), demo=args.demo)
    window.show()
    try:
        return app.exec()
    finally:
        storage.close()
        lock.unlock()


if __name__ == "__main__":
    raise SystemExit(main())
