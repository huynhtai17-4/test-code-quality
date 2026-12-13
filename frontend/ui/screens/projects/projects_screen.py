"""Màn hình Quản lý Dự án (ProjectsView) theo chuẩn giao diện kỹ thuật."""

from __future__ import annotations

from typing import Any

from PyQt6.QtCore import QModelIndex, Qt, pyqtSignal  # pylint: disable=no-name-in-module
from PyQt6.QtWidgets import (  # pylint: disable=no-name-in-module
    QComboBox,
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMenu,
    QMessageBox,
    QPushButton,
    QStackedLayout,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from frontend.ui.table_models.project_table_model import ProjectFilterProxyModel, ProjectTableModel
from frontend.ui.components.dialogs.project_dialog import ProjectDialog
from frontend.ui.components.empty_state import EmptyState
from frontend.ui.components.inline_notice import InlineNotice
from frontend.ui.components.page_header import PageHeader
from frontend.ui.components.panel import Panel
from frontend.ui.components.table_utils import chuan_hoa_giao_dien_bang
from frontend.ui.theme import TEXT_MUTED
from frontend.viewmodel.project_viewmodel import ProjectViewModel


# pylint: disable=too-many-instance-attributes
class ProjectsView(QWidget):
    """Màn hình chính quản lý danh sách và điều phối các thao tác Dự án."""

    open_analysis = pyqtSignal(dict)
    project_selected = pyqtSignal(dict)
    status_message = pyqtSignal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._viewmodel = ProjectViewModel(self)
        self._viewmodel.projects_loaded.connect(self._on_projects_loaded)
        self._viewmodel.error_occurred.connect(self._on_projects_failed)
        self._viewmodel.status_message.connect(self.status_message.emit)

        self._table_model = ProjectTableModel([], self)
        self._proxy_model = ProjectFilterProxyModel(self)
        self._proxy_model.setSourceModel(self._table_model)

        self._notice = InlineNotice("", "error", "Thử lại", self)
        self._search_input = QLineEdit(self)
        self._source_combo = QComboBox(self)
        self._table_view = QTableView(self)
        self._stack_layout: QStackedLayout | None = None
        self._btn_analyze = QPushButton("Phân tích", self)
        self._btn_edit = QPushButton("Sửa", self)
        self._btn_delete = QPushButton("Xóa dự án", self)
        self._lbl_count = QLabel("Tổng số: 0 dự án", self)

        self._thiet_lap_giao_dien()
        self.tai_danh_sach_du_an()

    def _thiet_lap_giao_dien(self) -> None:
        """Khởi tạo toàn bộ giao diện màn hình Dự án."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 28, 32, 24)
        layout.setSpacing(16)

        header = PageHeader("Dự án", "Quản lý và kiểm định chất lượng các kho mã nguồn mở", self)
        btn_reload = QPushButton("Làm mới", self)
        btn_reload.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_reload.clicked.connect(self.tai_danh_sach_du_an)
        btn_add = QPushButton("+ Thêm dự án", self)
        btn_add.setProperty("role", "primary")
        btn_add.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_add.clicked.connect(self.mo_hop_thoai_them_du_an)
        header.them_nut_hanh_dong(btn_reload)
        header.them_nut_hanh_dong(btn_add)
        layout.addWidget(header)

        layout.addWidget(self._create_filter_bar())
        layout.addSpacing(6)
        self._notice.retry_clicked.connect(self.tai_danh_sach_du_an)
        self._notice.hide()
        layout.addWidget(self._notice)

        stack_container = QWidget(self)
        self._stack_layout = QStackedLayout(stack_container)
        self._stack_layout.setContentsMargins(0, 0, 0, 0)

        table_panel = Panel(self)
        panel_layout = QVBoxLayout(table_panel)
        panel_layout.setContentsMargins(0, 0, 0, 0)
        self._configure_table_view()
        panel_layout.addWidget(self._table_view)
        self._stack_layout.addWidget(table_panel)

        empty = EmptyState(
            "Chưa có dự án nào",
            "Thêm dự án đầu tiên để bắt đầu phân tích chất lượng và an toàn mã nguồn.",
            "Thêm dự án",
            self,
        )
        empty.action_clicked.connect(self.mo_hop_thoai_them_du_an)
        self._stack_layout.addWidget(empty)
        layout.addWidget(stack_container, stretch=1)
        layout.addWidget(self._create_action_bar())

    def _create_filter_bar(self) -> QWidget:
        """Tạo thanh công cụ tìm kiếm và lọc nguồn dự án."""
        toolbar = QWidget(self)
        h_layout = QHBoxLayout(toolbar)
        h_layout.setContentsMargins(0, 0, 0, 8)
        h_layout.setSpacing(10)

        self._search_input.setPlaceholderText("Tìm theo tên hoặc đường dẫn...")
        self._search_input.setFixedHeight(36)
        self._search_input.textChanged.connect(self._proxy_model.loc_du_an_theo_tu_khoa)
        self._source_combo.addItems(["Tất cả nguồn", "Thư mục cục bộ", "Kho mã nguồn GitHub"])
        self._source_combo.setFixedHeight(36)
        self._source_combo.currentTextChanged.connect(self._proxy_model.loc_du_an_theo_nguon)

        h_layout.addWidget(self._search_input, stretch=1)
        h_layout.addWidget(self._source_combo)
        return toolbar

    def _configure_table_view(self) -> None:
        """Cấu hình bảng hiển thị danh sách dự án."""
        self._table_view.setModel(self._proxy_model)
        chuan_hoa_giao_dien_bang(self._table_view, stretch_col=2, numeric_cols=(4,))
        self._table_view.doubleClicked.connect(self._on_row_double_clicked)
        self._table_view.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self._table_view.customContextMenuRequested.connect(self._show_context_menu)
        sel_model = self._table_view.selectionModel()
        if sel_model:
            sel_model.selectionChanged.connect(self._on_selection_changed)

    def _create_action_bar(self) -> QWidget:
        """Tạo thanh hành động ở chân bảng (Phân tích, Sửa, Xóa)."""
        action_bar = QWidget(self)
        h_layout = QHBoxLayout(action_bar)
        h_layout.setContentsMargins(0, 4, 0, 0)
        h_layout.setSpacing(10)

        self._btn_analyze.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_analyze.clicked.connect(self._on_analyze_project)
        self._btn_edit.clicked.connect(self._on_edit_project)
        self._btn_delete.setProperty("role", "danger")
        self._btn_delete.clicked.connect(self._on_delete_project)
        self._lbl_count.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 12px;")

        for btn in (self._btn_analyze, self._btn_edit, self._btn_delete):
            btn.setEnabled(False)
            h_layout.addWidget(btn)
        h_layout.addStretch()
        h_layout.addWidget(self._lbl_count)
        return action_bar

    def lay_du_an_dang_chon(self) -> dict[str, Any] | None:
        """Lấy bản ghi dự án hiện đang được chọn trên bảng."""
        sel = self._table_view.selectionModel()
        indexes = sel.selectedRows() if sel and sel.hasSelection() else []
        if not indexes:
            return None
        return self._table_model.lay_chi_tiet_du_an(self._proxy_model.mapToSource(indexes[0]).row())

    def _on_selection_changed(self) -> None:
        """Kích hoạt các nút hành động và phát tín hiệu chọn dự án."""
        selected = self.lay_du_an_dang_chon()
        has_sel = selected is not None
        self._btn_analyze.setEnabled(has_sel)
        self._btn_analyze.setProperty("role", "primary" if has_sel else "")
        self._btn_analyze.style().unpolish(self._btn_analyze)
        self._btn_analyze.style().polish(self._btn_analyze)
        self._btn_edit.setEnabled(has_sel)
        self._btn_delete.setEnabled(has_sel)
        if selected is not None:
            self.project_selected.emit(selected)

    def tai_danh_sach_du_an(self) -> None:
        """Kích hoạt ViewModel nạp danh sách dự án từ máy chủ."""
        self._viewmodel.tai_danh_sach_du_an()

    def _on_projects_loaded(self, projects: list[dict[str, Any]]) -> None:
        """Cập nhật giao diện khi danh sách dự án tải về thành công."""
        self._notice.hide()
        self._table_model.nap_danh_sach_du_an(projects)
        self._lbl_count.setText(f"Tổng số: {len(projects)} dự án")
        if self._stack_layout:
            self._stack_layout.setCurrentIndex(0 if projects else 1)

    def _on_projects_failed(self, error_msg: str) -> None:
        """Hiển thị thông báo lỗi khi gọi API thất bại."""
        self._notice.hien_thi_thong_bao(
            f"Không thể kết nối máy chủ: {error_msg}", notice_type="error", action_text="Thử lại"
        )

    def mo_hop_thoai_them_du_an(self) -> None:
        """Hiển thị hộp thoại thêm mới dự án và gửi dữ liệu tới ViewModel."""
        dialog = ProjectDialog(parent=self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self._viewmodel.tao_du_an(dialog.get_data())

    def _on_edit_project(self) -> None:
        """Hiển thị hộp thoại chỉnh sửa thông tin dự án đang chọn."""
        proj = self.lay_du_an_dang_chon()
        if not proj:
            return
        dialog = ProjectDialog(project=proj, parent=self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self._viewmodel.cap_nhat_du_an(int(proj["id"]), dialog.get_data())

    def _on_delete_project(self) -> None:
        """Hiển thị xác nhận xóa và yêu cầu ViewModel xóa dự án."""
        proj = self.lay_du_an_dang_chon()
        if not proj:
            return
        proj_name = str(proj.get("name") or "Dự án")
        confirm = QMessageBox(self)
        confirm.setWindowTitle("Xác nhận xóa dự án")
        confirm.setText(f"Xóa dự án <b>{proj_name}</b> và toàn bộ dữ liệu phân tích liên quan?")
        confirm.setInformativeText("Thao tác này không thể hoàn tác.")
        btn_del = confirm.addButton("Xóa dự án", QMessageBox.ButtonRole.DestructiveRole)
        btn_del.setProperty("role", "danger-solid")
        confirm.setDefaultButton(confirm.addButton("Giữ lại", QMessageBox.ButtonRole.RejectRole))
        confirm.exec()
        if confirm.clickedButton() == btn_del:
            self._viewmodel.xoa_du_an(int(proj["id"]), proj_name)

    def _on_analyze_project(self) -> None:
        """Chuyển sang tab phân tích cho dự án đang được chọn."""
        proj = self.lay_du_an_dang_chon()
        if proj:
            self.open_analysis.emit(proj)
            self.status_message.emit(f"Mở phiên phân tích cho dự án: {proj.get('name')}")

    def _on_row_double_clicked(self, _index: QModelIndex) -> None:
        """Nhấp đúp chuột vào một dòng để mở phân tích ngay."""
        self._on_analyze_project()

    def _show_context_menu(self, pos: Any) -> None:
        """Hiển thị menu ngữ cảnh chuột phải trên bảng dự án."""
        if not self.lay_du_an_dang_chon():
            return
        menu = QMenu(self)
        actions = {
            menu.addAction("Phân tích dự án"): self._on_analyze_project,
            menu.addAction("Chỉnh sửa thông tin"): self._on_edit_project,
        }
        menu.addSeparator()
        actions[menu.addAction("Xóa dự án")] = self._on_delete_project
        chosen = menu.exec(self._table_view.viewport().mapToGlobal(pos))
        if chosen in actions:
            actions[chosen]()


ProjectsScreen = ProjectsView
