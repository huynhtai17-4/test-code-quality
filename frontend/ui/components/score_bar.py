"""Widget thanh điểm thành phần (ScoreBar) theo chuẩn giao diện kỹ thuật."""

from PyQt6.QtCore import (  # pylint: disable=no-name-in-module
    QEasingCurve,
    QPropertyAnimation,
)
from PyQt6.QtWidgets import (  # pylint: disable=no-name-in-module
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QVBoxLayout,
    QWidget,
)

from frontend.ui.theme import (
    ACCENT,
    BORDER_SOFT,
    CRITERIA_LABELS,
    DEFAULT_WEIGHTS,
    TEXT_MAIN,
)


class ScoreBar(QWidget):  # pylint: disable=too-few-public-methods
    """
    Thanh hiển thị điểm số tiêu chí thành phần (Thanh ngang mảnh 6px).

    - Nhãn tên tiêu chí bên trái, điểm số căn phải.
    - Thanh tiến độ mảnh cao đúng 6px.
    - Tooltip hiển thị tỷ trọng và điểm đóng góp khi di chuột.
    - Hỗ trợ animation mượt nhẹ (<= 350ms) từ 0 đến điểm thực tế.
    """

    def __init__(
        self,
        criterion_key: str,
        score: float = 0.0,
        weight: float | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.criterion_key = criterion_key
        self.weight = (
            weight
            if weight is not None
            else DEFAULT_WEIGHTS.get(criterion_key, 0.15)
        )
        self.score = float(score)

        self._anim: QPropertyAnimation | None = None
        self._thiet_lap_giao_dien()
        self.dat_diem_thanh_tieu_chi(self.score, self.weight, animate=False)

    def _thiet_lap_giao_dien(self) -> None:
        """Khởi tạo giao diện thanh điểm."""
        bo_cuc_chinh = QVBoxLayout(self)
        bo_cuc_chinh.setContentsMargins(0, 4, 0, 4)
        bo_cuc_chinh.setSpacing(4)

        bo_cuc_tieu_de = QHBoxLayout()
        bo_cuc_tieu_de.setContentsMargins(0, 0, 0, 0)

        tieu_de = CRITERIA_LABELS.get(self.criterion_key, self.criterion_key)
        self._lbl_title = QLabel(tieu_de, self)
        self._lbl_title.setStyleSheet(
            f"color: {TEXT_MAIN}; font-size: 13px; font-weight: 500;"
        )

        self._lbl_score = QLabel(f"{int(round(self.score))}", self)
        self._lbl_score.setStyleSheet(
            f"color: {TEXT_MAIN}; font-size: 13px; font-weight: 600;"
        )

        bo_cuc_tieu_de.addWidget(self._lbl_title)
        bo_cuc_tieu_de.addStretch()
        bo_cuc_tieu_de.addWidget(self._lbl_score)

        self._bar = QProgressBar(self)
        self._bar.setRange(0, 100)
        self._bar.setValue(0)
        self._bar.setTextVisible(False)
        self._bar.setFixedHeight(6)
        self._bar.setStyleSheet(
            "QProgressBar {"
            f"    background-color: {BORDER_SOFT};"
            "    border: none;"
            "    border-radius: 3px;"
            "}"
            "QProgressBar::chunk {"
            f"    background-color: {ACCENT};"
            "    border-radius: 3px;"
            "}"
        )

        bo_cuc_chinh.addLayout(bo_cuc_tieu_de)
        bo_cuc_chinh.addWidget(self._bar)

    def dat_diem_thanh_tieu_chi(
        self,
        score: float,
        weight: float | None = None,
        animate: bool = True,
    ) -> None:
        """Cập nhật điểm số, trọng số và hiệu ứng thanh tiến trình."""
        self.score = max(0.0, min(100.0, float(score)))
        if weight is not None:
            self.weight = max(0.0, min(1.0, float(weight)))

        diem_nguyen = int(round(self.score))

        if self.score >= 80.0:
            mau_thanh = "#10B981"
        elif self.score >= 70.0:
            mau_thanh = "#3B82F6"
        elif self.score >= 60.0:
            mau_thanh = "#F59E0B"
        elif self.score >= 50.0:
            mau_thanh = "#F97316"
        else:
            mau_thanh = "#EF4444"

        self._lbl_score.setText(f"{diem_nguyen}")
        self._lbl_score.setStyleSheet(
            f"color: {mau_thanh}; font-size: 13px; font-weight: 600;"
        )
        self._bar.setStyleSheet(
            "QProgressBar {"
            f"    background-color: {BORDER_SOFT};"
            "    border: none;"
            "    border-radius: 3px;"
            "}"
            "QProgressBar::chunk {"
            f"    background-color: {mau_thanh};"
            "    border-radius: 3px;"
            "}"
        )

        phan_tram_trong_so = int(round(self.weight * 100))
        diem_dong_gop = round(self.score * self.weight, 1)
        chuoi_goi_y = (
            f"Trọng số: {phan_tram_trong_so}% "
            f"(Đóng góp {diem_dong_gop:.1f} điểm vào điểm tổng)"
        )
        self.setToolTip(chuoi_goi_y)
        self._bar.setToolTip(chuoi_goi_y)

        if animate:
            if self._anim and self._anim.state() == QPropertyAnimation.State.Running:
                self._anim.stop()

            self._anim = QPropertyAnimation(self._bar, b"value", self)
            self._anim.setDuration(300)
            self._anim.setStartValue(self._bar.value())
            self._anim.setEndValue(diem_nguyen)
            self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
            self._anim.start()
        else:
            self._bar.setValue(diem_nguyen)
