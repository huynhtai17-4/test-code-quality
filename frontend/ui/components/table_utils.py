"""Hàm tiện ích chuẩn hóa hiển thị QTableView theo phong cách kỹ thuật tối giản."""

from PyQt6.QtCore import Qt  # pylint: disable=no-name-in-module
from PyQt6.QtWidgets import (  # pylint: disable=no-name-in-module
    QAbstractItemView,
    QHeaderView,
    QTableView,
)


def chuan_hoa_giao_dien_bang(
    table: QTableView,
    stretch_col: int,
    numeric_cols: tuple[int, ...] = (),
) -> None:
    """
    Chuẩn hóa bảng dữ liệu theo chuẩn kỹ thuật (ArtCraft):
    - Tiêu đề cột căn trái (các cột số do model căn phải).
    - Duy nhất một cột co giãn (stretch_col), các cột khác vừa nội dung (ResizeToContents).
    - Ẩn vạch dọc, ẩn xen kẽ màu hàng, đường kẻ ngang mảnh.
    - Hàng cao 40px thoải mái, không có focus outline.
    """
    _ = numeric_cols  # Danh sách cột số được model xử lý căn phải
    h_header = table.horizontalHeader()
    h_header.setDefaultAlignment(
        Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
    )
    h_header.setHighlightSections(False)
    h_header.setSortIndicatorShown(False)
    h_header.setMinimumSectionSize(75)
    h_header.setStretchLastSection(False)
    h_header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
    if stretch_col >= 0:
        h_header.setSectionResizeMode(stretch_col, QHeaderView.ResizeMode.Stretch)

    v_header = table.verticalHeader()
    v_header.setVisible(False)
    v_header.setDefaultSectionSize(40)

    table.setShowGrid(False)
    table.setAlternatingRowColors(False)
    table.setFocusPolicy(Qt.FocusPolicy.NoFocus)
    table.setTextElideMode(Qt.TextElideMode.ElideMiddle)
    table.setWordWrap(False)
    table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
