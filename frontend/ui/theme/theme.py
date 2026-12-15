"""Module nạp stylesheet QSS, định dạng thời gian và tổng hợp Token giao diện."""

import datetime
from pathlib import Path
from typing import Any

from frontend.ui.theme import chart_style as _kieu_bieu_do
from frontend.ui.theme import colors as _mau_sac
from frontend.ui.theme import fonts as _phong_chu
from frontend.ui.theme.chart_style import (
    CHART_ACCENT,
    CHART_BORDER,
    CHART_GRID,
    CHART_SEVERITY_COLORS,
    CHART_SURFACE,
    CHART_TEXT_MUTED,
    CRITERIA_LABELS,
    ap_dung_giao_dien_bieu_do,
)
from frontend.ui.theme.colors import (
    ACCENT,
    BORDER,
    BORDER_SOFT,
    DEFAULT_WEIGHTS,
    GRADE_A,
    GRADE_B,
    GRADE_C,
    GRADE_COLORS,
    GRADE_D,
    GRADE_F,
    SEV_CRITICAL,
    SEV_HIGH,
    SEV_LOW,
    SEV_MEDIUM,
    SEVERITY_COLORS,
    SIDEBAR_WIDTH,
    STATUS_COLORS,
    STATUS_FIXED,
    STATUS_IGNORED,
    STATUS_IN_PROGRESS,
    STATUS_LABELS,
    STATUS_OPEN,
    SURFACE,
    SURFACE_ALT,
    TEXT_MAIN,
    TEXT_MUTED,
)
from frontend.ui.theme.fonts import lay_phong_chu_code, khoi_tao_phong_chu_ung_dung


def nap_tep_giao_dien_qss() -> str:
    """Nạp nội dung file stylesheet QSS cho toàn bộ ứng dụng."""
    duong_dan_qss = Path(__file__).resolve().parent / "style.qss"
    if not duong_dan_qss.exists():
        return ""
    try:
        with open(duong_dan_qss, "r", encoding="utf-8") as tep:
            noi_dung = tep.read()
            thu_muc_bieu_tuong = Path(__file__).resolve().parents[2] / "assets" / "icons"
            duong_dan_mui_ten = (thu_muc_bieu_tuong / "chevron_down.png").as_posix()
            return noi_dung.replace("__CHEVRON_DOWN_PATH__", duong_dan_mui_ten)
    except OSError:
        return ""


def dinh_dang_ngay_gio(raw_dt: Any) -> str:
    """Định dạng chuỗi ngày giờ sang dd/MM/yyyy HH:mm hoặc —."""
    if not raw_dt:
        return "—"
    chuoi_ngay = str(raw_dt).strip()
    if not chuoi_ngay:
        return "—"
    try:
        if "T" in chuoi_ngay:
            chuoi_sach = chuoi_ngay.split(".", maxsplit=1)[0]
            doi_tuong_ngay = datetime.datetime.fromisoformat(chuoi_sach)
            return doi_tuong_ngay.strftime("%d/%m/%Y %H:%M")
        if " " in chuoi_ngay:
            chuoi_sach = chuoi_ngay.split(".", maxsplit=1)[0]
            doi_tuong_ngay = datetime.datetime.strptime(chuoi_sach, "%Y-%m-%d %H:%M:%S")
            return doi_tuong_ngay.strftime("%d/%m/%Y %H:%M")
    except (ValueError, TypeError):
        pass
    return chuoi_ngay[:16]


__all__ = [
    *_mau_sac.__all__,
    *_phong_chu.__all__,
    *_kieu_bieu_do.__all__,
    "dinh_dang_ngay_gio",
    "nap_tep_giao_dien_qss",
]
