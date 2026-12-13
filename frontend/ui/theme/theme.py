"""Module nạp stylesheet QSS, định dạng thời gian và tổng hợp Token giao diện."""

import datetime
from pathlib import Path
from typing import Any

from frontend.ui.theme import chart_style as _chart_style
from frontend.ui.theme import colors as _colors
from frontend.ui.theme import fonts as _fonts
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
    qss_path = Path(__file__).resolve().parent / "style.qss"
    if not qss_path.exists():
        return ""
    try:
        with open(qss_path, "r", encoding="utf-8") as file:
            content = file.read()
            icons_dir = Path(__file__).resolve().parents[2] / "assets" / "icons"
            chevron_path = (icons_dir / "chevron_down.png").as_posix()
            return content.replace("__CHEVRON_DOWN_PATH__", chevron_path)
    except OSError:
        return ""


def dinh_dang_ngay_gio(raw_dt: Any) -> str:
    """Định dạng chuỗi ngày giờ sang dd/MM/yyyy HH:mm hoặc —."""
    if not raw_dt:
        return "—"
    dt_str = str(raw_dt).strip()
    if not dt_str:
        return "—"
    try:
        if "T" in dt_str:
            clean_str = dt_str.split(".", maxsplit=1)[0]
            dt_obj = datetime.datetime.fromisoformat(clean_str)
            return dt_obj.strftime("%d/%m/%Y %H:%M")
        if " " in dt_str:
            clean_str = dt_str.split(".", maxsplit=1)[0]
            dt_obj = datetime.datetime.strptime(clean_str, "%Y-%m-%d %H:%M:%S")
            return dt_obj.strftime("%d/%m/%Y %H:%M")
    except (ValueError, TypeError):
        pass
    return dt_str[:16]


__all__ = [
    *_colors.__all__,
    *_fonts.__all__,
    *_chart_style.__all__,
    "dinh_dang_ngay_gio",
    "nap_tep_giao_dien_qss",
]
