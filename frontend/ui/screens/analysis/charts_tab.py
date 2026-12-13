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
        v_layout = QVBoxLayout(self)
        v_layout.setContentsMargins(16, 16, 16, 16)
        v_layout.setSpacing(16)

        charts_row = QHBoxLayout()
        charts_row.setSpacing(16)

        radar_panel = Panel(self)
        rp_layout = QVBoxLayout(radar_panel)
        rp_layout.setContentsMargins(12, 12, 12, 12)
        self._canvas_radar = AnalysisChartCanvas(radar_panel, width=4.8, height=3.3)
        self._canvas_radar.setMinimumHeight(290)
        rp_layout.addWidget(self._canvas_radar)

        severity_panel = Panel(self)
        sp_layout = QVBoxLayout(severity_panel)
        sp_layout.setContentsMargins(12, 12, 12, 12)
        self._canvas_severity = AnalysisChartCanvas(severity_panel, width=4.8, height=3.3)
        self._canvas_severity.setMinimumHeight(290)
        sp_layout.addWidget(self._canvas_severity)

        charts_row.addWidget(radar_panel, 1)
        charts_row.addWidget(severity_panel, 1)
        v_layout.addLayout(charts_row)

        risk_panel = Panel(self)
        rk_layout = QVBoxLayout(risk_panel)
        rk_layout.setContentsMargins(12, 12, 12, 12)
        self._canvas_top_risk = AnalysisChartCanvas(risk_panel, width=9.6, height=2.9)
        self._canvas_top_risk.setMinimumHeight(260)
        rk_layout.addWidget(self._canvas_top_risk)
        v_layout.addWidget(risk_panel)

        action_row = QHBoxLayout()
        action_row.addStretch()
        btn_save = QPushButton("Lưu ảnh biểu đồ (PNG)", self)
        btn_save.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_save.clicked.connect(self.save_chart_clicked.emit)
        action_row.addWidget(btn_save)
        v_layout.addLayout(action_row)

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
