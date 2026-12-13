"""Component thanh công cụ lọc đa tiêu chí và menu ngữ cảnh cho IssuesView."""

from __future__ import annotations

from typing import Any, Callable

from PyQt6.QtCore import Qt, pyqtSignal  # pylint: disable=no-name-in-module
from PyQt6.QtWidgets import (  # pylint: disable=no-name-in-module
    QAbstractItemView,
    QComboBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMenu,
    QMessageBox,
    QStackedLayout,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from frontend.ui.components.empty_state import EmptyState
from frontend.ui.components.panel import Panel
from frontend.ui.components.pill_badge_delegate import PillBadgeDelegate
from frontend.ui.components.table_utils import chuan_hoa_giao_dien_bang

_SEVERITY_OPTIONS: tuple[tuple[str, str], ...] = (
    ("Tất cả", "all"),
    ("Critical", "critical"),
    ("High", "high"),
    ("Medium", "medium"),
    ("Low", "low"),
)

_STATUS_OPTIONS: tuple[tuple[str, str], ...] = (
    ("Tất cả", "all"),
    ("Chưa sửa", "open"),
    ("Đang sửa", "in_progress"),
    ("Đã sửa", "fixed"),
    ("Báo sai", "ignored"),
)

_TOOL_OPTIONS: tuple[tuple[str, str], ...] = (
    ("Tất cả", "all"),
    ("Bandit", "bandit"),
    ("Pylint", "pylint"),
    ("Radon", "radon"),
    ("Pip-audit", "pip-audit"),
    ("Mã độc & AST", "malware-ast"),
    ("Manual", "manual"),
)


def build_issues_table_container(
    parent: QWidget,
    table_view: QTableView,
    proxy_model: Any,
    table_stack: QStackedLayout,
) -> QWidget:
    """Khởi tạo khung bảng lỗi kèm PillBadgeDelegate, Panel và EmptyState."""
    container = QWidget(parent)
    container_layout = QVBoxLayout(container)
    container_layout.setContentsMargins(0, 0, 0, 0)

    table_view.setModel(proxy_model)
    table_view.setItemDelegateForColumn(1, PillBadgeDelegate("severity", table_view))
    table_view.setItemDelegateForColumn(2, PillBadgeDelegate("status", table_view))
    table_view.setItemDelegateForColumn(3, PillBadgeDelegate("tool", table_view))
    chuan_hoa_giao_dien_bang(table_view, stretch_col=4, numeric_cols=())
    table_view.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
    table_view.setSortingEnabled(True)
    table_view.sortByColumn(1, Qt.SortOrder.AscendingOrder)
    table_view.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)

    table_panel = Panel(parent)
    panel_layout = QVBoxLayout(table_panel)
    panel_layout.setContentsMargins(0, 0, 0, 0)
    panel_layout.addWidget(table_view)

    empty_state = EmptyState(
        title="Không tìm thấy lỗi nào",
        description="Không có lỗi nào khớp với bộ lọc hiện tại hoặc dự án chưa có lỗi.",
        parent=parent,
    )
    table_stack.addWidget(table_panel)
    table_stack.addWidget(empty_state)
    container_layout.addLayout(table_stack)
    return container


def confirm_delete_issues(parent: QWidget, count: int) -> bool:
    """Hiển thị hộp thoại xác nhận xóa nhiều lỗi đã chọn."""
    answer = QMessageBox.question(
        parent,
        "Xác nhận xóa lỗi",
        f"Bạn có chắc chắn muốn xóa {count} lỗi đã chọn khỏi hệ thống?\n"
        "Thao tác này sẽ xóa vĩnh viễn dữ liệu và không thể hoàn tác.",
        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        QMessageBox.StandardButton.No,
    )
    return answer == QMessageBox.StandardButton.Yes


def get_selected_issues(
    table_view: QTableView,
    proxy_model: Any,
    table_model: Any,
) -> list[dict[str, Any]]:
    """Trích xuất danh sách bản ghi lỗi đang được chọn trên bảng."""
    sel = table_view.selectionModel()
    if not sel:
        return []
    role = Qt.ItemDataRole.UserRole
    raw = [table_model.data(proxy_model.mapToSource(idx), role) for idx in sel.selectedRows()]
    return [it for it in raw if isinstance(it, dict)]


def show_issues_context_menu(
    parent: QWidget,
    table_view: QTableView,
    pos: Any,
    on_status: Callable[[str], None],
    on_delete: Callable[[], None],
) -> None:
    """Hiển thị menu ngữ cảnh chuột phải đổi trạng thái hoặc xóa lỗi."""
    menu = QMenu(parent)
    status_menu = menu.addMenu("Chuyển trạng thái sang")
    for label, status_val in _STATUS_OPTIONS[1:]:
        act = status_menu.addAction(label)
        act.triggered.connect(lambda _chk=False, st=status_val: on_status(st))
    menu.addSeparator()
    menu.addAction("Xóa lỗi đã chọn").triggered.connect(on_delete)
    menu.exec(table_view.viewport().mapToGlobal(pos))


class IssuesToolbar(QWidget):
    """Thanh công cụ bộ lọc 3 cấp độ (Mức, Trạng thái, Công cụ) và ô tìm kiếm."""

    filters_changed = pyqtSignal(str, str, str)
    search_changed = pyqtSignal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.combo_filter_sev = QComboBox(self)
        self.combo_filter_status = QComboBox(self)
        self.combo_filter_tool = QComboBox(self)
        self.search_input = QLineEdit(self)
        self._khoi_tao_giao_dien()

    def _khoi_tao_giao_dien(self) -> None:
        """Khởi tạo các bộ lọc combobox và ô nhập từ khóa tìm kiếm."""
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        for label, value in _SEVERITY_OPTIONS:
            self.combo_filter_sev.addItem(label, value)
        for label, value in _STATUS_OPTIONS:
            self.combo_filter_status.addItem(label, value)
        for label, value in _TOOL_OPTIONS:
            self.combo_filter_tool.addItem(label, value)

        for combo in (self.combo_filter_sev, self.combo_filter_status, self.combo_filter_tool):
            combo.currentIndexChanged.connect(self._emit_filters)

        self.search_input.setPlaceholderText(
            "Tìm kiếm theo tệp, mã kiểm thử hoặc mô tả... (Ctrl+F)"
        )
        self.search_input.setClearButtonEnabled(True)
        self.search_input.textChanged.connect(self.search_changed.emit)

        layout.addWidget(QLabel("Mức:", self))
        layout.addWidget(self.combo_filter_sev)
        layout.addWidget(QLabel("Trạng thái:", self))
        layout.addWidget(self.combo_filter_status)
        layout.addWidget(QLabel("Công cụ:", self))
        layout.addWidget(self.combo_filter_tool)
        layout.addWidget(self.search_input, 1)

    def _emit_filters(self) -> None:
        """Phát tín hiệu chứa bộ 3 giá trị lọc hiện tại."""
        sev = str(self.combo_filter_sev.currentData() or "all")
        status = str(self.combo_filter_status.currentData() or "all")
        tool = str(self.combo_filter_tool.currentData() or "all")
        self.filters_changed.emit(sev, status, tool)

    def focus_search(self) -> None:
        """Đưa con trỏ vào ô tìm kiếm và bôi đen toàn bộ văn bản."""
        self.search_input.setFocus()
        self.search_input.selectAll()

    def loc_theo_tu_khoa(self, text: str) -> None:
        """Thiết lập nội dung ô tìm kiếm."""
        self.search_input.setText(text)
