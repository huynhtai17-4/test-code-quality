"""Widget thông báo nội dòng (InlineNotice) phẳng theo chuẩn giao diện kỹ thuật."""

from PyQt6.QtCore import Qt, pyqtSignal  # pylint: disable=no-name-in-module
from PyQt6.QtWidgets import (  # pylint: disable=no-name-in-module
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QWidget,
)

from frontend.ui.theme import (
    ACCENT,
    BORDER,
    BORDER_SOFT,
    SEV_CRITICAL,
    SEV_HIGH,
    SURFACE,
    SURFACE_ALT,
    TEXT_MAIN,
    TEXT_MUTED,
)

_MAU_THONG_BAO: dict[str, str] = {
    "info": ACCENT,
    "warning": SEV_HIGH,
    "error": SEV_CRITICAL,
    "offline": TEXT_MUTED,
}


class InlineNotice(QFrame):
    """
    Thanh thông báo phẳng đặt nội dòng trong trang hoặc phía trên bảng dữ liệu.

    - Nền SURFACE_ALT, viền mảnh 1px BORDER_SOFT, bo góc 4px.
    - Thanh vạch màu chỉ thị 3px bên trái ứng với loại thông báo (info/warning/error/offline).
    - Hỗ trợ nút phụ bên phải (Thử lại, Bỏ qua...) phát tín hiệu action_clicked/retry_clicked.
    """

    action_clicked = pyqtSignal()
    retry_clicked = pyqtSignal()

    def __init__(
        self,
        message: str = "",
        notice_type: str = "info",
        action_text: str | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._message = message
        self._notice_type = notice_type
        self._action_text = action_text

        self._thiet_lap_giao_dien()
        self.dat_thong_bao(message, notice_type, action_text)

    def _thiet_lap_giao_dien(self) -> None:
        """Khởi tạo cấu trúc giao diện thông báo."""
        self.setStyleSheet(
            "InlineNotice {"
            f"    background-color: {SURFACE_ALT};"
            f"    border: 1px solid {BORDER_SOFT};"
            "    border-radius: 4px;"
            "}"
        )

        bo_cuc = QHBoxLayout(self)
        bo_cuc.setContentsMargins(12, 8, 12, 8)
        bo_cuc.setSpacing(10)
        bo_cuc.setAlignment(Qt.AlignmentFlag.AlignVCenter)

        self._indicator_bar = QWidget(self)
        self._indicator_bar.setFixedWidth(3)
        self._indicator_bar.setFixedHeight(18)
        bo_cuc.addWidget(self._indicator_bar)

        self._lbl_message = QLabel("", self)
        self._lbl_message.setStyleSheet(
            f"color: {TEXT_MAIN};"
            "font-size: 13px;"
            "border: none;"
            "background: transparent;"
        )
        self._lbl_message.setWordWrap(True)
        bo_cuc.addWidget(self._lbl_message, stretch=1)

        self._btn_action = QPushButton("", self)
        self._btn_action.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_action.setStyleSheet(
            "QPushButton {"
            f"    background-color: {SURFACE};"
            f"    border: 1px solid {BORDER};"
            "    border-radius: 4px;"
            "    padding: 3px 10px;"
            "    font-size: 12px;"
            "    font-weight: 500;"
            f"    color: {TEXT_MAIN};"
            "}"
            "QPushButton:hover {"
            f"    background-color: {SURFACE_ALT};"
            f"    border-color: {TEXT_MUTED};"
            "}"
        )
        self._btn_action.clicked.connect(self._khi_nhan_nut_hanh_dong)
        bo_cuc.addWidget(self._btn_action)

    def _khi_nhan_nut_hanh_dong(self) -> None:
        """Điều phối tín hiệu khi người dùng nhấn nút hành động."""
        self.action_clicked.emit()
        self.retry_clicked.emit()

    def dat_thong_bao(
        self,
        message: str,
        notice_type: str = "info",
        action_text: str | None = None,
    ) -> None:
        """Cập nhật toàn bộ thông điệp, kiểu cảnh báo và nút hành động."""
        self._message = str(message).strip()
        self._notice_type = str(notice_type).strip().lower()
        self._action_text = action_text

        mau_sac = _MAU_THONG_BAO.get(self._notice_type, ACCENT)
        self._indicator_bar.setStyleSheet(
            f"background-color: {mau_sac}; border-radius: 1px; border: none;"
        )

        self._lbl_message.setText(self._message)

        if action_text and action_text.strip():
            self._btn_action.setText(action_text.strip())
            self._btn_action.show()
        else:
            self._btn_action.hide()

    def hien_thi_thong_bao(
        self,
        message: str,
        notice_type: str = "info",
        action_text: str | None = None,
    ) -> None:
        """Cập nhật nội dung thông báo và hiển thị thanh cảnh báo ngay lập tức."""
        self.dat_thong_bao(message, notice_type, action_text)
        self.show()

    def set_message(self, message: str) -> None:
        """Cập nhật nội dung thông báo."""
        self.dat_thong_bao(message, self._notice_type, self._action_text)

    def set_notice_type(self, notice_type: str) -> None:
        """Cập nhật loại cảnh báo ('info', 'warning', 'error', 'offline')."""
        self.dat_thong_bao(self._message, notice_type, self._action_text)

    def set_action_text(self, action_text: str | None) -> None:
        """Cập nhật nhãn nút phụ (truyền None để ẩn)."""
        self.dat_thong_bao(self._message, self._notice_type, action_text)
