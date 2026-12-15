"""Component giao diện Tab biểu đồ phân tích trực quan (AnalysisChartsTab)."""

from __future__ import annotations

from typing import Any

from PyQt6.QtCore import Qt, pyqtSignal  # pylint: disable=no-name-in-module
from PyQt6.QtWidgets import (  # pylint: disable=no-name-in-module
    QHBoxLayout,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from frontend.ui.components.chart_canvas import AnalysisChartCanvas
from frontend.ui.components.panel import Panel


class AnalysisChartsTab(QWidget):
    """Tab 3: Hiển thị 3 biểu đồ phân tích (Radar tiêu chí, Donut mức độ lỗi, Top tệp tin rủi ro)."""

    save_chart_clicked = pyqtSignal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._canvas_radar: AnalysisChartCanvas | None = None
        self._canvas_severity: AnalysisChartCanvas | None = None
        self._canvas_top_risk: AnalysisChartCanvas | None = None
        self._khoi_tao_giao_dien()

    def _khoi_tao_giao_dien(self) -> None:
        """Khởi tạo bố cục nhúng 3 canvas biểu đồ."""
        bo_cuc_doc = QVBoxLayout(self)
        bo_cuc_doc.setContentsMargins(16, 16, 16, 16)
        bo_cuc_doc.setSpacing(16)

        hang_bieu_do = QHBoxLayout()
        hang_bieu_do.setSpacing(16)

        khung_radar = Panel(self)
        bo_cuc_radar = QVBoxLayout(khung_radar)
        bo_cuc_radar.setContentsMargins(12, 12, 12, 12)
        self._canvas_radar = AnalysisChartCanvas(khung_radar, width=4.8, height=3.3)
        self._canvas_radar.setMinimumHeight(290)
        bo_cuc_radar.addWidget(self._canvas_radar)

        khung_muc_do = Panel(self)
        bo_cuc_muc_do = QVBoxLayout(khung_muc_do)
        bo_cuc_muc_do.setContentsMargins(12, 12, 12, 12)
        self._canvas_severity = AnalysisChartCanvas(khung_muc_do, width=4.8, height=3.3)
        self._canvas_severity.setMinimumHeight(290)
        bo_cuc_muc_do.addWidget(self._canvas_severity)

        hang_bieu_do.addWidget(khung_radar, 1)
        hang_bieu_do.addWidget(khung_muc_do, 1)
        bo_cuc_doc.addLayout(hang_bieu_do)

        khung_rui_ro = Panel(self)
        bo_cuc_rui_ro = QVBoxLayout(khung_rui_ro)
        bo_cuc_rui_ro.setContentsMargins(12, 12, 12, 12)
        self._canvas_top_risk = AnalysisChartCanvas(khung_rui_ro, width=9.6, height=2.9)
        self._canvas_top_risk.setMinimumHeight(260)
        bo_cuc_rui_ro.addWidget(self._canvas_top_risk)
        bo_cuc_doc.addWidget(khung_rui_ro)

        hang_hanh_dong = QHBoxLayout()
        hang_hanh_dong.addStretch()
        nut_luu = QPushButton("Lưu ảnh biểu đồ (PNG)", self)
        nut_luu.setCursor(Qt.CursorShape.PointingHandCursor)
        nut_luu.clicked.connect(self.save_chart_clicked.emit)
        hang_hanh_dong.addWidget(nut_luu)
        bo_cuc_doc.addLayout(hang_hanh_dong)

    def ve_tat_ca_bieu_do(
        self,
        crit_scores: dict[str, float],
        top_files: list[dict[str, Any]],
        sev_dist: dict[str, int] | None = None,
    ) -> None:
        """Vẽ biểu đồ đa giác, phân bố mức độ lỗi và top tệp tin rủi ro."""
        if self._canvas_radar:
            self._canvas_radar.ve_bieu_do_radar_tieu_chi(crit_scores)
        if self._canvas_severity:
            self._canvas_severity.ve_bieu_do_tron_muc_do_loi(sev_dist or {})
        if self._canvas_top_risk:
            self._canvas_top_risk.ve_bieu_do_top_tep_rui_ro(top_files)

    def lay_khung_bieu_do_radar(self) -> AnalysisChartCanvas | None:
        """Lấy tham chiếu tới canvas đa giác tiêu chí."""
        return self._canvas_radar

    def lay_khung_bieu_do_tron(self) -> AnalysisChartCanvas | None:
        """Lấy tham chiếu tới canvas phân bố mức độ lỗi."""
        return self._canvas_severity

    def lay_khung_bieu_do_top_tep(self) -> AnalysisChartCanvas | None:
        """Lấy tham chiếu tới canvas top tệp tin rủi ro."""
        return self._canvas_top_risk
