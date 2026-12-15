"""Component hiển thị khối điểm số tổng quan và 6 tiêu chí kiểm định (AnalysisScoreBlock)."""

from __future__ import annotations

from PyQt6.QtCore import Qt  # pylint: disable=no-name-in-module
from PyQt6.QtWidgets import (  # pylint: disable=no-name-in-module
    QFrame,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from frontend.ui.components.grade_label import GradeLabel
from frontend.ui.components.score_bar import ScoreBar
from frontend.ui.theme import (
    BORDER_SOFT,
    SURFACE,
    TEXT_MAIN,
    TEXT_MUTED,
    lay_phong_chu_code,
)
from frontend.utils.score_utils import (
    xep_loai_theo_diem,
    lay_mau_theo_diem,
)

_KHOA_TIEU_CHI = (
    "complexity",
    "security",
    "pylint",
    "health",
    "dependency",
    "malware",
)


# pylint: disable=too-few-public-methods
class AnalysisScoreBlock(QFrame):
    """Khối hiển thị xếp loại chữ cái, điểm số tổng, 2 thẻ chỉ số và 6 thanh tiêu chí."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setStyleSheet(
            f"QFrame {{ background-color: {SURFACE};"
            f" border: 1px solid {BORDER_SOFT}; border-radius: 6px; }}"
        )

        self._grade_label = GradeLabel("A", 100.0, self)
        self._lbl_quality_val: QLabel | None = None
        self._lbl_security_val: QLabel | None = None
        self._score_bars: dict[str, ScoreBar] = {}

        self._khoi_tao_giao_dien()

    def _khoi_tao_giao_dien(self) -> None:
        """Khởi tạo bố cục 3 cột: Xếp loại, 2 Thẻ chỉ số và 6 Thanh tiêu chí."""
        bo_cuc_ngang = QHBoxLayout(self)
        bo_cuc_ngang.setContentsMargins(20, 16, 20, 16)
        bo_cuc_ngang.setSpacing(20)

        # Cột 1: GradeLabel
        cot_trai = QWidget(self)
        cot_trai.setFixedWidth(200)
        bo_cuc_trai = QVBoxLayout(cot_trai)
        bo_cuc_trai.setContentsMargins(0, 0, 0, 0)
        bo_cuc_trai.addWidget(self._grade_label, alignment=Qt.AlignmentFlag.AlignCenter)
        bo_cuc_ngang.addWidget(cot_trai)

        # Cột 2: Chất lượng Code & An toàn Bảo mật
        cot_giua = QWidget(self)
        cot_giua.setFixedWidth(240)
        bo_cuc_giua = QVBoxLayout(cot_giua)
        bo_cuc_giua.setContentsMargins(0, 0, 0, 0)
        bo_cuc_giua.setSpacing(10)

        the_chat_luong, self._lbl_quality_val = self._tao_the_phang(
            "Chất lượng Code",
            "Cấu trúc, PEP8, độ phức tạp",
            cot_giua,
        )
        the_bao_mat, self._lbl_security_val = self._tao_the_phang(
            "An toàn Bảo mật",
            "SAST, CVE, hành vi mã độc",
            cot_giua,
        )
        bo_cuc_giua.addWidget(the_chat_luong)
        bo_cuc_giua.addWidget(the_bao_mat)
        bo_cuc_ngang.addWidget(cot_giua)

        # Đường phân cách dọc
        duong_doc = QFrame(self)
        duong_doc.setFixedWidth(1)
        duong_doc.setStyleSheet(f"background-color: {BORDER_SOFT}; border: none;")
        bo_cuc_ngang.addWidget(duong_doc)

        # Cột 3: 6 thanh tiêu chí ScoreBar
        cot_phai = QWidget(self)
        bo_cuc_phai = QVBoxLayout(cot_phai)
        bo_cuc_phai.setContentsMargins(0, 0, 0, 0)
        bo_cuc_phai.setSpacing(8)

        for khoa in _KHOA_TIEU_CHI:
            thanh_diem = ScoreBar(khoa, score=0.0, parent=cot_phai)
            self._score_bars[khoa] = thanh_diem
            bo_cuc_phai.addWidget(thanh_diem)

        bo_cuc_ngang.addWidget(cot_phai, stretch=1)

    @staticmethod
    def _tao_the_phang(
        tieu_de: str,
        phu_de: str,
        cha: QWidget,
    ) -> tuple[QFrame, QLabel]:
        """Tạo thẻ chỉ số phẳng nền SURFACE, viền BORDER_SOFT, bo góc 6px."""
        the = QFrame(cha)
        the.setStyleSheet(
            f"QFrame {{ background-color: {SURFACE}; border: 1px solid {BORDER_SOFT}; "
            f"border-radius: 6px; }} QLabel {{ border: none; background: transparent; }}"
        )
        bo_cuc_doc = QVBoxLayout(the)
        bo_cuc_doc.setContentsMargins(12, 8, 12, 8)
        bo_cuc_doc.setSpacing(2)

        nhan_tieu_de = QLabel(tieu_de, the)
        nhan_tieu_de.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 11px; font-weight: 600;")

        nhan_diem = QLabel("— / 100", the)
        nhan_diem.setFont(lay_phong_chu_code(14))
        nhan_diem.setStyleSheet(f"color: {TEXT_MAIN}; font-weight: bold;")

        nhan_phu_de = QLabel(phu_de, the)
        nhan_phu_de.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 10px;")

        bo_cuc_doc.addWidget(nhan_tieu_de)
        bo_cuc_doc.addWidget(nhan_diem)
        bo_cuc_doc.addWidget(nhan_phu_de)
        return the, nhan_diem

    @staticmethod
    def _cap_nhat_nhan_chi_so(nhan: QLabel | None, diem: float) -> None:
        """Cập nhật giá trị hiển thị và màu sắc cho thẻ chỉ số."""
        if not nhan:
            return
        diem_gioi_han = max(0.0, min(100.0, diem))
        mau_sac = lay_mau_theo_diem(diem_gioi_han)
        xep_loai = xep_loai_theo_diem(diem_gioi_han)
        nhan.setText(f"{diem_gioi_han:.1f} / 100  ({xep_loai})")
        nhan.setStyleSheet(f"color: {mau_sac}; font-weight: bold;")

    def cap_nhat_khoi_diem_so(
        self,
        total_score: float,
        grade: str,
        quality_score: float,
        security_score: float,
        crit_scores: dict[str, float],
    ) -> None:
        """Cập nhật toàn bộ điểm tổng kết, xếp loại và các tiêu chí chi tiết."""
        self._grade_label.dat_xep_loai_va_diem(grade, total_score)
        self._cap_nhat_nhan_chi_so(self._lbl_quality_val, quality_score)
        self._cap_nhat_nhan_chi_so(self._lbl_security_val, security_score)

        for khoa, thanh_diem in self._score_bars.items():
            thanh_diem.dat_diem_thanh_tieu_chi(float(crit_scores.get(khoa, 0.0)))
