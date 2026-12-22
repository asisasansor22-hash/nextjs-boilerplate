"""Koyu tema: renkler ve Qt stil sayfası."""

BG = "#0e141b"
SURFACE = "#161e28"
SURFACE_HI = "#1f2a37"
BORDER = "#2b3847"
TEXT = "#e8edf2"
MUTED = "#93a1b1"
ACCENT = "#c8a557"
SERIES = "#3987e5"  # grafik çubukları
GOOD = "#3fb27f"
WARN = "#e0a03c"
BAD = "#e0646a"

QSS = f"""
* {{ font-family: "Segoe UI", "Inter", sans-serif; font-size: 12px; color: {TEXT}; }}
#root {{ background: {BG}; border: 1px solid {BORDER}; border-radius: 10px; }}
#header {{ background: {SURFACE}; border-top-left-radius: 9px; border-top-right-radius: 9px; }}
#title {{ font-weight: 600; font-size: 13px; }}
QToolTip {{ background: {SURFACE_HI}; color: {TEXT}; border: 1px solid {BORDER}; padding: 4px; }}
#headerButton {{ background: transparent; border: none; border-radius: 4px; font-size: 14px;
    min-width: 24px; min-height: 24px; color: {MUTED}; }}
#headerButton:hover {{ background: {SURFACE_HI}; color: {TEXT}; }}
QTabWidget::pane {{ border: none; }}
QTabBar {{ background: transparent; }}
QTabBar::tab {{ background: transparent; color: {MUTED}; padding: 7px 9px; border: none;
    border-bottom: 2px solid transparent; }}
QTabBar::tab:selected {{ color: {TEXT}; border-bottom: 2px solid {ACCENT}; }}
QTabBar::tab:hover {{ color: {TEXT}; }}
QScrollArea, #page {{ background: transparent; border: none; }}
#card {{ background: {SURFACE}; border: 1px solid {BORDER}; border-radius: 8px; }}
#muted {{ color: {MUTED}; }}
#section {{ font-weight: 600; font-size: 12px; color: {ACCENT}; }}
#value {{ font-size: 18px; font-weight: 600; }}
QPushButton {{ background: {SURFACE_HI}; border: 1px solid {BORDER}; border-radius: 6px;
    padding: 5px 10px; }}
QPushButton:hover {{ border-color: {ACCENT}; }}
QPushButton:disabled {{ color: {MUTED}; }}
QComboBox, QDoubleSpinBox {{ background: {SURFACE_HI}; border: 1px solid {BORDER};
    border-radius: 6px; padding: 4px 8px; }}
QComboBox:disabled {{ color: {MUTED}; }}
QComboBox QAbstractItemView {{ background: {SURFACE_HI}; selection-background-color: {BORDER}; }}
QSlider::groove:horizontal {{ height: 4px; background: {BORDER}; border-radius: 2px; }}
QSlider::handle:horizontal {{ width: 14px; margin: -5px 0; border-radius: 7px; background: {ACCENT}; }}
QScrollBar:vertical {{ width: 8px; background: transparent; }}
QScrollBar::handle:vertical {{ background: {BORDER}; border-radius: 4px; min-height: 24px; }}
QScrollBar::add-line, QScrollBar::sub-line, QScrollBar::add-page, QScrollBar::sub-page {{
    background: none; border: none; height: 0; }}
QMenu {{ background: {SURFACE_HI}; border: 1px solid {BORDER}; }}
QMenu::item {{ padding: 5px 18px; }}
QMenu::item:selected {{ background: {BORDER}; }}
"""
