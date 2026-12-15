"""Module cấu hình thẩm mỹ đồng bộ cho biểu đồ Matplotlib."""

from typing import Any

import matplotlib as mpl

# Bảng ánh xạ 6 tiêu chí chấm điểm chất lượng mã nguồn
CRITERIA_LABELS: dict[str, str] = {
    "complexity": "Độ phức tạp & bảo trì",
    "security": "An toàn bảo mật",
    "pylint": "Quy chuẩn mã nguồn",
    "health": "Sức khỏe & Git",
    "dependency": "Thư viện & CVE",
    "malware": "Phát hiện mã độc & AST",
}

# Bảng màu chuẩn dùng cho biểu đồ
CHART_SEVERITY_COLORS: dict[str, str] = {
    "Critical": "#B42318",
    "High": "#D9622B",
    "Medium": "#C79A0A",
    "Low": "#5E7A94",
}

CHART_ACCENT: str = "#1F5FA8"
CHART_SURFACE: str = "#FFFFFF"
CHART_BORDER: str = "#D3D8DF"
CHART_GRID: str = "#E4E7EC"
CHART_TEXT_MUTED: str = "#5B6573"


def ap_dung_giao_dien_bieu_do() -> None:
    """
    Áp dụng cấu hình giao diện phẳng cho Matplotlib đồng bộ với ứng dụng Desktop.

    - Nền trắng #FFFFFF, viền trục xám nhạt #D3D8DF.
    - Bỏ viền trên (spines.top) và viền phải (spines.right).
    - Đường lưới mảnh #E4E7EC, tiêu đề căn trái (titlelocation = 'left').
    - Phông chữ monospace kỹ thuật đồng bộ toàn cục.
    """
    cau_hinh: dict[str, Any] = {
        "figure.facecolor": CHART_SURFACE,
        "axes.facecolor": CHART_SURFACE,
        "axes.edgecolor": CHART_BORDER,
        "axes.labelcolor": CHART_TEXT_MUTED,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "axes.axisbelow": True,
        "grid.color": CHART_GRID,
        "grid.linewidth": 0.8,
        "xtick.color": CHART_TEXT_MUTED,
        "ytick.color": CHART_TEXT_MUTED,
        "font.family": "monospace",
        "font.monospace": [
            "Geist Mono",
            "JetBrains Mono",
            "Cascadia Mono",
            "Consolas",
            "monospace",
        ],
        "font.size": 10,
        "axes.titlesize": 11,
        "axes.titleweight": "semibold",
        "axes.titlelocation": "left",
        "legend.frameon": False,
    }
    mpl.rcParams.update(cau_hinh)


__all__ = [
    "CRITERIA_LABELS",
    "CHART_SEVERITY_COLORS",
    "CHART_ACCENT",
    "CHART_SURFACE",
    "CHART_BORDER",
    "CHART_GRID",
    "CHART_TEXT_MUTED",
    "ap_dung_giao_dien_bieu_do",
]
