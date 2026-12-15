"""Màn hình Phân tích chi tiết chất lượng mã nguồn (AnalysisView)."""

from __future__ import annotations

import re
from typing import Any

from PyQt6.QtCore import QSortFilterProxyModel, Qt, pyqtSignal  # pylint: disable=no-name-in-module
from PyQt6.QtWidgets import (  # pylint: disable=no-name-in-module
    QFileDialog,
    QFrame,
    QPushButton,
    QScrollArea,
    QSizePolicy,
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
        self._viewmodel.analysis_progress.connect(self._khi_co_tien_trinh_phan_tich)
        self._viewmodel.analysis_finished.connect(self._khi_phan_tich_hoan_tat)
        self._viewmodel.analysis_failed.connect(self._khi_phan_tich_that_bai)
        self._viewmodel.status_message.connect(self.status_message.emit)
        self._viewmodel.error_occurred.connect(self._khi_phan_tich_that_bai)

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
        bo_cuc_goc = QVBoxLayout(self)
        bo_cuc_goc.setContentsMargins(0, 0, 0, 0)

        vung_cuon = QScrollArea(self)
        vung_cuon.setWidgetResizable(True)
        vung_cuon.setFrameShape(QFrame.Shape.NoFrame)
        vung_cuon.verticalScrollBar().setSingleStep(18)
        widget_noi_dung = QWidget()
        bo_cuc = QVBoxLayout(widget_noi_dung)
        bo_cuc.setContentsMargins(32, 28, 32, 28)
        bo_cuc.setSpacing(20)

        self._btn_export_html.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_export_html.clicked.connect(self._khi_xuat_bao_cao_html)
        self._btn_reanalyze.setProperty("role", "primary")
        self._btn_reanalyze.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_reanalyze.clicked.connect(self.bat_dau_phan_tich)
        self._header.them_nut_hanh_dong(self._btn_export_html)
        self._header.them_nut_hanh_dong(self._btn_reanalyze)
        bo_cuc.addWidget(self._header)

        self._notice.hide()
        bo_cuc.addWidget(self._notice)

        trang_thai_trong = EmptyState(
            "Dự án này chưa được phân tích",
            "Bấm 'Bắt đầu phân tích' để kiểm tra toàn diện chất lượng, quy chuẩn PEP8 và an toàn mã nguồn.",
            "Bắt đầu phân tích",
            self,
        )
        trang_thai_trong.action_clicked.connect(self.bat_dau_phan_tich)

        for widget_con in (self._score_block, self._scanning_block, trang_thai_trong):
            self._score_stack.addWidget(widget_con)
        khung_chong = QWidget(widget_noi_dung)
        khung_chong.setLayout(self._score_stack)
        bo_cuc.addWidget(khung_chong)

        self._tab_widget.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.MinimumExpanding
        )
        self._charts_tab.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.MinimumExpanding
        )
        self._tab_widget.addTab(self._overview_tab, "Tổng quan")
        self._tab_widget.addTab(self._files_tab, "Theo tệp tin")
        self._tab_widget.addTab(self._charts_tab, "Biểu đồ")
        bo_cuc.addWidget(self._tab_widget, stretch=1)

        self._scanning_block.cancel_requested.connect(self._viewmodel.huy_phan_tich)
        self._overview_tab.jump_to_issues_requested.connect(self._khi_chuyen_sang_loi)
        self._charts_tab.save_chart_clicked.connect(self._luu_anh_bieu_do)

        self._dat_che_do_hien_thi("empty")
        vung_cuon.setWidget(widget_noi_dung)
        bo_cuc_goc.addWidget(vung_cuon)

    def _dat_che_do_hien_thi(self, che_do: str) -> None:
        """Đồng bộ hiển thị giữa 3 trạng thái: results (0), scanning (1), empty (2)."""
        self._score_stack.setCurrentIndex({"results": 0, "scanning": 1, "empty": 2}[che_do])
        la_ket_qua = che_do == "results"
        self._tab_widget.setVisible(la_ket_qua)
        self._btn_export_html.setVisible(la_ket_qua)
        if che_do in ("empty", "results"):
            self._btn_reanalyze.setText("Phân tích lại" if la_ket_qua else "Bắt đầu phân tích")
        self._btn_reanalyze.show()

    def dat_du_an_phan_tich(self, project: dict[str, Any]) -> None:
        """Thiết lập thông tin dự án mục tiêu cho màn hình phân tích."""
        self._project_id = project.get("id")
        self._project_name = project.get("name") or "Dự án không tên"
        self._header.dat_tieu_de(self._project_name)
        self._header.dat_phu_de(
            f"Mã dự án #{self._project_id} · Đường dẫn: {project.get('path', '—')}"
        )
        phien_moi_nhat = project.get("latest_session")
        if isinstance(phien_moi_nhat, dict) and phien_moi_nhat:
            self.nap_du_lieu_phien(phien_moi_nhat)
            return
        self._session_id = None
        self._current_data = {}
        self._dat_che_do_hien_thi("empty")

    def nap_du_lieu_phien(self, data: dict[str, Any]) -> None:
        """Nạp dữ liệu phiên phân tích vào các components giao diện."""
        if not data:
            return
        chi_so = trich_xuat_chi_so_phien(data)
        self._current_data = data
        ma_phien_tho = chi_so["session_id"]
        self._session_id = int(ma_phien_tho) if ma_phien_tho is not None else None

        # Chuyển sang giao diện kết quả và đồng bộ dữ liệu lên khối điểm, 3 tab và model tệp tin
        self._notice.hide()
        self._dat_che_do_hien_thi("results")
        self._score_block.cap_nhat_khoi_diem_so(
            chi_so["total_score"], chi_so["grade"], chi_so["quality_score"],
            chi_so["security_score"], chi_so["crit_scores"],
        )
        self._overview_tab.cap_nhat_nhan_muc_do_loi(chi_so["sev_dist"])
        self._overview_tab.cap_nhat_so_luong_tong_quan(
            chi_so["total_files"], chi_so["total_loc"], chi_so["total_issues"]
        )
        self._overview_tab.cap_nhat_nhan_xet_ai(chi_so["session_review"])
        self._file_table_model.nap_danh_sach_tep(chi_so["all_files"])
        self._charts_tab.ve_tat_ca_bieu_do(
            chi_so["crit_scores"],
            chi_so["top_files"],
            chi_so["sev_dist"],
        )

    def bat_dau_phan_tich(self) -> None:
        """Khởi động luồng phân tích bất đồng bộ cho dự án hiện tại."""
        if not self._project_id:
            self._notice.hien_thi_thong_bao(
                "Vui lòng chọn một dự án trước khi phân tích.", notice_type="warning"
            )
            return
        self._dat_che_do_hien_thi("scanning")
        self._scanning_block.reset()
        self.status_message.emit(f"Bắt đầu phân tích dự án '{self._project_name}'...")
        self._viewmodel.bat_dau_phan_tich(self._project_id)

    def _khi_co_tien_trinh_phan_tich(self, thong_diep: str, phan_tram: int) -> None:
        """Cập nhật giao diện theo từng bước phân tích."""
        self._scanning_block.cap_nhat_tien_trinh_quet(thong_diep, phan_tram)

    def _khi_phan_tich_hoan_tat(self, phan_hoi: dict[str, Any]) -> None:
        """Xử lý kết quả phân tích hoàn tất từ Backend."""
        du_lieu = phan_hoi.get("data", phan_hoi)
        self.nap_du_lieu_phien(du_lieu)
        self.analysis_completed.emit(du_lieu)
        self.status_message.emit("Hoàn thành phân tích dự án thành công!")

    def _khi_phan_tich_that_bai(self, thong_bao_loi: str) -> None:
        """Xử lý khi tiến trình phân tích gặp lỗi."""
        self._dat_che_do_hien_thi("empty")
        self._notice.hien_thi_thong_bao(
            f"Phân tích thất bại: {thong_bao_loi}", notice_type="error", action_text="Thử lại"
        )
        self.status_message.emit("Phân tích thất bại.")

    def _khi_chuyen_sang_loi(self) -> None:
        """Phát tín hiệu chuyển tab sang màn hình Issues."""
        if self._session_id:
            self.switch_to_issues.emit(int(self._session_id))
        else:
            self.status_message.emit("Chưa có phiên phân tích để xem lỗi.")

    def _luu_anh_bieu_do(self) -> None:
        """Hộp thoại lưu ảnh biểu đồ PNG."""
        duong_dan_tep, _ = QFileDialog.getSaveFileName(
            self, "Lưu biểu đồ phân tích", "analysis_chart.png", "Ảnh PNG (*.png)"
        )
        khung_radar = self._charts_tab.lay_khung_bieu_do_radar()
        if duong_dan_tep and khung_radar:
            thanh_cong = khung_radar.luu_anh_bieu_do(duong_dan_tep)
            self.status_message.emit(
                f"Đã lưu biểu đồ thành công: {duong_dan_tep}"
                if thanh_cong
                else "Lưu biểu đồ thất bại."
            )

    def _khi_xuat_bao_cao_html(self) -> None:
        """Hộp thoại lưu báo cáo HTML độc lập chuẩn kỹ thuật."""
        ten_an_toan = re.sub(r"[^\w\-]", "_", self._project_name.lower())
        duong_dan_tep, _ = QFileDialog.getSaveFileName(
            self, "Xuất báo cáo HTML", f"bao_cao_{ten_an_toan}.html", "Trang web HTML (*.html)"
        )
        if duong_dan_tep:
            self._viewmodel.luu_tep_bao_cao_html(duong_dan_tep, self.tao_bao_cao_html())

    def tao_bao_cao_html(self) -> str:
        """Tạo mã nguồn HTML báo cáo kỹ thuật hoàn chỉnh độc lập."""
        bieu_do_radar = self._charts_tab.lay_khung_bieu_do_radar()
        bieu_do_rui_ro = self._charts_tab.lay_khung_bieu_do_top_tep()
        loi_nghiem_trong_cao = self._viewmodel.gom_loi_nghiem_trong_va_cao(
            self._session_id, self._current_data
        )
        return ghep_noi_bao_cao_html(
            self._project_name,
            self._session_id,
            self._current_data,
            bieu_do_radar.chuyen_sang_anh_base64() if bieu_do_radar else "",
            bieu_do_rui_ro.chuyen_sang_anh_base64() if bieu_do_rui_ro else "",
            loi_nghiem_trong_cao,
            self._overview_tab.lay_thong_ke_hien_thi(),
        )


AnalysisScreen = AnalysisView
