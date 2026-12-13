"""Màn hình Quản lý Lỗi mã nguồn (IssuesView) theo chuẩn giao diện kỹ thuật."""

from __future__ import annotations

from typing import Any

from PyQt6.QtCore import QItemSelection, Qt, pyqtSignal  # pylint: disable=no-name-in-module
from PyQt6.QtGui import QKeySequence, QShortcut  # pylint: disable=no-name-in-module
from PyQt6.QtWidgets import (  # pylint: disable=no-name-in-module
    QDialog,
    QPushButton,
    QSplitter,
    QStackedLayout,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from frontend.ui.table_models.issue_table_model import IssueFilterProxyModel, IssueTableModel
from frontend.ui.components.dialogs.manual_issue_dialog import ManualIssueDialog
from frontend.ui.components.inline_notice import InlineNotice
from frontend.ui.components.page_header import PageHeader
from frontend.ui.screens.issues.issue_detail_panel import IssueDetailPanel
from frontend.ui.screens.issues.issues_toolbar import (
    IssuesToolbar,
    build_issues_table_container,
    confirm_delete_issues,
    get_selected_issues,
    show_issues_context_menu,
)
from frontend.viewmodel.issue_viewmodel import IssueViewModel


# pylint: disable=too-many-instance-attributes
class IssuesView(QWidget):
    """Màn hình điều phối bảng lỗi, bộ lọc đa tiêu chí và panel chi tiết lỗi."""

    status_message = pyqtSignal(str)
    issue_updated = pyqtSignal(int)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._session_id: int | None = None
        self._viewmodel = IssueViewModel(self)
        self._viewmodel.issues_loaded.connect(lambda items, _sid: self.nap_danh_sach_loi(items, self._session_id))
        self._viewmodel.issue_updated.connect(self._on_issue_updated)
        self._viewmodel.issues_deleted.connect(self._on_issues_deleted)
        self._viewmodel.issue_created.connect(
            lambda data: self.issue_updated.emit(int(data.get("id") or data.get("issue_id", 0)))
        )
        self._viewmodel.issue_explained.connect(self._on_issue_explained)
        self._viewmodel.error_occurred.connect(self._on_issue_error)
        self._viewmodel.status_message.connect(self.status_message.emit)

        self._table_model = IssueTableModel()
        self._proxy_model = IssueFilterProxyModel(self)
        self._proxy_model.setSourceModel(self._table_model)

        self.toolbar = IssuesToolbar(self)
        self.btn_add_issue = QPushButton("+ Thêm lỗi", self)
        self.table_view = QTableView(self)
        self.table_stack = QStackedLayout()
        self.detail_panel = IssueDetailPanel(self)
        self.inline_notice = InlineNotice(parent=self)
        self.inline_notice.hide()

        self._khoi_tao_giao_dien()
        QShortcut(QKeySequence("Ctrl+F"), self).activated.connect(self.toolbar.focus_search)
        QShortcut(QKeySequence("Delete"), self.table_view).activated.connect(self._on_delete_selected_issues)

    @property
    def session_id(self) -> int | None:
        """Trả về mã phiên phân tích hiện đang xem lỗi."""
        return self._session_id

    def _khoi_tao_giao_dien(self) -> None:
        """Xây dựng bố cục giao diện bảng lỗi và panel chi tiết."""
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(32, 28, 32, 24)
        main_layout.setSpacing(16)

        header = PageHeader(
            "Lỗi phát hiện", "Chi tiết các vi phạm quy chuẩn, độ phức tạp và lỗ hổng bảo mật", self
        )
        self.btn_add_issue.setProperty("role", "primary")
        self.btn_add_issue.clicked.connect(self._on_add_issue_clicked)
        header.them_nut_hanh_dong(self.btn_add_issue)
        main_layout.addWidget(header)
        main_layout.addWidget(self.inline_notice)

        self.toolbar.filters_changed.connect(self._on_filters_changed)
        self.toolbar.search_changed.connect(self._on_search_changed)
        main_layout.addWidget(self.toolbar)

        table_container = build_issues_table_container(
            self, self.table_view, self._proxy_model, self.table_stack
        )
        self.table_view.customContextMenuRequested.connect(self._on_table_context_menu)
        if sel_model := self.table_view.selectionModel():
            sel_model.selectionChanged.connect(self._on_selection_changed)

        self.detail_panel.save_note_requested.connect(self._on_save_detail_note)
        self.detail_panel.explain_requested.connect(self._viewmodel.yeu_cau_ai_giai_thich_loi)

        splitter = QSplitter(Qt.Orientation.Vertical, self)
        splitter.setChildrenCollapsible(False)
        splitter.addWidget(table_container)
        splitter.addWidget(self.detail_panel)
        splitter.setSizes([550, 350])
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 2)
        main_layout.addWidget(splitter, 1)

    def _on_filters_changed(self, sev: str, status: str, tool: str) -> None:
        """Cập nhật bộ lọc đa tiêu chí trên ProxyModel."""
        self._proxy_model.loc_theo_muc_do(sev)
        self._proxy_model.loc_theo_trang_thai(status)
        self._proxy_model.loc_theo_cong_cu(tool)
        self._update_table_stack()

    def _on_search_changed(self, text: str) -> None:
        """Cập nhật từ khóa tìm kiếm thời gian thực."""
        self._proxy_model.loc_theo_tu_khoa(text)
        self._update_table_stack()

    def _update_table_stack(self) -> None:
        """Chuyển đổi giữa bảng dữ liệu và trạng thái rỗng."""
        is_empty = self._proxy_model.rowCount() == 0
        self.table_stack.setCurrentIndex(1 if is_empty else 0)
        if is_empty:
            self.detail_panel.clear()

    def _selected_issue_dicts(self) -> list[dict[str, Any]]:
        """Lấy danh sách các bản ghi lỗi đang được chọn trên bảng."""
        return get_selected_issues(self.table_view, self._proxy_model, self._table_model)

    def _on_selection_changed(self, _sel: QItemSelection, _desel: QItemSelection) -> None:
        """Cập nhật khung chi tiết khi người dùng chọn dòng trên bảng."""
        selected = self._selected_issue_dicts()
        if selected:
            self.detail_panel.hien_thi_chi_tiet_loi(selected[0])
        else:
            self.detail_panel.clear()

    def _on_save_detail_note(self, issue_id: int, status: str, note: str | None) -> None:
        """Gửi yêu cầu cập nhật trạng thái và ghi chú lỗi qua ViewModel."""
        if self._session_id is not None:
            self.detail_panel.bat_tat_nut_luu(False)
            self._viewmodel.cap_nhat_mot_loi(issue_id, status, note)
            return
        if selected := self.detail_panel.lay_loi_dang_chon():
            selected.update({"status": status, "note": note})
        self._table_model.cap_nhat_o_loi(issue_id, status, note)
        self.status_message.emit("Đã lưu ghi chú lỗi (chế độ độc lập).")

    def _on_issue_updated(self, issue_id: int, status: str, note: str | None) -> None:
        """Cập nhật dòng dữ liệu sau khi lưu lỗi thành công."""
        self.detail_panel.bat_tat_nut_luu(True)
        self._table_model.cap_nhat_o_loi(issue_id, status, note)
        self.issue_updated.emit(issue_id)

    def _on_issue_explained(self, updated_issue: dict[str, Any]) -> None:
        """Cập nhật giao diện sau khi AI phân tích xong."""
        raw_id = updated_issue.get("id") or updated_issue.get("issue_id")
        if not raw_id:
            return
        issue_id = int(raw_id)
        self._table_model.cap_nhat_o_loi(
            issue_id=issue_id,
            ai_analysis=updated_issue.get("ai_analysis"),
            ai_triage=updated_issue.get("ai_triage"),
            ai_patch=updated_issue.get("ai_patch"),
        )
        selected = self.detail_panel.lay_loi_dang_chon()
        if selected and issue_id in (selected.get("id"), selected.get("issue_id")):
            self.detail_panel.hien_thi_chi_tiet_loi(updated_issue)
        self.issue_updated.emit(issue_id)

    def _on_issue_error(self, err_msg: str) -> None:
        """Hiển thị thông báo lỗi trên giao diện qua InlineNotice."""
        self.detail_panel.bat_tat_nut_luu(True)
        self.inline_notice.hien_thi_thong_bao(f"Lỗi thao tác: {err_msg}", notice_type="error")

    def _on_table_context_menu(self, pos: Any) -> None:
        """Hiển thị menu ngữ cảnh chuột phải trên bảng dữ liệu."""
        if self._selected_issue_dicts():
            show_issues_context_menu(
                self, self.table_view, pos, self._batch_update_status, self._on_delete_selected_issues
            )

    def _batch_update_status(self, new_status: str) -> None:
        """Cập nhật trạng thái hàng loạt cho các lỗi đang chọn."""
        issues = self._selected_issue_dicts()
        if not issues:
            return
        api_ids: list[int] = []
        for issue in issues:
            issue_id = issue.get("id") or issue.get("issue_id")
            if issue_id is not None and self._session_id is not None:
                api_ids.append(int(issue_id))
            else:
                issue["status"] = new_status
                self._table_model.cap_nhat_o_loi(int(issue_id or 0), new_status)
        if api_ids:
            self._viewmodel.cap_nhat_hang_loat_trang_thai(api_ids, new_status)
        else:
            self.status_message.emit(f"Đã cập nhật trạng thái cho {len(issues)} lỗi.")

    def _on_delete_selected_issues(self) -> None:
        """Xác nhận và xóa các lỗi đang được chọn qua ViewModel."""
        issues = self._selected_issue_dicts()
        if not issues or not confirm_delete_issues(self, len(issues)):
            return
        target_ids = [int(it.get("id") or it.get("issue_id") or 0) for it in issues]
        self._on_issues_deleted(target_ids)
        if self._session_id is not None and target_ids:
            self._viewmodel.xoa_nhieu_loi(target_ids)
        else:
            self.status_message.emit(f"Đã xóa thành công {len(issues)} lỗi khỏi phiên quét.")

    def _on_issues_deleted(self, deleted_ids: list[int]) -> None:
        """Cập nhật bảng sau khi xóa lỗi."""
        for did in deleted_ids:
            self._table_model.xoa_dong_loi(did)
        self._update_table_stack()

    def _on_add_issue_clicked(self) -> None:
        """Mở hộp thoại thêm lỗi thủ công và lưu vào CSDL qua ViewModel."""
        dialog = ManualIssueDialog(self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        issue_data = dialog.get_issue_data()
        if self._session_id is not None:
            self._viewmodel.them_loi_thu_cong(self._session_id, issue_data)
            return
        issue_data["id"] = 999
        self.nap_danh_sach_loi([issue_data, *self._table_model.lay_toan_bo_loi_bang()], self._session_id)
        self.status_message.emit("Đã thêm lỗi thủ công (chế độ độc lập).")

    def tai_danh_sach_loi_phien(self, session_id: int) -> None:
        """Kích hoạt ViewModel nạp danh sách lỗi của phiên phân tích."""
        self._session_id = session_id
        self.inline_notice.hide()
        self._viewmodel.tai_danh_sach_loi_phien(session_id)

    def nap_danh_sach_loi(self, issues: list[dict[str, Any]], session_id: int | None = None) -> None:
        """Nạp trực tiếp danh sách lỗi vào màn hình."""
        self._session_id = session_id
        self._table_model.nap_danh_sach_loi(issues)
        self._update_table_stack()

    def loc_loi_theo_tep(self, file_path: str) -> None:
        """Thiết lập lọc theo đường dẫn tệp tin cụ thể."""
        self.toolbar.loc_theo_tu_khoa(file_path)
        self._on_search_changed(file_path)


IssuesScreen = IssuesView
