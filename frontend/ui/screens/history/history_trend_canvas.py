"""Component vẽ đồ thị xu hướng điểm số các phiên phân tích qua Matplotlib."""

from __future__ import annotations

from typing import Any

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from PyQt6.QtWidgets import QVBoxLayout, QWidget  # pylint: disable=no-name-in-module

from frontend.ui.table_models.history_table_model import dinh_dang_ngay_ngan
from frontend.ui.theme import SURFACE
from frontend.ui.theme.chart_style import (
    CHART_ACCENT,
    CHART_TEXT_MUTED,
    ap_dung_giao_dien_bieu_do,
)


def _trich_xuat_du_lieu_xu_huong(
    danh_sach_phien: list[dict[str, Any]],
) -> tuple[list[int], list[float], list[str]]:
    """Trích xuất tọa độ X, điểm Y và nhãn ngày tháng theo trật tự thời gian."""
    theo_thoi_gian = sorted(
        danh_sach_phien,
        key=lambda phien: (
            str(phien.get("started_at") or phien.get("completed_at") or ""),
            int(phien.get("id") or 0),
        ),
    )
    nhan = [
        f"#{phien.get('id', '')}\n"
        f"{dinh_dang_ngay_ngan(phien.get('started_at') or phien.get('completed_at'))}"
        for phien in theo_thoi_gian
    ]
    diem_so = [float(phien.get("total_score") or 0.0) for phien in theo_thoi_gian]
    return list(range(len(diem_so))), diem_so, nhan


class HistoryTrendCanvas(QWidget):
    """Widget nhúng FigureCanvasQTAgg vẽ biểu đồ xu hướng điểm số theo thời gian."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        ap_dung_giao_dien_bieu_do()

        self.fig = Figure(figsize=(7.5, 2.0), dpi=100)
        self.fig.patch.set_facecolor(SURFACE)
        self.canvas = FigureCanvasQTAgg(self.fig)
        self.ax = self.fig.add_subplot(111)

        bo_cuc = QVBoxLayout(self)
        bo_cuc.setContentsMargins(0, 0, 0, 0)
        bo_cuc.addWidget(self.canvas)
        self.setFixedHeight(190)

    def ve_trang_thai_trong(self, message: str) -> None:
        """Hiển thị thông điệp nhẹ nhàng ở giữa khi chưa đủ số phiên để vẽ đường."""
        self.ax.clear()
        self.ax.set_facecolor(SURFACE)
        self.ax.text(
            x=0.5,
            y=0.5,
            s=message,
            horizontalalignment="center",
            verticalalignment="center",
            transform=self.ax.transAxes,
            color=CHART_TEXT_MUTED,
            fontsize=11,
        )
        self.ax.set_xticks([])
        self.ax.set_yticks([])
        self.canvas.draw()

    def ve_bieu_do_xu_huong(self, sessions: list[dict[str, Any]]) -> None:
        """Vẽ biểu đồ đường xu hướng từ danh sách các phiên quét."""
        if len(sessions) < 2:
            self.ve_trang_thai_trong("Cần ít nhất 2 phiên phân tích để vẽ biểu đồ xu hướng")
            return

        toa_do_x, diem_so, nhan = _trich_xuat_du_lieu_xu_huong(sessions)

        self.ax.clear()
        self.ax.set_facecolor(SURFACE)

        self.ax.plot(
            toa_do_x,
            diem_so,
            color=CHART_ACCENT,
            linewidth=2.0,
            marker="o",
            markersize=5.5,
            markerfacecolor="#FFFFFF",
            markeredgecolor=CHART_ACCENT,
            markeredgewidth=2.0,
            zorder=3,
        )

        for chi_so in (0, -1):
            self.ax.annotate(
                f"{diem_so[chi_so]:.1f}",
                xy=(toa_do_x[chi_so], diem_so[chi_so]),
                xytext=(0, 7),
                textcoords="offset points",
                ha="center",
                fontsize=9,
                fontweight="semibold",
                color=CHART_ACCENT,
            )

        self.ax.set_ylim(-5, 108)
        self.ax.set_yticks([0, 25, 50, 75, 100])
        self.ax.set_xticks(toa_do_x)
        self.ax.set_xticklabels(nhan, fontsize=8)

        self.canvas.draw()
