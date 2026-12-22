"""Uygulama genelindeki sabitler ve klasör yolları."""

from __future__ import annotations

import os
import sys
from pathlib import Path

APP_NAME = "LoL Companion"
APP_VERSION = "0.1.0"

LIVE_API_BASE = "https://127.0.0.1:2999/liveclientdata"
POLL_IN_GAME_SECONDS = 1.0
POLL_IDLE_SECONDS = 3.0

DDRAGON_BASE = "https://ddragon.leagueoflegends.com"
# Görünen adlar Türkçe; stat/etki ayrıştırması İngilizce açıklamalardan yapılır.
DISPLAY_LOCALE = "tr_TR"
LOGIC_LOCALE = "en_US"
HTTP_TIMEOUT = (5, 20)

SAMPLE_INTERVAL_SECONDS = 10  # oyun süresine göre veritabanına örnek yazma aralığı

ASSETS_DIR = Path(getattr(sys, "_MEIPASS", Path(__file__).parent)) / "assets"

DEFAULT_SETTINGS = {
    "opacity": 92,
    "cs_target": 7.0,
    "geometry": None,  # [x, y, genişlik, yükseklik]
    "last_champion": "",
    "last_role": "MIDDLE",
}

ROLES = {
    "TOP": "Üst",
    "JUNGLE": "Orman",
    "MIDDLE": "Orta",
    "BOTTOM": "Alt (ADC)",
    "UTILITY": "Destek",
}

RIOT_DISCLAIMER = (
    "LoL Companion isn't endorsed by Riot Games and doesn't reflect the views or "
    "opinions of Riot Games or anyone officially involved in producing or managing "
    "Riot Games properties. Riot Games, and all associated properties are trademarks "
    "or registered trademarks of Riot Games, Inc."
)


def data_dir() -> Path:
    """Kullanıcı verisi klasörü (Windows: %LOCALAPPDATA%\\LoLCompanion)."""
    override = os.environ.get("LOL_COMPANION_HOME")
    if override:
        path = Path(override)
    elif os.environ.get("LOCALAPPDATA"):
        path = Path(os.environ["LOCALAPPDATA"]) / "LoLCompanion"
    else:
        path = Path.home() / ".lol_companion"
    path.mkdir(parents=True, exist_ok=True)
    return path
