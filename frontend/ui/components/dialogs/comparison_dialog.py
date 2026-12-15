"""Hộp thoại so sánh chi tiết điểm số giữa hai phiên phân tích (6 tiêu chí + Tổng điểm)."""

from __future__ import annotations

from typing import Any

from PyQt6.QtCore import Qt  # pylint: disable=no-name-in-module
from PyQt6.QtGui import QColor  # pylint: disable=no-name-in-module
from PyQt6.QtWidgets import (  # pylint: disable=no-name-in-module
    QAbstractItemView,
    QDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from frontend.ui.table_models.history_table_model import lay_diem_6_tieu_chi
from frontend.ui.theme import (
    CRITERIA_LABELS,
    GRADE_A,
    GRADE_F,
    TEXT_MUTED,
    dinh_dang_ngay_gio,
)

_KHOA_TIEU_CHI = (
    "complexity",
    "security",
    "pylint",
    "health",
    "dependency",
    "malware",
)


def _dinh_dang_do_lech(do_lech: float) -> tuple[str, QColor]:
    """Tạo chuỗi ký tự hiển thị độ lệch kèm màu sắc trực quan."""
    if do_lech > 0.001:
        return f"▲ +{do_lech:.2f}", QColor(GRADE_A)
    if do_lech < -0.001:
        return f"▼ {do_lech:.2f}", QColor(GRADE_F)
    return "— 0.00", QColor(TEXT_MUTED)


class ComparisonDialog(QDialog):  # pylint: disable=too-few-public-methods
    """
    Hộp thoại đối chiếu kết quả chi tiết giữa hai phiên quét được chọn.

    Hiển thị độ lệch delta theo 6 tiêu chí + dòng điểm tổng kết (7 dòng x 4 cột).
    """

    def __init__(
        self,
        session_a: dict[str, Any],
        session_b: dict[str, Any],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("So sánh kết quả giữa hai phiên phân tích")
        self.setModal(True)
        self.resize(680, 460)

        self.old_sess, self.new_sess = self._sap_xep_phien(session_a, session_b)
        self._khoi_tao_giao_dien()

    @staticmethod
    def _sap_xep_phien(
        phien_1: dict[str, Any],
        phien_2: dict[str, Any],
    ) -> tuple[dict[str, Any], dict[str, Any]]:
        """Phân loại phiên quét cũ hơn và mới hơn."""
        thoi_gian_1 = str(phien_1.get("started_at") or phien_1.get("completed_at") or "")
        thoi_gian_2 = str(phien_2.get("started_at") or phien_2.get("completed_at") or "")
        if thoi_gian_1 and thoi_gian_2 and thoi_gian_1 < thoi_gian_2:
            return phien_1, phien_2
        if phien_1.get("id", 0) < phien_2.get("id", 0):
            return phien_1, phien_2
        return phien_2, phien_1

    def _khoi_tao_giao_dien(self) -> None:
        """Xây dựng bảng đối chiếu và nút đóng."""
        bo_cuc_chinh = QVBoxLayout(self)
        bo_cuc_chinh.setContentsMargins(20, 18, 20, 18)
        bo_cuc_chinh.setSpacing(14)

        nhan_mo_ta = QLabel(
            "Đối chiếu điểm số 6 tiêu chí chất lượng & an toàn mã nguồn giữa hai lần kiểm định:"
        )
        nhan_mo_ta.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 13px;")
        bo_cuc_chinh.addWidget(nhan_mo_ta)

        bang = self._tao_bang_so_sanh()
        bo_cuc_chinh.addWidget(bang, 1)

        bo_cuc_nut = QHBoxLayout()
        bo_cuc_nut.addStretch()

        nut_dong = QPushButton("Đóng")
        nut_dong.setProperty("role", "primary")
        nut_dong.clicked.connect(self.accept)

        bo_cuc_nut.addWidget(nut_dong)
        bo_cuc_chinh.addLayout(bo_cuc_nut)

    def _lay_tieu_de_so_sanh(self) -> list[str]:
        """Tạo danh sách tiêu đề 4 cột cho bảng so sánh."""
        ma_cu = self.old_sess.get("id", "—")
        ma_moi = self.new_sess.get("id", "—")
        ngay_cu = dinh_dang_ngay_gio(
            self.old_sess.get("started_at") or self.old_sess.get("completed_at")
        )
        ngay_moi = dinh_dang_ngay_gio(
            self.new_sess.get("started_at") or self.new_sess.get("completed_at")
        )
        return [
            "Tiêu chí đánh giá",
            f"Phiên cũ (#{ma_cu} · {ngay_cu})",
            f"Phiên mới (#{ma_moi} · {ngay_moi})",
            "Độ lệch (Δ)",
        ]

    def _tao_bang_so_sanh(self) -> QTableWidget:
        """Tạo bảng đối chiếu 7 dòng (6 tiêu chí + Điểm tổng kết) x 4 cột."""
        tieu_de = self._lay_tieu_de_so_sanh()
        tong_dong = len(_KHOA_TIEU_CHI) + 1
        bang = QTableWidget(tong_dong, 4)
        bang.setHorizontalHeaderLabels(tieu_de)
        bang.verticalHeader().setVisible(False)
        bang.setAlternatingRowColors(True)
        bang.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        bang.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)

        thanh_tieu_de = bang.horizontalHeader()
        thanh_tieu_de.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for chi_so in range(1, 4):
            thanh_tieu_de.setSectionResizeMode(chi_so, QHeaderView.ResizeMode.ResizeToContents)

        diem_cu = lay_diem_6_tieu_chi(self.old_sess)
        diem_moi = lay_diem_6_tieu_chi(self.new_sess)

        for dong, khoa in enumerate(_KHOA_TIEU_CHI):
            gia_tri_cu = diem_cu.get(khoa, 0.0)
            gia_tri_moi = diem_moi.get(khoa, 0.0)
            self._dien_dong_so_sanh(
                bang,
                dong,
                CRITERIA_LABELS.get(khoa, khoa),
                (f"{gia_tri_cu:.1f}", f"{gia_tri_moi:.1f}"),
                gia_tri_moi - gia_tri_cu,
            )

        self._dien_dong_tong_ket(bang, len(_KHOA_TIEU_CHI))
        return bang

    def _dien_dong_tong_ket(self, bang: QTableWidget, chi_so_dong: int) -> None:
        """Điền dòng điểm tổng kết ở hàng cuối cùng."""
        tong_cu = float(self.old_sess.get("total_score") or 0.0)
        tong_moi = float(self.new_sess.get("total_score") or 0.0)
        xep_loai_cu = str(self.old_sess.get("grade") or "—").upper()
        xep_loai_moi = str(self.new_sess.get("grade") or "—").upper()
        self._dien_dong_so_sanh(
            bang,
            chi_so_dong,
            "Điểm tổng kết",
            (f"{tong_cu:.1f} ({xep_loai_cu})", f"{tong_moi:.1f} ({xep_loai_moi})"),
            tong_moi - tong_cu,
            la_tong=True,
        )

    @staticmethod
    def _dien_dong_so_sanh(  # pylint: disable=too-many-arguments,too-many-positional-arguments
        bang: QTableWidget,
        dong: int,
        ten: str,
        van_ban: tuple[str, str],
        do_lech: float,
        la_tong: bool = False,
    ) -> None:
        """Điền dữ liệu đối chiếu và định dạng độ lệch màu sắc cho từng dòng."""
        chuoi_lech, mau_lech = _dinh_dang_do_lech(do_lech)

        o_ten = QTableWidgetItem(ten)
        o_cu = QTableWidgetItem(van_ban[0])
        o_moi = QTableWidgetItem(van_ban[1])
        o_lech = QTableWidgetItem(chuoi_lech)

        can_phai = int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        o_cu.setTextAlignment(can_phai)
        o_moi.setTextAlignment(can_phai)
        o_lech.setTextAlignment(can_phai)
        o_lech.setForeground(mau_lech)

        if la_tong:
            phong = o_ten.font()
            phong.setBold(True)
            for o in (o_ten, o_cu, o_moi, o_lech):
                o.setFont(phong)

        bang.setItem(dong, 0, o_ten)
        bang.setItem(dong, 1, o_cu)
        bang.setItem(dong, 2, o_moi)
        bang.setItem(dong, 3, o_lech)
