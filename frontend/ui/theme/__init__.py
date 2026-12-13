"""Package chủ đề giao diện (Theme) xuất toàn bộ Token, Phông chữ, Biểu đồ và QSS."""

from frontend.ui.theme import chart_style, colors, fonts, theme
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
from frontend.ui.theme.theme import dinh_dang_ngay_gio, nap_tep_giao_dien_qss

__all__ = [
    "chart_style",
    "colors",
    "fonts",
    "theme",
    *theme.__all__,
]
