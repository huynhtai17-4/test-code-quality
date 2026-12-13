"""Cửa sổ chính (MainWindow) điều phối Sidebar, 5 màn hình nghiệp vụ và trạng thái kết nối."""

from __future__ import annotations

from typing import Any

from PyQt6.QtCore import QByteArray, QSettings, QTimer  # pylint: disable=no-name-in-module
from PyQt6.QtGui import QCloseEvent, QKeySequence, QShortcut  # pylint: disable=no-name-in-module
from PyQt6.QtWidgets import (  # pylint: disable=no-name-in-module
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QStackedWidget,
    QWidget,
)

from frontend import config
from frontend.data.api import api_service
from frontend.data.repository.workers.request_worker import RequestWorker
from frontend.ui import theme
from frontend.ui.navigation.sidebar import SidebarWidget
from frontend.ui.screens.analysis.analysis_screen import AnalysisView
from frontend.ui.screens.history.history_screen import HistoryView
from frontend.ui.screens.issues.issues_screen import IssuesView
from frontend.ui.screens.projects.projects_screen import ProjectsView
from frontend.ui.screens.settings.settings_screen import SettingsView


class MainWindow(QMainWindow):  # pylint: disable=too-many-instance-attributes
    """Cửa sổ chính điều phối luồng làm việc giữa 5 màn hình và kết nối máy chủ."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.current_project: dict[str, Any] | None = None
        self._ping_worker: RequestWorker | None = None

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
        self._setup_shortcuts()
        self._connect_signals()
        self._restore_window_state()

        self._ping_timer.timeout.connect(self.kiem_tra_ket_noi_may_chu)
        self._ping_timer.start(30000)
        self.kiem_tra_ket_noi_may_chu()

    def _khoi_tao_giao_dien(self) -> None:
        """Khởi tạo Sidebar, QStackedWidget và thanh trạng thái đáy."""
        central_widget = QWidget(self)
        central_widget.setObjectName("CentralWidget")
        self.setCentralWidget(central_widget)

        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        main_layout.addWidget(self.sidebar)

        for view in (
            self.projects_view,
            self.analysis_view,
            self.issues_view,
            self.history_view,
            self.settings_view,
        ):
            self.stack.addWidget(view)
        main_layout.addWidget(self.stack, 1)

        status_bar = self.statusBar()
        status_bar.setSizeGripEnabled(False)
        self.lbl_connection.setStyleSheet(f"color: {theme.TEXT_MUTED}; padding-left: 14px;")
        self.lbl_current_project.setStyleSheet(f"color: {theme.TEXT_MUTED}; padding-right: 18px;")
        status_bar.addWidget(self.lbl_connection)
        status_bar.addPermanentWidget(self.lbl_current_project)

    def _setup_shortcuts(self) -> None:
        """Đăng ký hệ thống phím tắt toàn cục (Ctrl+1..5, Ctrl+N, F5)."""
        for idx in range(5):
            QShortcut(QKeySequence(f"Ctrl+{idx + 1}"), self).activated.connect(
                lambda i=idx: self.chuyen_man_hinh(i)
            )
        QShortcut(QKeySequence("Ctrl+N"), self).activated.connect(self._on_shortcut_new_project)
        QShortcut(QKeySequence("F5"), self).activated.connect(self.lam_moi_man_hinh_hien_tai)

    def _connect_signals(self) -> None:
        """Liên kết luồng tín hiệu công khai giữa Sidebar và 5 màn hình."""
        self.sidebar.tab_selected.connect(self.chuyen_man_hinh)
        self.projects_view.open_analysis.connect(self.mo_man_hinh_phan_tich)
        self.projects_view.project_selected.connect(self.dat_du_an_hien_tai)
        self.analysis_view.switch_to_issues.connect(self.mo_man_hinh_loi)
        self.analysis_view.analysis_completed.connect(self._on_analysis_completed)
        self.history_view.open_session_issues.connect(self.mo_man_hinh_loi)
        self.settings_view.server_config_changed.connect(self._on_server_config_changed)
        for view in (
            self.projects_view,
            self.analysis_view,
            self.issues_view,
            self.history_view,
            self.settings_view,
        ):
            view.status_message.connect(self._show_status_message)

    def _resolve_target_session_id(self) -> int | None:
        """Xác định mã phiên phân tích phù hợp từ AnalysisView hoặc dự án hiện tại."""
        if self.analysis_view.session_id:
            return int(self.analysis_view.session_id)
        latest = self.current_project.get("latest_session") if self.current_project else None
        if isinstance(latest, dict):
            raw_id = latest.get("id") or latest.get("session_id")
            return int(raw_id) if raw_id is not None else None
        return int(latest) if isinstance(latest, (int, str)) and str(latest).isdigit() else None

    def chuyen_man_hinh(self, index: int) -> None:
        """Chuyển màn hình trong QStackedWidget và đồng bộ trạng thái Sidebar."""
        if not 0 <= index < self.stack.count():
            return
        self.stack.setCurrentIndex(index)
        self.sidebar.set_active_tab(index)

        # Tự động nạp danh sách lỗi (tab 2) hoặc lịch sử quét (tab 3) khi chuyển màn hình
        if index == 2:
            target_sid = self._resolve_target_session_id()
            if target_sid and self.issues_view.session_id != target_sid:
                self.issues_view.tai_danh_sach_loi_phien(target_sid)
        elif index == 3 and self.current_project and "id" in self.current_project:
            proj_id = int(self.current_project["id"])
            if self.history_view.project_id != proj_id:
                self.history_view.tai_lich_su_du_an(proj_id)

    def _on_analysis_completed(self, data: dict[str, Any]) -> None:
        """Cập nhật latest_session cho dự án hiện tại khi phân tích hoàn tất."""
        if self.current_project:
            self.current_project["latest_session"] = data

    def _on_server_config_changed(self, host: str, port: int) -> None:
        """Cập nhật địa chỉ máy chủ trên giao diện và kiểm tra lại kết nối."""
        self.lbl_connection.setText(f"● Đang kết nối {host}:{port}...")
        self.lbl_connection.setStyleSheet(f"color: {theme.TEXT_MUTED}; padding-left: 14px;")
        self.sidebar.update_server_status(False, host, port)
        self.kiem_tra_ket_noi_may_chu()

    def dat_du_an_hien_tai(self, project: dict[str, Any] | None) -> None:
        """Cập nhật dự án đang hoạt động và hiển thị trên thanh trạng thái."""
        self.current_project = project
        name = project.get("name") if project else None
        self.lbl_current_project.setText(f"Dự án: {name}" if name else "Dự án: [Chưa chọn]")

    def mo_man_hinh_phan_tich(self, project: dict[str, Any]) -> None:
        """Chuyển sang tab Phân tích và nạp dự án được chọn."""
        self.dat_du_an_hien_tai(project)
        self.chuyen_man_hinh(1)
        self.analysis_view.dat_du_an_phan_tich(project)

    def mo_man_hinh_loi(self, session_id: int) -> None:
        """Chuyển sang tab Lỗi phát hiện và nạp danh sách lỗi của phiên."""
        self.chuyen_man_hinh(2)
        self.issues_view.tai_danh_sach_loi_phien(session_id)

    def _on_shortcut_new_project(self) -> None:
        """Mở hộp thoại tạo mới dự án từ phím tắt Ctrl+N."""
        self.chuyen_man_hinh(0)
        self.projects_view.mo_hop_thoai_them_du_an()

    def lam_moi_man_hinh_hien_tai(self) -> None:
        """Làm mới dữ liệu cho màn hình đang hiển thị."""
        idx = self.stack.currentIndex()
        if idx == 0:
            self.projects_view.tai_danh_sach_du_an()
        elif idx == 1 and self.current_project:
            self.analysis_view.dat_du_an_phan_tich(self.current_project)
        elif idx == 2:
            sid = self.issues_view.session_id or self._resolve_target_session_id()
            if sid:
                self.issues_view.tai_danh_sach_loi_phien(int(sid))
        elif idx == 3:
            pid = self.history_view.project_id or (
                int(self.current_project["id"])
                if self.current_project and "id" in self.current_project
                else None
            )
            if pid:
                self.history_view.tai_lich_su_du_an(pid)
        elif idx == 4:
            self.settings_view.tai_cau_hinh_hien_tai()
        self._show_status_message("Đang làm mới dữ liệu...")

    def kiem_tra_ket_noi_may_chu(self) -> None:
        """Kiểm tra kết nối TCP socket tới máy chủ Backend trong luồng ngầm."""
        worker = RequestWorker(api_service.kiem_tra_ket_noi_server, parent=self)
        self._ping_worker = worker
        worker.finished.connect(
            lambda res: self.cap_nhat_trang_thai_ket_noi(
                bool(res.get("data", False)) if isinstance(res, dict) else bool(res)
            )
        )
        worker.failed.connect(lambda _err: self.cap_nhat_trang_thai_ket_noi(False))
        worker.start()

    def cap_nhat_trang_thai_ket_noi(self, is_alive: bool) -> None:
        """Cập nhật màu sắc và trạng thái kết nối trên thanh trạng thái và Sidebar."""
        host, port = config.SERVER_HOST, config.SERVER_PORT
        self.sidebar.update_server_status(is_alive, host, port)
        self.lbl_connection.setText(
            f"● Đã kết nối {host}:{port}" if is_alive else "● Mất kết nối máy chủ"
        )
        color = theme.GRADE_A if is_alive else theme.GRADE_F
        self.lbl_connection.setStyleSheet(f"color: {color}; font-weight: 500; padding-left: 14px;")

    def _show_status_message(self, message: str) -> None:
        """Hiển thị thông báo phản hồi nhanh trên thanh trạng thái trong 3 giây."""
        self.statusBar().showMessage(message, 3000)

    def _restore_window_state(self) -> None:
        """Khôi phục vị trí và kích thước cửa sổ từ QSettings."""
        settings = QSettings("CodeQualityAnalyzer", "DesktopGUI")
        geom, state = settings.value("geometry"), settings.value("windowState")
        if isinstance(geom, (bytes, QByteArray)):
            self.restoreGeometry(geom)
        if isinstance(state, (bytes, QByteArray)):
            self.restoreState(state)

    def closeEvent(self, event: QCloseEvent) -> None:  # pylint: disable=invalid-name
        """Dừng worker ngầm và lưu lại kích thước cửa sổ trước khi đóng."""
        if self._ping_timer.isActive():
            self._ping_timer.stop()
        if self._ping_worker is not None:
            if hasattr(self._ping_worker, "cancel"):
                self._ping_worker.cancel()
            try:
                self._ping_worker.finished.disconnect()
                self._ping_worker.failed.disconnect()
            except (TypeError, RuntimeError):
                pass
            if self._ping_worker.isRunning():
                self._ping_worker.quit()
                self._ping_worker.wait(1000)
        settings = QSettings("CodeQualityAnalyzer", "DesktopGUI")
        settings.setValue("geometry", self.saveGeometry())
        settings.setValue("windowState", self.saveState())
        super().closeEvent(event)
