"""Widget hiển thị chữ cái xếp loại và điểm tổng kết (GradeLabel)."""

from PyQt6.QtCore import Qt  # pylint: disable=no-name-in-module
from PyQt6.QtWidgets import QLabel, QVBoxLayout, QWidget  # pylint: disable=no-name-in-module

from frontend.ui.theme import (
    GRADE_A,
    GRADE_COLORS,
    TEXT_MAIN,
    TEXT_MUTED,
)


class GradeLabel(QWidget):  # pylint: disable=too-few-public-methods
    """
    Điểm nhấn thị giác chính của màn hình phân tích.

    - Chữ cái xếp loại (A-F) cỡ 64px bold mang màu chuẩn.
    - Điểm số tổng đặt ngay bên dưới cỡ 26px bold (ví dụ: 82 / 100).
    - Mọi chi tiết xung quanh tối giản, thanh lịch, không đổ bóng màu mè.
    """

    def __init__(
        self,
        grade: str = "A",
        total_score: float = 100.0,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.grade = str(grade).strip().upper()
        self.total_score = float(total_score)

        self._thiet_lap_giao_dien()
        self.dat_xep_loai_va_diem(self.grade, self.total_score)

    def _thiet_lap_giao_dien(self) -> None:
        """Thiết lập bố cục chữ cái và điểm số."""
        bo_cuc = QVBoxLayout(self)
        bo_cuc.setContentsMargins(8, 8, 8, 8)
        bo_cuc.setSpacing(2)
        bo_cuc.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # Chữ cái xếp loại (64px, bold)
        self._lbl_grade = QLabel("A", self)
        self._lbl_grade.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # Điểm tổng (26px, bold)
        self._lbl_score = QLabel("100 / 100", self)
        self._lbl_score.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # Dòng chú thích nhỏ
        self._lbl_sub = QLabel("Điểm chất lượng mã nguồn", self)
        self._lbl_sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._lbl_sub.setWordWrap(False)
        self._lbl_sub.setStyleSheet(
            f"color: {TEXT_MUTED}; font-size: 11px; margin-top: 2px;"
        )

        bo_cuc.addWidget(self._lbl_grade)
        bo_cuc.addWidget(self._lbl_score)
        bo_cuc.addWidget(self._lbl_sub)

    def dat_xep_loai(self, grade: str, total_score: float | None = None) -> None:
        """Cập nhật xếp loại và điểm số (tương thích ngược cho các lời gọi set_grade)."""
        diem = self.total_score if total_score is None else float(total_score)
        self.dat_xep_loai_va_diem(grade, diem)

    def dat_xep_loai_va_diem(self, grade: str, total_score: float) -> None:
        """Cập nhật xếp loại và điểm tổng kết."""
        self.grade = str(grade).strip().upper()
        self.total_score = float(total_score)

        mau_xep_loai = GRADE_COLORS.get(self.grade, GRADE_A)
        self._lbl_grade.setText(self.grade)
        self._lbl_grade.setStyleSheet(
            "font-size: 64px;"
            "font-weight: bold;"
            f"color: {mau_xep_loai};"
            "line-height: 1;"
            "padding: 0px;"
            "margin: 0px;"
        )

        # Điểm có thể hiển thị số nguyên hoặc 1 chữ số thập phân nếu cần
        if self.total_score.is_integer():
            chuoi_diem = f"{int(self.total_score)}"
        else:
            chuoi_diem = f"{self.total_score:.1f}"

        self._lbl_score.setText(f"{chuoi_diem} / 100")
        self._lbl_score.setStyleSheet(
            "font-size: 26px;"
            "font-weight: 700;"
            f"color: {TEXT_MAIN};"
            "padding: 0px;"
            "margin: 0px;"
        )
