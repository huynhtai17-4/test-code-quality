"""Widget chấm tròn trạng thái lỗi (StatusDot)."""

from PyQt6.QtCore import Qt  # pylint: disable=no-name-in-module
from PyQt6.QtGui import (  # pylint: disable=no-name-in-module
    QColor,
    QPaintEvent,
    QPainter,
)
from PyQt6.QtWidgets import (  # pylint: disable=no-name-in-module
    QHBoxLayout,
    QLabel,
    QWidget,
)

from frontend.ui.theme import (
    STATUS_COLORS,
    STATUS_LABELS,
    TEXT_MAIN,
)


class _ChamTron(QWidget):  # pylint: disable=too-few-public-methods
    """Thành phần vẽ chấm tròn 8x8px khử răng cưa bằng QPainter."""

    def __init__(self, color_hex: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.color_hex = color_hex
        self.setFixedSize(8, 8)

    def set_color(self, color_hex: str) -> None:
        """Cập nhật màu chấm tròn và vẽ lại."""
        self.color_hex = color_hex
        self.update()

    def paintEvent(self, _event: QPaintEvent | None) -> None:  # pylint: disable=invalid-name
        """Vẽ chấm tròn 8x8px hoàn hảo."""
        but_ve = QPainter(self)
        but_ve.setRenderHint(QPainter.RenderHint.Antialiasing)
        but_ve.setPen(Qt.PenStyle.NoPen)
        but_ve.setBrush(QColor(self.color_hex))
        but_ve.drawEllipse(0, 0, 8, 8)


class StatusDot(QWidget):  # pylint: disable=too-few-public-methods
    """
    Widget hiển thị trạng thái xử lý lỗi (Chấm tròn 8px + nhãn chữ).

    Không tô màu toàn bộ nền ô bảng, chỉ hiển thị chấm tròn màu và chữ màu chính.
    """

    def __init__(
        self,
        status: str = "open",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)

        self.layout = QHBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.layout.setSpacing(6)

        self._dot = _ChamTron(STATUS_COLORS.get(status, "#B42318"), self)
        self._label = QLabel("", self)
        self._label.setStyleSheet(
            f"color: {TEXT_MAIN}; font-size: 13px; font-weight: normal;"
        )

        self.layout.addWidget(self._dot)
        self.layout.addWidget(self._label)
        self.layout.addStretch()

        self.dat_trang_thai_cham_tron(status)

    def dat_trang_thai_cham_tron(self, status: str) -> None:
        """Cập nhật trạng thái xử lý và màu sắc tương ứng."""
        trang_thai_sach = str(status).strip().lower()
        mau_sac = STATUS_COLORS.get(trang_thai_sach, STATUS_COLORS["open"])
        van_ban = STATUS_LABELS.get(trang_thai_sach, "Chưa sửa")

        self._dot.set_color(mau_sac)
        self._label.setText(van_ban)
