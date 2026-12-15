"""Quản lý và nạp phông chữ kỹ thuật toàn cục cho ứng dụng Desktop PyQt6."""

from pathlib import Path
from typing import Any

from PyQt6.QtGui import QColor, QFont, QFontDatabase, QPalette  # pylint: disable=no-name-in-module
from PyQt6.QtWidgets import QApplication, QToolTip  # pylint: disable=no-name-in-module

_TRANG_THAI_PHONG: dict[str, bool] = {"registered": False}


def khoi_tao_phong_chu_ung_dung(app: Any | None = None) -> str:
    """
    Đăng ký toàn bộ phông chữ kỹ thuật từ thư mục frontend/assets/fonts/.

    Ưu tiên áp dụng Geist Mono làm phông mặc định toàn cục cho ứng dụng.
    """
    thu_muc_phong = Path(__file__).resolve().parents[2] / "assets" / "fonts"

    if not _TRANG_THAI_PHONG["registered"] and thu_muc_phong.exists():
        for tep_phong in sorted(thu_muc_phong.glob("*.ttf")):
            if "[" in tep_phong.name:
                continue
            try:
                QFontDatabase.addApplicationFont(str(tep_phong))
            except (RuntimeError, OSError):
                pass
        _TRANG_THAI_PHONG["registered"] = True

    phong_kha_dung: set[str] = set()
    try:
        phong_kha_dung = set(QFontDatabase.families())
    except (RuntimeError, OSError):
        phong_kha_dung = set()

    ho_phong_duoc_chon = "monospace"
    for ung_vien in ("Geist Mono", "JetBrains Mono", "Cascadia Mono", "Consolas"):
        if ung_vien in phong_kha_dung:
            ho_phong_duoc_chon = ung_vien
            break

    ung_dung_dich = app or QApplication.instance()
    if ung_dung_dich is not None:
        try:
            phong_toan_cuc = QFont(ho_phong_duoc_chon, 10)
            phong_toan_cuc.setStyleHint(QFont.StyleHint.Monospace)
            ung_dung_dich.setFont(phong_toan_cuc)

            bang_mau = ung_dung_dich.palette()
            bang_mau.setColor(QPalette.ColorRole.ToolTipBase, QColor("#0F172A"))
            bang_mau.setColor(QPalette.ColorRole.ToolTipText, QColor("#FFFFFF"))
            ung_dung_dich.setPalette(bang_mau)

            phong_chu_thich = QFont("Segoe UI", 10)
            phong_chu_thich.setPointSize(10)
            phong_chu_thich.setWeight(QFont.Weight.Medium)
            QToolTip.setFont(phong_chu_thich)
        except (RuntimeError, TypeError):
            pass

    return ho_phong_duoc_chon


def lay_phong_chu_code(size: int = 12) -> QFont:
    """
    Nạp phông chữ đơn cách (monospace) an toàn chống crash cho code, số dòng, đường dẫn.

    Ưu tiên nạp Geist Mono nếu có, kế tiếp JetBrains Mono -> Cascadia Mono -> Consolas.
    """
    ho_phong = khoi_tao_phong_chu_ung_dung()

    phong_chu = QFont(ho_phong)
    try:
        co_chu = int(size) if isinstance(size, (int, float)) and size > 0 else 12
    except (ValueError, TypeError):
        co_chu = 12
    phong_chu.setPointSize(co_chu)
    phong_chu.setStyleHint(QFont.StyleHint.Monospace)
    return phong_chu


__all__ = [
    "khoi_tao_phong_chu_ung_dung",
    "lay_phong_chu_code",
]
