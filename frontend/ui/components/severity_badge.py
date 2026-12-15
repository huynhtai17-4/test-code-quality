"""Widget huy hiệu mức độ nghiêm trọng (SeverityBadge)."""

from PyQt6.QtCore import Qt  # pylint: disable=no-name-in-module
from PyQt6.QtWidgets import QLabel  # pylint: disable=no-name-in-module

from frontend.ui.theme import (
    SEV_CRITICAL,
    SEV_HIGH,
    SEV_LOW,
    SEV_MEDIUM,
)

# Cấu hình màu chữ và màu nền mờ nhạt (~12-15% alpha) cho từng mức
_KIEU_HUY_HIEU: dict[str, dict[str, str]] = {
    "Critical": {
        "text": SEV_CRITICAL,
        "bg": "#FDF2F2",
        "border": "#FBD5D5",
        "label": "Nghiêm trọng",
    },
    "High": {
        "text": SEV_HIGH,
        "bg": "#FDF4EC",
        "border": "#F8D7BE",
        "label": "Cao",
    },
    "Medium": {
        "text": SEV_MEDIUM,
        "bg": "#FEFCE8",
        "border": "#FBECA7",
        "label": "Trung bình",
    },
    "Low": {
        "text": SEV_LOW,
        "bg": "#F0F4F8",
        "border": "#D8E2EA",
        "label": "Thấp",
    },
}

_KHOA_CHUAN_HOA: dict[str, str] = {
    "critical": "Critical",
    "nghiêm trọng": "Critical",
    "nghiem trong": "Critical",
    "high": "High",
    "cao": "High",
    "medium": "Medium",
    "trung bình": "Medium",
    "trung binh": "Medium",
    "low": "Low",
    "thấp": "Low",
    "thap": "Low",
    "info": "Low",
}


class SeverityBadge(QLabel):  # pylint: disable=too-few-public-methods
    """
    Huy hiệu hiển thị mức độ nghiêm trọng của lỗi mã nguồn.

    - Bo góc cố định 3px, nền mờ nhạt (alpha ~15%), chữ màu đậm chuẩn.
    - Không dùng icon emoji theo đúng tiêu chuẩn giao diện kỹ thuật.
    """

    def __init__(
        self,
        severity: str = "Low",
        show_vietnamese: bool = True,
        parent: QLabel | None = None,
    ) -> None:
        super().__init__(parent)
        self.show_vietnamese = show_vietnamese
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setFixedHeight(22)
        self.dat_muc_do_nghiem_trong(severity)

    def dat_muc_do_nghiem_trong(self, severity: str) -> None:
        """Cập nhật mức độ nghiêm trọng và định dạng giao diện tương ứng."""
        khoa_sach = str(severity).strip().lower()
        khoa_chuan = _KHOA_CHUAN_HOA.get(khoa_sach, "Low")
        thong_tin_kieu = _KIEU_HUY_HIEU[khoa_chuan]

        chuoi_hien_thi = (
            thong_tin_kieu["label"] if self.show_vietnamese else khoa_chuan
        )
        self.setText(chuoi_hien_thi)

        self.setStyleSheet(
            f"background-color: {thong_tin_kieu['bg']};"
            f"color: {thong_tin_kieu['text']};"
            f"border: 1px solid {thong_tin_kieu['border']};"
            "border-radius: 3px;"
            "padding: 2px 8px;"
            "font-size: 11px;"
            "font-weight: 600;"
        )
