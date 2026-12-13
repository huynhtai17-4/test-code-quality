"""Component thanh điều hướng bên trái (SidebarWidget) cho cửa sổ chính."""

from __future__ import annotations

from PyQt6.QtCore import QSize, Qt, pyqtSignal  # pylint: disable=no-name-in-module
from PyQt6.QtGui import (  # pylint: disable=no-name-in-module
    QColor,
    QIcon,
    QPainter,
    QPen,
    QPixmap,
)
from PyQt6.QtWidgets import (  # pylint: disable=no-name-in-module
    QButtonGroup,
    QFrame,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from frontend import config
from frontend.ui import theme

_NAV_ITEMS: tuple[tuple[int, str, str, str], ...] = (
    (0, "projects", "Dự án", "Quản lý danh sách dự án (Ctrl+1)"),
    (1, "analysis", "Phân tích", "Phân tích và kiểm định chất lượng mã nguồn (Ctrl+2)"),
    (2, "issues", "Lỗi phát hiện", "Chi tiết lỗi phát hiện và đề xuất khắc phục (Ctrl+3)"),
    (3, "history", "Lịch sử quét", "Lịch sử các phiên quét và so sánh chất lượng (Ctrl+4)"),
)


def _paint_icon_pixmap(icon_type: str, color_hex: str, size: int = 16) -> QPixmap:
    """Vẽ icon tối giản nét mảnh 1.5px bằng QPainter cho Sidebar."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    pen = QPen(QColor(color_hex), 1.5)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    painter.setPen(pen)

    if icon_type == "projects":
        painter.drawLine(2, 3, 5, 3)
        painter.drawLine(5, 3, 7, 5)
        painter.drawLine(7, 5, 14, 5)
        painter.drawLine(14, 5, 14, 13)
        painter.drawLine(14, 13, 2, 13)
        painter.drawLine(2, 13, 2, 3)
    elif icon_type == "analysis":
        painter.drawLine(3, 13, 3, 8)
        painter.drawLine(6, 13, 6, 4)
        painter.drawLine(10, 13, 10, 7)
        painter.drawLine(13, 13, 13, 3)
        painter.drawLine(2, 14, 14, 14)
    elif icon_type == "issues":
        painter.drawLine(8, 2, 14, 13)
        painter.drawLine(14, 13, 2, 13)
        painter.drawLine(2, 13, 8, 2)
        painter.drawLine(8, 5, 8, 9)
        painter.drawPoint(8, 11)
    elif icon_type == "history":
        painter.drawEllipse(2, 2, 12, 12)
        painter.drawLine(8, 4, 8, 8)
        painter.drawLine(8, 8, 11, 8)
    elif icon_type == "settings":
        painter.drawEllipse(4, 4, 8, 8)
        painter.drawLine(8, 1, 8, 3)
        painter.drawLine(8, 13, 8, 15)
        painter.drawLine(1, 8, 3, 8)
        painter.drawLine(13, 8, 15, 8)
        painter.drawLine(3, 3, 5, 5)
        painter.drawLine(11, 11, 13, 13)
        painter.drawLine(3, 13, 5, 11)
        painter.drawLine(11, 5, 13, 3)

    painter.end()
    return pixmap


def _create_sidebar_icon(icon_type: str) -> QIcon:
    """Tạo QIcon 2 trạng thái: bình thường (#64748B) và kích hoạt (#FFFFFF)."""
    icon = QIcon()
    icon.addPixmap(_paint_icon_pixmap(icon_type, "#64748B"), QIcon.Mode.Normal, QIcon.State.Off)
    icon.addPixmap(_paint_icon_pixmap(icon_type, "#FFFFFF"), QIcon.Mode.Normal, QIcon.State.On)
    return icon


class SidebarWidget(QFrame):
    """Cột điều hướng bên trái cố định 188px kèm thẻ trạng thái máy chủ."""

    tab_selected = pyqtSignal(int)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("Sidebar")
        self.setFixedWidth(theme.SIDEBAR_WIDTH)

        self._btn_group = QButtonGroup(self)
        self._btn_group.setExclusive(True)
        self._lbl_server_status: QLabel | None = None

        self._khoi_tao_giao_dien()

    def _khoi_tao_giao_dien(self) -> None:
        """Khởi tạo logo, nhóm nút điều hướng và thẻ trạng thái kết nối."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 12)
        layout.setSpacing(2)

        lbl_logo = QLabel("Code Quality", self)
        lbl_logo.setObjectName("SidebarLogo")
        lbl_logo.setStyleSheet(
            "color: #0F172A; font-size: 15px; font-weight: 700; padding: 16px 16px 12px 16px;"
        )
        layout.addWidget(lbl_logo)

        for idx, icon_key, label, tooltip in _NAV_ITEMS:
            btn = self._build_nav_button(icon_key, label, tooltip)
            self._btn_group.addButton(btn, idx)
            layout.addWidget(btn)

        layout.addStretch()
        layout.addWidget(self._create_server_card())

        separator = QFrame(self)
        separator.setObjectName("SidebarSeparator")
        separator.setFrameShape(QFrame.Shape.HLine)
        layout.addWidget(separator)

        btn_settings = self._build_nav_button(
            "settings",
            "Cài đặt",
            "Cài đặt kết nối máy chủ và trọng số đánh giá (Ctrl+5)",
        )
        self._btn_group.addButton(btn_settings, 4)
        layout.addWidget(btn_settings)

        self._btn_group.idClicked.connect(self.tab_selected.emit)
        self.set_active_tab(0)

    def _build_nav_button(self, icon_key: str, text: str, tooltip: str) -> QPushButton:
        """Tạo nút điều hướng có icon 2 trạng thái và tooltip phím tắt."""
        btn = QPushButton(text, self)
        btn.setToolTip(tooltip)
        btn.setIcon(_create_sidebar_icon(icon_key))
        btn.setIconSize(QSize(16, 16))
        btn.setCheckable(True)
        return btn

    def _create_server_card(self) -> QFrame:
        """Tạo thẻ tóm tắt kết nối máy chủ ở đáy Sidebar."""
        card = QFrame(self)
        card.setObjectName("SidebarServerCard")
        sc_layout = QVBoxLayout(card)
        sc_layout.setContentsMargins(8, 6, 8, 6)
        sc_layout.setSpacing(2)

        lbl_title = QLabel("MÁY CHỦ", card)
        lbl_title.setStyleSheet("color: #7E8B9B; font-size: 10px; font-weight: bold;")
        self._lbl_server_status = QLabel(
            f"● {config.SERVER_HOST}:{config.SERVER_PORT}",
            card,
        )
        self._lbl_server_status.setStyleSheet(
            f"color: {theme.GRADE_F}; font-size: 11px; font-weight: 500;"
        )

        sc_layout.addWidget(lbl_title)
        sc_layout.addWidget(self._lbl_server_status)
        return card

    def set_active_tab(self, index: int) -> None:
        """Đồng bộ trạng thái nút đang được chọn theo chỉ mục tab."""
        btn = self._btn_group.button(index)
        if btn and not btn.isChecked():
            btn.setChecked(True)

    def update_server_status(self, is_alive: bool, host: str, port: int) -> None:
        """Cập nhật màu sắc và địa chỉ máy chủ hiển thị ở thẻ trạng thái."""
        if self._lbl_server_status is None:
            return
        if is_alive:
            self._lbl_server_status.setText(f"● {host}:{port}")
            color = theme.GRADE_A
        else:
            self._lbl_server_status.setText("● Mất kết nối")
            color = theme.GRADE_F
        self._lbl_server_status.setStyleSheet(
            f"color: {color}; font-size: 11px; font-weight: 500;"
        )
