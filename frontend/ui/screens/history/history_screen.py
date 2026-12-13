"""Màn hình Lịch sử & So sánh các phiên phân tích (HistoryView)."""

from __future__ import annotations

from typing import Any

from PyQt6.QtCore import (  # pylint: disable=no-name-in-module
    QItemSelection,
    QModelIndex,
    pyqtSignal,
)
from PyQt6.QtWidgets import (  # pylint: disable=no-name-in-module
    QAbstractItemView,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QStackedLayout,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from frontend.ui.table_models.history_table_model import HistoryTableModel
from frontend.ui.components.dialogs.comparison_dialog import ComparisonDialog
from frontend.ui.components.empty_state import EmptyState
from frontend.ui.components.inline_notice import InlineNotice
from frontend.ui.components.page_header import PageHeader
from frontend.ui.components.panel import Panel
from frontend.ui.components.pill_badge_delegate import PillBadgeDelegate
from frontend.ui.components.table_utils import chuan_hoa_giao_dien_bang
from frontend.ui.screens.history.history_trend_canvas import HistoryTrendCanvas
from frontend.ui.theme import TEXT_MUTED
from frontend.viewmodel.history_viewmodel import HistoryViewModel


# pylint: disable=too-many-instance-attributes
class HistoryView(QWidget):
    """Màn hình Lịch sử phân tích & So sánh chất lượng mã nguồn."""

    open_session_issues = pyqtSignal(int)
    status_message = pyqtSignal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._project_id: int | None = None
        self._viewmodel = HistoryViewModel(self)
        self._viewmodel.history_loaded.connect(self._on_history_loaded)
        self._viewmodel.session_deleted.connect(self._on_session_deleted)
        self._viewmodel.error_occurred.connect(self._on_history_error)
        self._viewmodel.status_message.connect(self.status_message.emit)

        self._table_model = HistoryTableModel()
        self.table_view = QTableView(self)
        self.trend_canvas = HistoryTrendCanvas(self)
        self.content_stack = QStackedLayout()
        self.lbl_count = QLabel("Tổng số phiên: 0", self)
        self.btn_compare = QPushButton("So sánh 2 phiên", self)
        self.btn_view_issues = QPushButton("Xem chi tiết lỗi", self)
        self.btn_delete = QPushButton("Xóa phiên quét", self)
        self.inline_notice = InlineNotice(parent=self)
        self.inline_notice.hide()
        self.inline_notice.retry_clicked.connect(self._on_retry_clicked)
        self.chart_frame: QFrame = Panel(self)

        self._khoi_tao_giao_dien()

    @property
    def project_id(self) -> int | None:
        """Trả về mã dự án hiện đang xem lịch sử."""
        return self._project_id

    def _khoi_tao_giao_dien(self) -> None:
        """Xây dựng bố cục tiêu đề, biểu đồ xu hướng và bảng lịch sử."""
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(32, 28, 32, 24)
        main_layout.setSpacing(16)

        header = PageHeader(
            title="Lịch sử quét",
            subtitle="Theo dõi xu hướng chất lượng và so sánh kết quả giữa các phiên kiểm định",
            parent=self,
        )
        self.btn_compare.clicked.connect(self._on_compare_clicked)
        self.btn_view_issues.clicked.connect(self._on_view_issues_clicked)
        self.btn_delete.setProperty("role", "danger")
        self.btn_delete.clicked.connect(self._on_delete_clicked)
        for btn in (self.btn_compare, self.btn_view_issues, self.btn_delete):
            btn.setEnabled(False)
            header.them_nut_hanh_dong(btn)
        main_layout.addWidget(header)
        main_layout.addWidget(self.inline_notice)

        chart_layout = QVBoxLayout(self.chart_frame)
        chart_layout.setContentsMargins(16, 14, 16, 12)
        chart_layout.setSpacing(6)
        lbl_title = QLabel("Xu hướng điểm số chất lượng qua các phiên kiểm định", self.chart_frame)
        lbl_title.setStyleSheet("font-size: 13px; font-weight: 600; color: #0F172A; border: none;")
        chart_layout.addWidget(lbl_title)
        chart_layout.addWidget(self.trend_canvas)
        self.chart_frame.hide()
        main_layout.addWidget(self.chart_frame)
        main_layout.addWidget(self._create_table_section(), 1)

    def _create_table_section(self) -> QWidget:
        """Tạo khu vực bảng dữ liệu phiên quét và chân trang."""
        container = QWidget(self)
        container_layout = QVBoxLayout(container)
        container_layout.setContentsMargins(0, 0, 0, 0)
        container_layout.setSpacing(10)

        self.table_view.setModel(self._table_model)
        self.table_view.setItemDelegateForColumn(3, PillBadgeDelegate("grade", self.table_view))
        chuan_hoa_giao_dien_bang(self.table_view, stretch_col=1, numeric_cols=(2, 4, 5, 6))
        self.table_view.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.table_view.doubleClicked.connect(self._on_row_double_clicked)
        sel_model = self.table_view.selectionModel()
        if sel_model:
            sel_model.selectionChanged.connect(self._on_selection_changed)

        table_panel = Panel(self)
        panel_layout = QVBoxLayout(table_panel)
        panel_layout.setContentsMargins(0, 0, 0, 0)
        panel_layout.addWidget(self.table_view)

        empty_state = EmptyState(
            title="Chưa có lịch sử phân tích",
            description="Dự án này chưa có phiên kiểm định nào. Hãy chạy phân tích để ghi nhận.",
            parent=self,
        )
        self.content_stack.addWidget(table_panel)
        self.content_stack.addWidget(empty_state)
        container_layout.addLayout(self.content_stack, 1)

        footer = QHBoxLayout()
        footer.setContentsMargins(0, 4, 0, 0)
        self.lbl_count.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 12px;")
        footer.addStretch()
        footer.addWidget(self.lbl_count)
        container_layout.addLayout(footer)
        return container

    def _on_selection_changed(self, _sel: QItemSelection, _desel: QItemSelection) -> None:
        """Cập nhật trạng thái bật/tắt các nút thao tác theo số dòng đang chọn."""
        count = len(self.table_view.selectionModel().selectedRows())
        self.btn_compare.setEnabled(count == 2)
        self.btn_view_issues.setEnabled(count == 1)
        self.btn_delete.setEnabled(count >= 1)

    def _on_compare_clicked(self) -> None:
        """Mở hộp thoại so sánh giữa 2 phiên quét đang được chọn."""
        indexes = self.table_view.selectionModel().selectedRows()
        if len(indexes) != 2:
            return
        sess_1 = self._table_model.lay_phien_tai_dong(indexes[0].row())
        sess_2 = self._table_model.lay_phien_tai_dong(indexes[1].row())
        if sess_1 and sess_2:
            ComparisonDialog(sess_1, sess_2, self).exec()

    def _open_session_at_row(self, row: int) -> None:
        """Phát tín hiệu mở danh sách lỗi của phiên quét tại hàng chỉ định."""
        sess = self._table_model.lay_phien_tai_dong(row)
        if sess and sess.get("id") is not None:
            sid = int(sess["id"])
            self.open_session_issues.emit(sid)
            self.status_message.emit(f"Chuyển đến danh sách lỗi của phiên #{sid}.")

    def _on_view_issues_clicked(self) -> None:
        """Chuyển sang màn hình Issues cho phiên đang chọn."""
        indexes = self.table_view.selectionModel().selectedRows()
        if len(indexes) == 1:
            self._open_session_at_row(indexes[0].row())

    def _on_row_double_clicked(self, index: QModelIndex) -> None:
        """Nhấp đúp chuột vào một phiên để chuyển nhanh sang xem lỗi."""
        self._open_session_at_row(index.row())

    def _on_delete_clicked(self) -> None:
        """Xác nhận và xóa một hoặc nhiều phiên quét qua ViewModel."""
        indexes = self.table_view.selectionModel().selectedRows()
        if not indexes:
            return
        confirm = QMessageBox.question(
            self,
            "Xác nhận xóa phiên quét",
            f"Bạn có chắc chắn muốn xóa {len(indexes)} phiên quét đã chọn khỏi hệ thống?\n"
            "Toàn bộ kết quả điểm số và danh sách lỗi liên quan sẽ bị xóa vĩnh viễn.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if confirm != QMessageBox.StandardButton.Yes:
            return
        deleted_ids = [
            int(sess["id"])
            for idx in indexes
            if (sess := self._table_model.lay_phien_tai_dong(idx.row())) and sess.get("id") is not None
        ]
        for sid in deleted_ids:
            self._table_model.xoa_dong_phien(sid)
            self._viewmodel.xoa_phien_quet(sid)
        self._update_view_state()

    def _on_session_deleted(self, session_id: int) -> None:
        """Cập nhật giao diện sau khi một phiên bị xóa."""
        self._table_model.xoa_dong_phien(session_id)
        self._update_view_state()

    def _update_view_state(self) -> None:
        """Cập nhật biểu đồ xu hướng, nhãn số lượng và trạng thái rỗng."""
        sessions = self._table_model.lay_tat_ca_phien()
        self.lbl_count.setText(f"Tổng số phiên: {len(sessions)}")
        self.content_stack.setCurrentIndex(0 if sessions else 1)
        self.chart_frame.setVisible(len(sessions) >= 2)
        if not sessions:
            self.trend_canvas.ve_trang_thai_trong("Chưa có phiên phân tích nào")
        elif len(sessions) >= 2:
            self.trend_canvas.ve_bieu_do_xu_huong(sessions)

    def _on_retry_clicked(self) -> None:
        """Thử tải lại lịch sử quét khi bấm nút Thử lại trên InlineNotice."""
        if self._project_id is not None:
            self.tai_lich_su_du_an(self._project_id)

    def tai_lich_su_du_an(self, project_id: int) -> None:
        """Kích hoạt ViewModel nạp lịch sử quét của dự án từ backend."""
        self._project_id = project_id
        self.inline_notice.hide()
        self._viewmodel.tai_lich_su_du_an(project_id)

    def _on_history_loaded(self, sessions: list[dict[str, Any]], _project_id: int) -> None:
        """Cập nhật danh sách phiên quét và biểu đồ khi nạp thành công."""
        self._table_model.nap_lich_su_phien(sessions)
        self._update_view_state()

    def _on_history_error(self, err_msg: str) -> None:
        """Hiển thị thông báo lỗi khi không thể nạp lịch sử."""
        self.inline_notice.hien_thi_thong_bao(
            f"Lỗi khi tải lịch sử quét: {err_msg}", notice_type="error", action_text="Thử lại"
        )

    def nap_lich_su_phien(self, sessions: list[dict[str, Any]], project_id: int | None = None) -> None:
        """Nạp trực tiếp danh sách phiên quét vào màn hình."""
        self._project_id = project_id
        self._table_model.nap_lich_su_phien(sessions)
        self._update_view_state()


HistoryScreen = HistoryView
