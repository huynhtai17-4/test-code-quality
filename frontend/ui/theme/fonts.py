"""Quản lý và nạp phông chữ kỹ thuật toàn cục cho ứng dụng Desktop PyQt6."""

from pathlib import Path
from typing import Any

from PyQt6.QtGui import QColor, QFont, QFontDatabase, QPalette  # pylint: disable=no-name-in-module
from PyQt6.QtWidgets import QApplication, QToolTip  # pylint: disable=no-name-in-module

_FONT_STATE: dict[str, bool] = {"registered": False}


def khoi_tao_phong_chu_ung_dung(app: Any | None = None) -> str:
    """
    Đăng ký toàn bộ phông chữ kỹ thuật từ thư mục frontend/assets/fonts/.

    Ưu tiên áp dụng Geist Mono làm phông mặc định toàn cục cho ứng dụng.
    """
    fonts_dir = Path(__file__).resolve().parents[2] / "assets" / "fonts"

    if not _FONT_STATE["registered"] and fonts_dir.exists():
        for font_file in sorted(fonts_dir.glob("*.ttf")):
            if "[" in font_file.name:
                continue
            try:
                QFontDatabase.addApplicationFont(str(font_file))
            except (RuntimeError, OSError):
                pass
        _FONT_STATE["registered"] = True

    available: set[str] = set()
    try:
        available = set(QFontDatabase.families())
    except (RuntimeError, OSError):
        available = set()

    chosen_family = "monospace"
    for candidate in ("Geist Mono", "JetBrains Mono", "Cascadia Mono", "Consolas"):
        if candidate in available:
            chosen_family = candidate
            break

    target_app = app or QApplication.instance()
    if target_app is not None:
        try:
            global_font = QFont(chosen_family, 10)
            global_font.setStyleHint(QFont.StyleHint.Monospace)
            target_app.setFont(global_font)

            pal = target_app.palette()
            pal.setColor(QPalette.ColorRole.ToolTipBase, QColor("#0F172A"))
            pal.setColor(QPalette.ColorRole.ToolTipText, QColor("#FFFFFF"))
            target_app.setPalette(pal)

            tip_font = QFont("Segoe UI", 10)
            tip_font.setPointSize(10)
            tip_font.setWeight(QFont.Weight.Medium)
            QToolTip.setFont(tip_font)
        except (RuntimeError, TypeError):
            pass

    return chosen_family


def lay_phong_chu_code(size: int = 12) -> QFont:
    """
    Nạp phông chữ đơn cách (monospace) an toàn chống crash cho code, số dòng, đường dẫn.

    Ưu tiên nạp Geist Mono nếu có, kế tiếp JetBrains Mono -> Cascadia Mono -> Consolas.
    """
    font_family = khoi_tao_phong_chu_ung_dung()

    font = QFont(font_family)
    try:
        point_size = int(size) if isinstance(size, (int, float)) and size > 0 else 12
    except (ValueError, TypeError):
        point_size = 12
    font.setPointSize(point_size)
    font.setStyleHint(QFont.StyleHint.Monospace)
    return font


__all__ = [
    "khoi_tao_phong_chu_ung_dung",
    "lay_phong_chu_code",
]
