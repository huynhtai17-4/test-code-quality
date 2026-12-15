"""Delegate vẽ huy hiệu dạng viên thuốc (Pill Badge) theo phong cách ArtCraft cho QTableView."""

from PyQt6.QtCore import QModelIndex, QRectF, Qt  # pylint: disable=no-name-in-module
from PyQt6.QtGui import (  # pylint: disable=no-name-in-module
    QBrush,
    QColor,
    QFont,
    QPainter,
    QPen,
)
from PyQt6.QtWidgets import (  # pylint: disable=no-name-in-module
    QStyle,
    QStyledItemDelegate,
    QStyleOptionViewItem,
)

from frontend.ui.theme import lay_phong_chu_code

_CAU_HINH_VIEN_MUC_DO: dict[str, dict[str, str]] = {
    "Critical": {"bg": "#FEE2E2", "border": "#FCA5A5", "text": "#991B1B"},
    "High": {"bg": "#FFEDD5", "border": "#FDBA74", "text": "#9A3412"},
    "Medium": {"bg": "#FEF3C7", "border": "#FCD34D", "text": "#92400E"},
    "Low": {"bg": "#E0F2FE", "border": "#BAE6FD", "text": "#075985"},
}

_CAU_HINH_VIEN_TRANG_THAI: dict[str, dict[str, str]] = {
    "chưa sửa": {"bg": "#F1F5F9", "border": "#CBD5E1", "text": "#475569", "icon": "•"},
    "đang sửa": {"bg": "#EFF6FF", "border": "#BFDBFE", "text": "#1D4ED8", "icon": "⚙"},
    "đã sửa": {"bg": "#ECFDF5", "border": "#A7F3D0", "text": "#047857", "icon": "✔"},
    "báo sai": {"bg": "#F3F4F6", "border": "#E5E7EB", "text": "#6B7280", "icon": "✕"},
}

_CAU_HINH_VIEN_CONG_CU: dict[str, dict[str, str]] = {
    "pip-audit": {"bg": "#F8FAFC", "border": "#E2E8F0", "text": "#334155"},
    "npm-audit": {"bg": "#FFFBEB", "border": "#FDE68A", "text": "#B45309"},
    "bandit": {"bg": "#FFF1F2", "border": "#FFE4E6", "text": "#BE123C"},
    "radon": {"bg": "#F0FDF4", "border": "#DCFCE7", "text": "#15803D"},
    "pylint": {"bg": "#EFF6FF", "border": "#DBEAFE", "text": "#1D4ED8"},
    "mã độc": {"bg": "#FEF2F2", "border": "#FECACA", "text": "#991B1B"},
    "malware": {"bg": "#FEF2F2", "border": "#FECACA", "text": "#991B1B"},
    "flake8": {"bg": "#FAF5FF", "border": "#F3E8FF", "text": "#6B21A8"},
    "đa ngôn ngữ": {"bg": "#ECFEFF", "border": "#A5F3FC", "text": "#0E7490"},
    "multi_lang": {"bg": "#ECFEFF", "border": "#A5F3FC", "text": "#0E7490"},
    "sức khỏe dự án": {"bg": "#EEF2FF", "border": "#C7D2FE", "text": "#3730A3"},
    "project_health": {"bg": "#EEF2FF", "border": "#C7D2FE", "text": "#3730A3"},
}

_CAU_HINH_VIEN_XEP_LOAI: dict[str, dict[str, str]] = {
    "A": {"bg": "#ECFDF5", "border": "#A7F3D0", "text": "#047857"},
    "B": {"bg": "#EFF6FF", "border": "#BFDBFE", "text": "#1D4ED8"},
    "C": {"bg": "#FEF3C7", "border": "#FCD34D", "text": "#92400E"},
    "D": {"bg": "#FFEDD5", "border": "#FDBA74", "text": "#9A3412"},
    "F": {"bg": "#FEE2E2", "border": "#FCA5A5", "text": "#991B1B"},
}


class PillBadgeDelegate(QStyledItemDelegate):  # pylint: disable=too-few-public-methods
    """
    Delegate tùy biến vẽ các ô Mức độ, Trạng thái và Công cụ thành huy hiệu pill.

    - Nền bo góc 4px với viền nhẹ và màu chữ tương phản cao.
    - Duy trì hiệu ứng hover và selection của bảng.
    """

    def __init__(self, mode: str = "severity", parent: object | None = None) -> None:
        super().__init__(parent)  # type: ignore[arg-type]
        self.mode = mode
        self._font_badge: QFont = lay_phong_chu_code(10)
        self._font_badge.setBold(True)

    def paint(  # pylint: disable=too-many-locals
        self,
        painter: QPainter | None,
        option: QStyleOptionViewItem,
        index: QModelIndex,
    ) -> None:
        """Vẽ ô hiển thị dạng viên thuốc hoặc mặc định."""
        if painter is None:
            return

        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        if option.state & QStyle.StateFlag.State_Selected:
            painter.fillRect(option.rect, QColor("#E2E8F0"))
        elif option.state & QStyle.StateFlag.State_MouseOver:
            painter.fillRect(option.rect, QColor("#F8FAFC"))

        painter.setPen(QPen(QColor("#F1F5F9"), 1))
        diem_1 = option.rect.bottomLeft()
        diem_2 = option.rect.bottomRight()
        painter.drawLine(diem_1.x(), diem_1.y(), diem_2.x(), diem_2.y())

        van_ban = str(index.data(Qt.ItemDataRole.DisplayRole) or "").strip()
        cau_hinh_vien = self._lay_cau_hinh_theo_chu(van_ban)

        if not cau_hinh_vien:
            painter.restore()
            super().paint(painter, option, index)
            return

        painter.setFont(self._font_badge)
        do_chu = painter.fontMetrics()
        rong_chu = do_chu.horizontalAdvance(van_ban)
        rong_vien = max(rong_chu + 16, 60)
        cao_vien = 22

        khung_o = option.rect
        vien_x = khung_o.x() + 8
        vien_y = khung_o.y() + (khung_o.height() - cao_vien) / 2
        khung_vien = QRectF(vien_x, vien_y, rong_vien, cao_vien)

        painter.setBrush(QBrush(QColor(cau_hinh_vien["bg"])))
        painter.setPen(QPen(QColor(cau_hinh_vien["border"]), 1))
        painter.drawRoundedRect(khung_vien, 4.0, 4.0)

        painter.setPen(QPen(QColor(cau_hinh_vien["text"])))
        painter.drawText(khung_vien, Qt.AlignmentFlag.AlignCenter, van_ban)

        painter.restore()

    def _lay_cau_hinh_theo_chu(self, van_ban: str) -> dict[str, str] | None:
        """Trích xuất bảng cấu hình màu sắc tương ứng."""
        chu_sach = (
            van_ban.lower()
            .replace("•", "")
            .replace("●", "")
            .replace("⚙", "")
            .replace("✔", "")
            .replace("✕", "")
            .strip()
        )

        if self.mode == "severity":
            for khoa, cau_hinh in _CAU_HINH_VIEN_MUC_DO.items():
                if khoa.lower() == chu_sach:
                    return cau_hinh
        elif self.mode == "status":
            for khoa, cau_hinh in _CAU_HINH_VIEN_TRANG_THAI.items():
                if khoa in chu_sach:
                    return cau_hinh
        elif self.mode == "tool":
            for khoa, cau_hinh in _CAU_HINH_VIEN_CONG_CU.items():
                if khoa in chu_sach:
                    return cau_hinh
        elif self.mode == "grade":
            chu_hoa = van_ban.strip().upper()
            if chu_hoa in _CAU_HINH_VIEN_XEP_LOAI:
                return _CAU_HINH_VIEN_XEP_LOAI[chu_hoa]

        return None
