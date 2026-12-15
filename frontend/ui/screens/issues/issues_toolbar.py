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

_TUY_CHON_MUC_DO: tuple[tuple[str, str], ...] = (
    ("Tất cả", "all"),
    ("Critical", "critical"),
    ("High", "high"),
    ("Medium", "medium"),
    ("Low", "low"),
)

_TUY_CHON_TRANG_THAI: tuple[tuple[str, str], ...] = (
    ("Tất cả", "all"),
    ("Chưa sửa", "open"),
    ("Đang sửa", "in_progress"),
    ("Đã sửa", "fixed"),
    ("Báo sai", "ignored"),
)

_TUY_CHON_CONG_CU: tuple[tuple[str, str], ...] = (
    ("Tất cả", "all"),
    ("Bandit", "bandit"),
    ("Pylint", "pylint"),
    ("Flake8", "flake8"),
    ("Radon", "radon"),
    ("Đa ngôn ngữ", "multi-lang"),
    ("Pip-audit", "pip-audit"),
    ("Npm-audit", "npm-audit"),
    ("Mã độc & AST", "malware-ast"),
    ("Sức khỏe dự án", "project-health"),
    ("Manual", "manual"),
)


def build_issues_table_container(
    parent: QWidget,
    table_view: QTableView,
    proxy_model: Any,
    table_stack: QStackedLayout,
) -> QWidget:
    """Khởi tạo khung bảng lỗi kèm PillBadgeDelegate, Panel và EmptyState."""
    khung_chua = QWidget(parent)
    bo_cuc_khung = QVBoxLayout(khung_chua)
    bo_cuc_khung.setContentsMargins(0, 0, 0, 0)

    table_view.setModel(proxy_model)
    table_view.setItemDelegateForColumn(1, PillBadgeDelegate("severity", table_view))
    table_view.setItemDelegateForColumn(2, PillBadgeDelegate("status", table_view))
    table_view.setItemDelegateForColumn(3, PillBadgeDelegate("tool", table_view))
    chuan_hoa_giao_dien_bang(table_view, stretch_col=4, numeric_cols=())
    table_view.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
    table_view.setSortingEnabled(True)
    table_view.sortByColumn(1, Qt.SortOrder.AscendingOrder)
    table_view.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)

    khung_bang = Panel(parent)
    bo_cuc_bang = QVBoxLayout(khung_bang)
    bo_cuc_bang.setContentsMargins(0, 0, 0, 0)
    bo_cuc_bang.addWidget(table_view)

    trang_thai_trong = EmptyState(
        title="Không tìm thấy lỗi nào",
        description="Không có lỗi nào khớp với bộ lọc hiện tại hoặc dự án chưa có lỗi.",
        parent=parent,
    )
    table_stack.addWidget(khung_bang)
    table_stack.addWidget(trang_thai_trong)
    bo_cuc_khung.addLayout(table_stack)
    return khung_chua


def confirm_delete_issues(parent: QWidget, count: int) -> bool:
    """Hiển thị hộp thoại xác nhận xóa nhiều lỗi đã chọn."""
    tra_loi = QMessageBox.question(
        parent,
        "Xác nhận xóa lỗi",
        f"Bạn có chắc chắn muốn xóa {count} lỗi đã chọn khỏi hệ thống?\n"
        "Thao tác này sẽ xóa vĩnh viễn dữ liệu và không thể hoàn tác.",
        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        QMessageBox.StandardButton.No,
    )
    return tra_loi == QMessageBox.StandardButton.Yes


def get_selected_issues(
    table_view: QTableView,
    proxy_model: Any,
    table_model: Any,
) -> list[dict[str, Any]]:
    """Trích xuất danh sách bản ghi lỗi đang được chọn trên bảng."""
    vung_chon = table_view.selectionModel()
    if not vung_chon:
        return []
    vai_tro = Qt.ItemDataRole.UserRole
    danh_sach_tho = [
        table_model.data(proxy_model.mapToSource(chi_muc), vai_tro)
        for chi_muc in vung_chon.selectedRows()
    ]
    return [muc for muc in danh_sach_tho if isinstance(muc, dict)]


def show_issues_context_menu(
    parent: QWidget,
    table_view: QTableView,
    pos: Any,
    on_status: Callable[[str], None],
    on_delete: Callable[[], None],
) -> None:
    """Hiển thị menu ngữ cảnh chuột phải đổi trạng thái hoặc xóa lỗi."""
    trinh_don = QMenu(parent)
    trinh_don_trang_thai = trinh_don.addMenu("Chuyển trạng thái sang")
    for nhan, gia_tri_trang_thai in _TUY_CHON_TRANG_THAI[1:]:
        hanh_dong = trinh_don_trang_thai.addAction(nhan)
        hanh_dong.triggered.connect(
            lambda _chon=False, tt=gia_tri_trang_thai: on_status(tt)
        )
    trinh_don.addSeparator()
    trinh_don.addAction("Xóa lỗi đã chọn").triggered.connect(on_delete)
    trinh_don.exec(table_view.viewport().mapToGlobal(pos))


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
        bo_cuc = QHBoxLayout(self)
        bo_cuc.setContentsMargins(0, 0, 0, 0)
        bo_cuc.setSpacing(10)

        for nhan, gia_tri in _TUY_CHON_MUC_DO:
            self.combo_filter_sev.addItem(nhan, gia_tri)
        for nhan, gia_tri in _TUY_CHON_TRANG_THAI:
            self.combo_filter_status.addItem(nhan, gia_tri)
        for nhan, gia_tri in _TUY_CHON_CONG_CU:
            self.combo_filter_tool.addItem(nhan, gia_tri)

        for hop_chon in (
            self.combo_filter_sev,
            self.combo_filter_status,
            self.combo_filter_tool,
        ):
            hop_chon.currentIndexChanged.connect(self._phat_bo_loc)

        self.search_input.setPlaceholderText(
            "Tìm kiếm theo tệp, mã kiểm thử hoặc mô tả..."
        )
        self.search_input.setClearButtonEnabled(True)
        self.search_input.textChanged.connect(self.search_changed.emit)

        bo_cuc.addWidget(QLabel("Mức:", self))
        bo_cuc.addWidget(self.combo_filter_sev)
        bo_cuc.addWidget(QLabel("Trạng thái:", self))
        bo_cuc.addWidget(self.combo_filter_status)
        bo_cuc.addWidget(QLabel("Công cụ:", self))
        bo_cuc.addWidget(self.combo_filter_tool)
        bo_cuc.addWidget(self.search_input, 1)

    def _phat_bo_loc(self) -> None:
        """Phát tín hiệu chứa bộ 3 giá trị lọc hiện tại."""
        muc_do = str(self.combo_filter_sev.currentData() or "all")
        trang_thai = str(self.combo_filter_status.currentData() or "all")
        cong_cu = str(self.combo_filter_tool.currentData() or "all")
        self.filters_changed.emit(muc_do, trang_thai, cong_cu)

    def focus_search(self) -> None:
        """Đưa con trỏ vào ô tìm kiếm và bôi đen toàn bộ văn bản."""
        self.search_input.setFocus()
        self.search_input.selectAll()

    def loc_theo_tu_khoa(self, text: str) -> None:
        """Thiết lập nội dung ô tìm kiếm."""
        self.search_input.setText(text)
