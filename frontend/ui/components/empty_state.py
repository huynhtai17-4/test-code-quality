"""Widget trạng thái rỗng (EmptyState) theo chuẩn thiết kế kỹ thuật."""

from PyQt6.QtCore import Qt, pyqtSignal  # pylint: disable=no-name-in-module
from PyQt6.QtGui import (  # pylint: disable=no-name-in-module
    QColor,
    QPainter,
    QPen,
)
from PyQt6.QtWidgets import (  # pylint: disable=no-name-in-module
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from frontend.ui.theme import (
    BORDER_SOFT,
    SURFACE_ALT,
    TEXT_MAIN,
    TEXT_MUTED,
)


class _BieuTuongTrangTrong(QWidget):  # pylint: disable=too-few-public-methods
    """Khối biểu tượng hình học tối giản không dùng emoji khi chưa có SVG/PNG."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setFixedSize(54, 54)

    def paintEvent(self, _event: object) -> None:  # pylint: disable=invalid-name
        """Vẽ biểu tượng trang tài liệu viền mỏng phẳng, thanh lịch."""
        but_ve = QPainter(self)
        but_ve.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Nền hộp bo góc 8px
        but_ve.setPen(QPen(QColor(BORDER_SOFT), 1))
        but_ve.setBrush(QColor(SURFACE_ALT))
        but_ve.drawRoundedRect(3, 3, 48, 48, 6, 6)

        # 3 dòng ngang mô phỏng văn bản/tài liệu tối giản
        net_ve = QPen(QColor(BORDER_SOFT), 2)
        net_ve.setCapStyle(Qt.PenCapStyle.RoundCap)
        but_ve.setPen(net_ve)
        but_ve.drawLine(14, 18, 30, 18)
        but_ve.drawLine(14, 26, 38, 26)
        but_ve.drawLine(14, 34, 26, 34)


class EmptyState(QWidget):
    """
    Widget hiển thị trạng thái danh sách hoặc bảng rỗng (Không có dữ liệu).

    - Căn giữa toàn bộ nội dung với khoảng cách đệm thoáng đãng.
    - Không dùng icon emoji theo đúng tiêu chuẩn giao diện kỹ thuật.
    - Nút thao tác chính (nếu có) phát ra tín hiệu action_clicked.
    """

    action_clicked = pyqtSignal()

    def __init__(
        self,
        title: str = "Không có dữ liệu",
        description: str = "",
        action_text: str | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)

        self._thiet_lap_giao_dien()
        self.dat_noi_dung_trong(title, description, action_text)

    def _thiet_lap_giao_dien(self) -> None:
        """Thiết lập cấu trúc bố cục căn giữa."""
        bo_cuc = QVBoxLayout(self)
        bo_cuc.setContentsMargins(32, 48, 32, 48)
        bo_cuc.setSpacing(14)
        bo_cuc.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setMinimumHeight(240)

        # 1. Khối biểu tượng
        widget_bieu_tuong = _BieuTuongTrangTrong(self)
        bo_cuc.addWidget(widget_bieu_tuong, alignment=Qt.AlignmentFlag.AlignCenter)

        # 2. Tiêu đề chính
        self._lbl_title = QLabel("", self)
        self._lbl_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._lbl_title.setStyleSheet(
            f"color: {TEXT_MAIN};"
            "font-size: 16px;"
            "font-weight: 600;"
            "margin-top: 4px;"
        )
        bo_cuc.addWidget(self._lbl_title)

        # 3. Dòng mô tả chi tiết / Hướng dẫn
        self._lbl_desc = QLabel("", self)
        self._lbl_desc.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._lbl_desc.setWordWrap(True)
        self._lbl_desc.setMinimumWidth(320)
        self._lbl_desc.setMaximumWidth(480)
        self._lbl_desc.setStyleSheet(
            f"color: {TEXT_MUTED};"
            "font-size: 13px;"
            "line-height: 1.5;"
            "padding: 4px 0;"
        )
        bo_cuc.addWidget(self._lbl_desc)

        # 4. Nút hành động chính (Tuỳ chọn)
        self._btn_action = QPushButton("", self)
        self._btn_action.setProperty("role", "primary")
        self._btn_action.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_action.setStyleSheet(
            "QPushButton {"
            "  background-color: #0F172A;"
            "  color: #FFFFFF;"
            "  border: 1px solid #0F172A;"
            "  border-radius: 4px;"
            "  padding: 8px 24px;"
            "  font-weight: 600;"
            "  font-size: 13px;"
            "  min-height: 36px;"
            "}"
            "QPushButton:hover {"
            "  background-color: #1E293B;"
            "  border-color: #1E293B;"
            "}"
            "QPushButton:pressed {"
            "  background-color: #020617;"
            "}"
        )
        self._btn_action.clicked.connect(self.action_clicked.emit)
        bo_cuc.addWidget(self._btn_action, alignment=Qt.AlignmentFlag.AlignCenter)

    def dat_noi_dung_trong(
        self,
        title: str,
        description: str = "",
        action_text: str | None = None,
    ) -> None:
        """Cập nhật nội dung tiêu đề, mô tả và nút bấm."""
        self._lbl_title.setText(str(title).strip())

        mo_ta_sach = str(description).strip()
        if mo_ta_sach:
            self._lbl_desc.setText(mo_ta_sach)
            self._lbl_desc.show()
        else:
            self._lbl_desc.hide()

        if action_text and action_text.strip():
            self._btn_action.setText(action_text.strip())
            self._btn_action.setVisible(True)
        else:
            self._btn_action.setVisible(False)

    def dat_tieu_de(self, title: str) -> None:
        """Cập nhật riêng tiêu đề chính."""
        self._lbl_title.setText(str(title).strip())

    def set_description(self, description: str) -> None:
        """Cập nhật riêng mô tả chi tiết."""
        mo_ta_sach = str(description).strip()
        self._lbl_desc.setText(mo_ta_sach)
        self._lbl_desc.setVisible(bool(mo_ta_sach))

    def set_action_text(self, action_text: str | None) -> None:
        """Cập nhật nhãn nút hành động chính (truyền None để ẩn)."""
        co_chu = bool(action_text and action_text.strip())
        if co_chu and action_text:
            self._btn_action.setText(action_text.strip())
        self._btn_action.setVisible(co_chu)
