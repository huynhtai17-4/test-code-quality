"""Component giao diện Tab thống kê chi tiết theo từng tệp tin (AnalysisFilesTab)."""

from __future__ import annotations

from PyQt6.QtCore import QAbstractItemModel  # pylint: disable=no-name-in-module
from PyQt6.QtWidgets import (  # pylint: disable=no-name-in-module
    QTableView,
    QVBoxLayout,
    QWidget,
)

from frontend.ui.components.panel import Panel
from frontend.ui.components.table_utils import chuan_hoa_giao_dien_bang


# pylint: disable=too-few-public-methods
class AnalysisFilesTab(QWidget):
    """Tab 2: Hiển thị bảng tổng kết các chỉ số kỹ thuật và số lỗi theo từng file."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.table = QTableView(self)
        self._khoi_tao_giao_dien()

    def _khoi_tao_giao_dien(self) -> None:
        """Khởi tạo bố cục bảng tệp tin trong Panel."""
        v_layout = QVBoxLayout(self)
        v_layout.setContentsMargins(16, 16, 16, 16)
        v_layout.setSpacing(10)

        panel = Panel(self)
        p_layout = QVBoxLayout(panel)
        p_layout.setContentsMargins(0, 0, 0, 0)

        chuan_hoa_giao_dien_bang(self.table, stretch_col=0, numeric_cols=(1, 2, 3, 4, 5, 6, 7))
        self.table.setSelectionMode(QTableView.SelectionMode.SingleSelection)
        self.table.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        self.table.setSortingEnabled(True)

        p_layout.addWidget(self.table)
        v_layout.addWidget(panel)

    def set_model(self, model: QAbstractItemModel) -> None:
        """Thiết lập Data Model hoặc Proxy Model cho bảng tệp tin."""
        self.table.setModel(model)
