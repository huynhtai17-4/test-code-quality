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
    tieu_de_ngang = table.horizontalHeader()
    tieu_de_ngang.setDefaultAlignment(
        Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
    )
    tieu_de_ngang.setHighlightSections(False)
    tieu_de_ngang.setSortIndicatorShown(False)
    tieu_de_ngang.setMinimumSectionSize(75)
    tieu_de_ngang.setStretchLastSection(False)
    tieu_de_ngang.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
    if stretch_col >= 0:
        tieu_de_ngang.setSectionResizeMode(stretch_col, QHeaderView.ResizeMode.Stretch)

    tieu_de_doc = table.verticalHeader()
    tieu_de_doc.setVisible(False)
    tieu_de_doc.setDefaultSectionSize(40)

    table.setShowGrid(False)
    table.setAlternatingRowColors(False)
    table.setFocusPolicy(Qt.FocusPolicy.NoFocus)
    table.setTextElideMode(Qt.TextElideMode.ElideMiddle)
    table.setWordWrap(False)
    table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
