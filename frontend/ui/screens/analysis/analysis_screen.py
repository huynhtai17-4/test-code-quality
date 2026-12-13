"""Màn hình Phân tích chi tiết chất lượng mã nguồn (AnalysisView)."""

from __future__ import annotations

import re
from typing import Any

from PyQt6.QtCore import QSortFilterProxyModel, Qt, pyqtSignal  # pylint: disable=no-name-in-module
from PyQt6.QtWidgets import (  # pylint: disable=no-name-in-module
    QFileDialog,
    QPushButton,
    QScrollArea,
    QStackedLayout,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from frontend.ui.table_models.file_summary_table_model import FileSummaryTableModel
from frontend.ui.components.empty_state import EmptyState
from frontend.ui.components.inline_notice import InlineNotice
from frontend.ui.components.page_header import PageHeader
from frontend.ui.screens.analysis.charts_tab import AnalysisChartsTab
from frontend.ui.screens.analysis.files_tab import AnalysisFilesTab
from frontend.ui.screens.analysis.overview_tab import AnalysisOverviewTab
from frontend.ui.screens.analysis.report_helper import ghep_noi_bao_cao_html, trich_xuat_chi_so_phien
from frontend.ui.screens.analysis.scanning_block import AnalysisScanningBlock
from frontend.ui.screens.analysis.score_block import AnalysisScoreBlock
from frontend.viewmodel.analysis_viewmodel import AnalysisViewModel


# pylint: disable=too-many-instance-attributes
class AnalysisView(QWidget):
    """Màn hình Phân tích chất lượng mã nguồn chuyên sâu (AnalysisView)."""

    analysis_completed = pyqtSignal(dict)
    switch_to_issues = pyqtSignal(int)
    status_message = pyqtSignal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._project_id: int | None = None
        self._project_name: str = "Chưa chọn dự án"
        self._session_id: int | None = None
        self._current_data: dict[str, Any] = {}

        self._viewmodel = AnalysisViewModel(self)
        self._viewmodel.analysis_progress.connect(self._on_analysis_progress)
        self._viewmodel.analysis_finished.connect(self._on_analysis_finished)
        self._viewmodel.analysis_failed.connect(self._on_analysis_failed)
        self._viewmodel.status_message.connect(self.status_message.emit)
        self._viewmodel.error_occurred.connect(self._on_analysis_failed)

        self._header = PageHeader(self._project_name, "Chưa có dữ liệu phân tích", self)
        self._btn_export_html = QPushButton("Xuất báo cáo", self)
        self._btn_reanalyze = QPushButton("Bắt đầu phân tích", self)
        self._notice = InlineNotice(parent=self)
        self._score_stack = QStackedLayout()
        self._tab_widget = QTabWidget(self)

        self._score_block = AnalysisScoreBlock(self)
        self._scanning_block = AnalysisScanningBlock(self)
        self._overview_tab = AnalysisOverviewTab(self)
        self._files_tab = AnalysisFilesTab(self)
        self._charts_tab = AnalysisChartsTab(self)

        self._file_table_model = FileSummaryTableModel([], self)
        self._proxy_model = QSortFilterProxyModel(self)
        self._proxy_model.setSourceModel(self._file_table_model)
        self._files_tab.set_model(self._proxy_model)

        self._thiet_lap_giao_dien()

    @property
    def session_id(self) -> int | None:
        """Trả về mã phiên phân tích hiện đang hiển thị."""
        return self._session_id

    def _thiet_lap_giao_dien(self) -> None:
        """Khởi tạo bố cục cuộn dọc và gắn các component con."""
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(0, 0, 0, 0)

        scroll_area = QScrollArea(self)
        scroll_area.setWidgetResizable(True)
        content_widget = QWidget()
        layout = QVBoxLayout(content_widget)
        layout.setContentsMargins(32, 28, 32, 28)
        layout.setSpacing(20)

        self._btn_export_html.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_export_html.clicked.connect(self._on_export_html_report)
        self._btn_reanalyze.setProperty("role", "primary")
        self._btn_reanalyze.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_reanalyze.clicked.connect(self.bat_dau_phan_tich)
        self._header.them_nut_hanh_dong(self._btn_export_html)
        self._header.them_nut_hanh_dong(self._btn_reanalyze)
        layout.addWidget(self._header)

        self._notice.hide()
        layout.addWidget(self._notice)

        empty = EmptyState(
            "Dự án này chưa được phân tích",
            "Bấm 'Bắt đầu phân tích' để kiểm tra toàn diện chất lượng, quy chuẩn PEP8 và an toàn mã nguồn.",
            "Bắt đầu phân tích",
            self,
        )
        empty.action_clicked.connect(self.bat_dau_phan_tich)

        for widget in (self._score_block, self._scanning_block, empty):
            self._score_stack.addWidget(widget)
        stack_container = QWidget(content_widget)
        stack_container.setLayout(self._score_stack)
        layout.addWidget(stack_container)

        self._tab_widget.addTab(self._overview_tab, "Tổng quan")
        self._tab_widget.addTab(self._files_tab, "Theo tệp tin")
        self._tab_widget.addTab(self._charts_tab, "Biểu đồ")
        layout.addWidget(self._tab_widget, stretch=1)

        self._scanning_block.cancel_requested.connect(self._viewmodel.huy_phan_tich)
        self._overview_tab.jump_to_issues_requested.connect(self._on_jump_to_issues)
        self._charts_tab.save_chart_clicked.connect(self._save_charts_image)

        self._set_view_mode("empty")
        scroll_area.setWidget(content_widget)
        root_layout.addWidget(scroll_area)

    def _set_view_mode(self, mode: str) -> None:
        """Đồng bộ hiển thị giữa 3 trạng thái: results (0), scanning (1), empty (2)."""
        self._score_stack.setCurrentIndex({"results": 0, "scanning": 1, "empty": 2}[mode])
        is_results = mode == "results"
        self._tab_widget.setVisible(is_results)
        self._btn_export_html.setVisible(is_results)
        if mode in ("empty", "results"):
            self._btn_reanalyze.setText("Phân tích lại" if is_results else "Bắt đầu phân tích")
        self._btn_reanalyze.show()

    def dat_du_an_phan_tich(self, project: dict[str, Any]) -> None:
        """Thiết lập thông tin dự án mục tiêu cho màn hình phân tích."""
        self._project_id = project.get("id")
        self._project_name = project.get("name") or "Dự án không tên"
        self._header.dat_tieu_de(self._project_name)
        self._header.dat_phu_de(
            f"Mã dự án #{self._project_id} · Đường dẫn: {project.get('path', '—')}"
        )
        latest_session = project.get("latest_session")
        if isinstance(latest_session, dict) and latest_session:
            self.nap_du_lieu_phien(latest_session)
            return
        self._session_id = None
        self._current_data = {}
        self._set_view_mode("empty")

    def nap_du_lieu_phien(self, data: dict[str, Any]) -> None:
        """Nạp dữ liệu phiên phân tích vào các components giao diện."""
        if not data:
            return
        metrics = trich_xuat_chi_so_phien(data)
        self._current_data = data
        raw_sid = metrics["session_id"]
        self._session_id = int(raw_sid) if raw_sid is not None else None

        # Chuyển sang giao diện kết quả và đồng bộ dữ liệu lên khối điểm, 3 tab và model tệp tin
        self._notice.hide()
        self._set_view_mode("results")
        self._score_block.cap_nhat_khoi_diem_so(
            metrics["total_score"], metrics["grade"], metrics["quality_score"],
            metrics["security_score"], metrics["crit_scores"],
        )
        self._overview_tab.cap_nhat_nhan_muc_do_loi(metrics["sev_dist"])
        self._overview_tab.cap_nhat_so_luong_tong_quan(
            metrics["total_files"], metrics["total_loc"], metrics["total_issues"]
        )
        self._overview_tab.cap_nhat_nhan_xet_ai(metrics["session_review"])
        self._file_table_model.nap_danh_sach_tep(metrics["all_files"])
        self._charts_tab.ve_tat_ca_bieu_do(
            metrics["crit_scores"],
            metrics["top_files"],
            metrics["sev_dist"],
        )

    def bat_dau_phan_tich(self) -> None:
        """Khởi động luồng phân tích bất đồng bộ cho dự án hiện tại."""
        if not self._project_id:
            self._notice.hien_thi_thong_bao(
                "Vui lòng chọn một dự án trước khi phân tích.", notice_type="warning"
            )
            return
        self._set_view_mode("scanning")
        self._scanning_block.reset()
        self.status_message.emit(f"Bắt đầu phân tích dự án '{self._project_name}'...")
        self._viewmodel.bat_dau_phan_tich(self._project_id)

    def _on_analysis_progress(self, msg: str, pct: int) -> None:
        """Cập nhật giao diện theo từng bước phân tích."""
        self._scanning_block.cap_nhat_tien_trinh_quet(msg, pct)

    def _on_analysis_finished(self, response: dict[str, Any]) -> None:
        """Xử lý kết quả phân tích hoàn tất từ Backend."""
        data = response.get("data", response)
        self.nap_du_lieu_phien(data)
        self.analysis_completed.emit(data)
        self.status_message.emit("Hoàn thành phân tích dự án thành công!")

    def _on_analysis_failed(self, error_msg: str) -> None:
        """Xử lý khi tiến trình phân tích gặp lỗi."""
        self._set_view_mode("empty")
        self._notice.hien_thi_thong_bao(
            f"Phân tích thất bại: {error_msg}", notice_type="error", action_text="Thử lại"
        )
        self.status_message.emit("Phân tích thất bại.")

    def _on_jump_to_issues(self) -> None:
        """Phát tín hiệu chuyển tab sang màn hình Issues."""
        if self._session_id:
            self.switch_to_issues.emit(int(self._session_id))
        else:
            self.status_message.emit("Chưa có phiên phân tích để xem lỗi.")

    def _save_charts_image(self) -> None:
        """Hộp thoại lưu ảnh biểu đồ PNG."""
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Lưu biểu đồ phân tích", "analysis_chart.png", "Ảnh PNG (*.png)"
        )
        radar_canvas = self._charts_tab.lay_khung_bieu_do_radar()
        if file_path and radar_canvas:
            ok = radar_canvas.luu_anh_bieu_do(file_path)
            self.status_message.emit(
                f"Đã lưu biểu đồ thành công: {file_path}" if ok else "Lưu biểu đồ thất bại."
            )

    def _on_export_html_report(self) -> None:
        """Hộp thoại lưu báo cáo HTML độc lập chuẩn kỹ thuật."""
        safe_name = re.sub(r"[^\w\-]", "_", self._project_name.lower())
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Xuất báo cáo HTML", f"bao_cao_{safe_name}.html", "Trang web HTML (*.html)"
        )
        if file_path:
            self._viewmodel.luu_tep_bao_cao_html(file_path, self.tao_bao_cao_html())

    def tao_bao_cao_html(self) -> str:
        """Tạo mã nguồn HTML báo cáo kỹ thuật hoàn chỉnh độc lập."""
        radar = self._charts_tab.lay_khung_bieu_do_radar()
        risk = self._charts_tab.lay_khung_bieu_do_top_tep()
        crit_high = self._viewmodel.gom_loi_nghiem_trong_va_cao(
            self._session_id, self._current_data
        )
        return ghep_noi_bao_cao_html(
            self._project_name,
            self._session_id,
            self._current_data,
            radar.chuyen_sang_anh_base64() if radar else "",
            risk.chuyen_sang_anh_base64() if risk else "",
            crit_high,
            self._overview_tab.lay_thong_ke_hien_thi(),
        )


AnalysisScreen = AnalysisView
