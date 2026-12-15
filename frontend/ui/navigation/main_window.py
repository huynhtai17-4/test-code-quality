"""Cửa sổ chính (MainWindow) điều phối Sidebar, 5 màn hình nghiệp vụ và trạng thái kết nối."""

from __future__ import annotations

from typing import Any

from PyQt6.QtCore import QByteArray, QSettings, QTimer  # pylint: disable=no-name-in-module
from PyQt6.QtGui import QCloseEvent  # pylint: disable=no-name-in-module
from PyQt6.QtWidgets import (  # pylint: disable=no-name-in-module
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QStackedWidget,
    QWidget,
)

from frontend import config
from frontend.network import api_service
from frontend.data.repository.workers.request_worker import RequestWorker
from frontend.ui import theme
from frontend.ui.navigation.sidebar import SidebarWidget
from frontend.ui.screens.analysis.analysis_screen import AnalysisView
from frontend.ui.screens.history.history_screen import HistoryView
from frontend.ui.screens.issues.issues_screen import IssuesView
from frontend.ui.screens.projects.projects_screen import ProjectsView
from frontend.ui.screens.settings.settings_screen import SettingsView
from frontend.viewmodel.base_viewmodel import BaseViewModel, dung_luong_nen_an_toan


class MainWindow(QMainWindow):  # pylint: disable=too-many-instance-attributes
    """Cửa sổ chính điều phối luồng làm việc giữa 5 màn hình và kết nối máy chủ."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.current_project: dict[str, Any] | None = None
        self._ping_worker: RequestWorker | None = None
        self._lich_su_can_lam_moi: bool = False
        self._loi_can_lam_moi: bool = False
        self._du_an_can_lam_moi: bool = False

        self.sidebar = SidebarWidget(self)
        self.stack = QStackedWidget(self)
        self.projects_view = ProjectsView(self)
        self.analysis_view = AnalysisView(self)
        self.issues_view = IssuesView(self)
        self.history_view = HistoryView(self)
        self.settings_view = SettingsView(self)
        self.lbl_connection = QLabel(
            f"● Đang kết nối {config.SERVER_HOST}:{config.SERVER_PORT}...", self
        )
        self.lbl_current_project = QLabel("Dự án: [Chưa chọn]", self)
        self._ping_timer = QTimer(self)

        theme.khoi_tao_phong_chu_ung_dung()
        self.setWindowTitle("Hệ thống phân tích và đánh giá chất lượng mã nguồn mở")
        self.resize(1200, 750)
        self.setMinimumSize(1100, 680)
        self._khoi_tao_giao_dien()
        self._ket_noi_tin_hieu()
        self._khoi_phuc_trang_thai_cua_so()

        self._ping_timer.timeout.connect(self.kiem_tra_ket_noi_may_chu)
        self._ping_timer.start(30000)
        self.kiem_tra_ket_noi_may_chu()

    def _khoi_tao_giao_dien(self) -> None:
        """Khởi tạo Sidebar, QStackedWidget và thanh trạng thái đáy."""
        widget_trung_tam = QWidget(self)
        widget_trung_tam.setObjectName("CentralWidget")
        self.setCentralWidget(widget_trung_tam)

        bo_cuc_chinh = QHBoxLayout(widget_trung_tam)
        bo_cuc_chinh.setContentsMargins(0, 0, 0, 0)
        bo_cuc_chinh.setSpacing(0)
        bo_cuc_chinh.addWidget(self.sidebar)

        for man_hinh in (
            self.projects_view,
            self.analysis_view,
            self.issues_view,
            self.history_view,
            self.settings_view,
        ):
            self.stack.addWidget(man_hinh)
        bo_cuc_chinh.addWidget(self.stack, 1)

        thanh_trang_thai = self.statusBar()
        thanh_trang_thai.setSizeGripEnabled(False)
        self.lbl_connection.setStyleSheet(f"color: {theme.TEXT_MUTED}; padding-left: 14px;")
        self.lbl_current_project.setStyleSheet(f"color: {theme.TEXT_MUTED}; padding-right: 18px;")
        thanh_trang_thai.addWidget(self.lbl_connection)
        thanh_trang_thai.addPermanentWidget(self.lbl_current_project)

    def _ket_noi_tin_hieu(self) -> None:
        """Liên kết luồng tín hiệu công khai giữa Sidebar và 5 màn hình."""
        self.sidebar.tab_selected.connect(self.chuyen_man_hinh)
        self.projects_view.open_analysis.connect(self.mo_man_hinh_phan_tich)
        self.projects_view.project_selected.connect(self.dat_du_an_hien_tai)
        self.analysis_view.switch_to_issues.connect(self.mo_man_hinh_loi)
        self.analysis_view.analysis_completed.connect(self._khi_phan_tich_hoan_tat)
        self.history_view.open_session_issues.connect(self.mo_man_hinh_loi)
        self.settings_view.server_config_changed.connect(self._khi_cau_hinh_may_chu_doi)
        for man_hinh in (
            self.projects_view,
            self.analysis_view,
            self.issues_view,
            self.history_view,
            self.settings_view,
        ):
            man_hinh.status_message.connect(self._hien_thi_thong_bao_trang_thai)

    def _xac_dinh_ma_phien_dich(self) -> int | None:
        """Xác định mã phiên phân tích phù hợp từ AnalysisView hoặc dự án hiện tại."""
        if self.analysis_view.session_id:
            return int(self.analysis_view.session_id)
        phien_moi_nhat = self.current_project.get("latest_session") if self.current_project else None
        if isinstance(phien_moi_nhat, dict):
            ma_tho = phien_moi_nhat.get("id") or phien_moi_nhat.get("session_id")
            return int(ma_tho) if ma_tho is not None else None
        return (
            int(phien_moi_nhat)
            if isinstance(phien_moi_nhat, (int, str)) and str(phien_moi_nhat).isdigit()
            else None
        )

    def _ten_du_an_hien_tai(self) -> str | None:
        """Trả về tên dự án hiện tại sau khi chuẩn hóa khoảng trắng."""
        ten_tho = self.current_project.get("name") if self.current_project else None
        ten_sach = str(ten_tho).strip() if ten_tho is not None else ""
        return ten_sach or None

    def chuyen_man_hinh(self, index: int) -> None:
        """Chuyển màn hình trong QStackedWidget và đồng bộ trạng thái Sidebar."""
        if not 0 <= index < self.stack.count():
            return
        self.stack.setCurrentIndex(index)
        self.sidebar.set_active_tab(index)

        # Tự động nạp lại dữ liệu khi chuyển tab hoặc sau khi có phiên phân tích mới
        if index == 0 and self._du_an_can_lam_moi:
            self._du_an_can_lam_moi = False
            self.projects_view.tai_danh_sach_du_an()
        elif index == 2:
            ma_phien_dich = self._xac_dinh_ma_phien_dich()
            if ma_phien_dich and (
                self.issues_view.session_id != ma_phien_dich or self._loi_can_lam_moi
            ):
                self._loi_can_lam_moi = False
                self.issues_view.tai_danh_sach_loi_phien(ma_phien_dich)
        elif index == 3 and self.current_project and "id" in self.current_project:
            ma_du_an = int(self.current_project["id"])
            if self.history_view.project_id != ma_du_an or self._lich_su_can_lam_moi:
                self._lich_su_can_lam_moi = False
                self.history_view.tai_lich_su_du_an(ma_du_an, self._ten_du_an_hien_tai())

    def _khi_phan_tich_hoan_tat(self, du_lieu: dict[str, Any]) -> None:
        """Cập nhật latest_session và đánh dấu các tab phụ thuộc cần làm mới."""
        if self.current_project:
            self.current_project["latest_session"] = du_lieu
        self._lich_su_can_lam_moi = True
        self._loi_can_lam_moi = True
        self._du_an_can_lam_moi = True

    def _khi_cau_hinh_may_chu_doi(self, may_chu: str, cong: int) -> None:
        """Cập nhật địa chỉ máy chủ trên giao diện và kiểm tra lại kết nối."""
        self.lbl_connection.setText(f"● Đang kết nối {may_chu}:{cong}...")
        self.lbl_connection.setStyleSheet(f"color: {theme.TEXT_MUTED}; padding-left: 14px;")
        self.sidebar.update_server_status(False, may_chu, cong)
        self.kiem_tra_ket_noi_may_chu()

    def dat_du_an_hien_tai(self, project: dict[str, Any] | None) -> None:
        """Cập nhật dự án đang hoạt động và hiển thị trên thanh trạng thái."""
        ma_cu = (
            int(self.current_project["id"])
            if self.current_project and "id" in self.current_project
            else None
        )
        ma_moi = int(project["id"]) if project and "id" in project else None
        if ma_cu != ma_moi:
            self._lich_su_can_lam_moi = False
            self._loi_can_lam_moi = False
        self.current_project = project
        ten = self._ten_du_an_hien_tai()
        self.lbl_current_project.setText(f"Dự án: {ten}" if ten else "Dự án: [Chưa chọn]")

    def mo_man_hinh_phan_tich(self, project: dict[str, Any]) -> None:
        """Chuyển sang tab Phân tích và nạp dự án được chọn."""
        self.dat_du_an_hien_tai(project)
        self.chuyen_man_hinh(1)
        self.analysis_view.dat_du_an_phan_tich(project)

    def mo_man_hinh_loi(self, session_id: int) -> None:
        """Chuyển sang tab Lỗi phát hiện và nạp danh sách lỗi của phiên."""
        self._loi_can_lam_moi = False
        self.chuyen_man_hinh(2)
        self.issues_view.tai_danh_sach_loi_phien(session_id)

    def lam_moi_man_hinh_hien_tai(self) -> None:
        """Làm mới dữ liệu cho màn hình đang hiển thị."""
        chi_so = self.stack.currentIndex()
        if chi_so == 0:
            self._du_an_can_lam_moi = False
            self.projects_view.tai_danh_sach_du_an()
        elif chi_so == 1 and self.current_project:
            self.analysis_view.dat_du_an_phan_tich(self.current_project)
        elif chi_so == 2:
            ma_phien = self.issues_view.session_id or self._xac_dinh_ma_phien_dich()
            if ma_phien:
                self._loi_can_lam_moi = False
                self.issues_view.tai_danh_sach_loi_phien(int(ma_phien))
        elif chi_so == 3:
            ma_du_an = self.history_view.project_id or (
                int(self.current_project["id"])
                if self.current_project and "id" in self.current_project
                else None
            )
            if ma_du_an:
                ten_du_an = (
                    self._ten_du_an_hien_tai()
                    if self.current_project and self.current_project.get("id") == ma_du_an
                    else None
                )
                self._lich_su_can_lam_moi = False
                self.history_view.tai_lich_su_du_an(ma_du_an, ten_du_an)
        elif chi_so == 4:
            self.settings_view.tai_cau_hinh_hien_tai()
        self._hien_thi_thong_bao_trang_thai("Đang làm mới dữ liệu...")

    def kiem_tra_ket_noi_may_chu(self) -> None:
        """Kiểm tra kết nối TCP socket tới máy chủ Backend trong luồng ngầm."""
        luong_kiem_tra = RequestWorker(api_service.kiem_tra_ket_noi_server, parent=self)
        self._ping_worker = luong_kiem_tra
        luong_kiem_tra.finished.connect(
            lambda ket_qua: self.cap_nhat_trang_thai_ket_noi(
                bool(ket_qua.get("data", False)) if isinstance(ket_qua, dict) else bool(ket_qua)
            )
        )
        luong_kiem_tra.failed.connect(lambda _loi: self.cap_nhat_trang_thai_ket_noi(False))
        luong_kiem_tra.start()

    def cap_nhat_trang_thai_ket_noi(self, is_alive: bool) -> None:
        """Cập nhật màu sắc và trạng thái kết nối trên thanh trạng thái và Sidebar."""
        may_chu, cong = config.SERVER_HOST, config.SERVER_PORT
        self.sidebar.update_server_status(is_alive, may_chu, cong)
        self.lbl_connection.setText(
            f"● Đã kết nối {may_chu}:{cong}" if is_alive else "● Mất kết nối máy chủ"
        )
        mau_sac = theme.GRADE_A if is_alive else theme.GRADE_F
        self.lbl_connection.setStyleSheet(
            f"color: {mau_sac}; font-weight: 500; padding-left: 14px;"
        )

    def _hien_thi_thong_bao_trang_thai(self, thong_bao: str) -> None:
        """Hiển thị thông báo phản hồi nhanh trên thanh trạng thái trong 3 giây."""
        self.statusBar().showMessage(thong_bao, 3000)

    def _khoi_phuc_trang_thai_cua_so(self) -> None:
        """Khôi phục vị trí và kích thước cửa sổ từ QSettings."""
        cai_dat = QSettings("CodeQualityAnalyzer", "DesktopGUI")
        hinh_hoc, trang_thai = cai_dat.value("geometry"), cai_dat.value("windowState")
        if isinstance(hinh_hoc, (bytes, QByteArray)):
            self.restoreGeometry(hinh_hoc)
        if isinstance(trang_thai, (bytes, QByteArray)):
            self.restoreState(trang_thai)

    def closeEvent(self, event: QCloseEvent) -> None:  # pylint: disable=invalid-name
        """Dừng worker ngầm và lưu lại kích thước cửa sổ trước khi đóng."""
        if self._ping_timer.isActive():
            self._ping_timer.stop()
        luong_ping = self._ping_worker
        self._ping_worker = None
        dung_luong_nen_an_toan(luong_ping, cho_ket_thuc=True)
        for viewmodel in self.findChildren(BaseViewModel):
            viewmodel.dung_khi_dong()
        cai_dat = QSettings("CodeQualityAnalyzer", "DesktopGUI")
        cai_dat.setValue("geometry", self.saveGeometry())
        cai_dat.setValue("windowState", self.saveState())
        super().closeEvent(event)
