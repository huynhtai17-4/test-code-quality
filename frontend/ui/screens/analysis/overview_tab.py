"""Component giao diện Tab Tổng quan chỉ số kiểm định (AnalysisOverviewTab)."""

from __future__ import annotations

from typing import Any

from PyQt6.QtCore import Qt, pyqtSignal  # pylint: disable=no-name-in-module
from PyQt6.QtWidgets import (  # pylint: disable=no-name-in-module
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from frontend.ui.components.severity_badge import SeverityBadge
from frontend.ui.theme import (
    BORDER_SOFT,
    SURFACE,
    TEXT_MAIN,
    TEXT_MUTED,
)


# pylint: disable=too-many-instance-attributes
class AnalysisOverviewTab(QWidget):
    """Tab 1: Hiển thị 4 mức độ nghiêm trọng và 3 chỉ số tổng quan tệp tin/dòng mã/lỗi."""

    jump_to_issues_requested = pyqtSignal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)

        self._lbl_crit_cnt = QLabel("0", self)
        self._lbl_high_cnt = QLabel("0", self)
        self._lbl_med_cnt = QLabel("0", self)
        self._lbl_low_cnt = QLabel("0", self)

        self._lbl_files = QLabel("—", self)
        self._lbl_loc = QLabel("—", self)
        self._lbl_issues = QLabel("—", self)

        self._lbl_ai_overview = QLabel("Chưa có nhận xét từ AI.", self)
        self._lbl_ai_verdict = QLabel("", self)
        self._lbl_ai_actions = QLabel("", self)
        self.ai_review_card: QFrame | None = None

        self._khoi_tao_giao_dien()

    def _khoi_tao_giao_dien(self) -> None:
        """Khởi tạo bố cục các thẻ mức độ lỗi và hàng thống kê."""
        bo_cuc_doc = QVBoxLayout(self)
        bo_cuc_doc.setContentsMargins(16, 16, 16, 16)
        bo_cuc_doc.setSpacing(16)

        bo_cuc_doc.addLayout(self._tao_hang_muc_do_loi())
        bo_cuc_doc.addLayout(self._tao_hang_chi_so())
        bo_cuc_doc.addWidget(self._tao_the_nhan_xet_ai())

        thanh_chuyen = QHBoxLayout()
        thanh_chuyen.addStretch()
        nut_chuyen = QPushButton("Xem toàn bộ danh sách lỗi trong bảng Issues →", self)
        nut_chuyen.setProperty("role", "primary")
        nut_chuyen.setFixedHeight(34)
        nut_chuyen.setCursor(Qt.CursorShape.PointingHandCursor)
        nut_chuyen.clicked.connect(self.jump_to_issues_requested.emit)
        thanh_chuyen.addWidget(nut_chuyen)
        bo_cuc_doc.addLayout(thanh_chuyen)
        bo_cuc_doc.addStretch()

    def _tao_hang_muc_do_loi(self) -> QHBoxLayout:
        """Tạo hàng 4 thẻ mức độ lỗi."""
        hang_muc_do = QHBoxLayout()
        hang_muc_do.setSpacing(14)

        cac_muc = (
            ("Critical", self._lbl_crit_cnt),
            ("High", self._lbl_high_cnt),
            ("Medium", self._lbl_med_cnt),
            ("Low", self._lbl_low_cnt),
        )
        for muc_do, nhan_dem in cac_muc:
            o_the = QFrame(self)
            o_the.setObjectName("StatCard")
            o_the.setStyleSheet(
                f"QFrame#StatCard {{ background-color: {SURFACE};"
                f" border: 1px solid {BORDER_SOFT}; border-radius: 6px; }}"
                f"QLabel {{ border: none; background: transparent; }}"
            )
            bo_cuc_the = QVBoxLayout(o_the)
            bo_cuc_the.setContentsMargins(14, 12, 14, 12)
            bo_cuc_the.setSpacing(8)
            bo_cuc_the.setAlignment(Qt.AlignmentFlag.AlignCenter)

            huy_hieu = SeverityBadge(muc_do, show_vietnamese=True, parent=o_the)
            nhan_dem.setStyleSheet(
                f"font-size: 24px; font-weight: bold; color: {TEXT_MAIN};"
                f" border: none; background: transparent;"
            )

            bo_cuc_the.addWidget(huy_hieu)
            bo_cuc_the.addWidget(nhan_dem)
            hang_muc_do.addWidget(o_the)
        return hang_muc_do

    def _tao_hang_chi_so(self) -> QHBoxLayout:
        """Tạo hàng thống kê số lượng file, LOC và tổng lỗi."""
        hang_thong_tin = QHBoxLayout()
        hang_thong_tin.setSpacing(14)

        cac_chi_so = (
            ("Tổng số tệp tin", self._lbl_files),
            ("Tổng số dòng mã", self._lbl_loc),
            ("Tổng số lỗi phát hiện", self._lbl_issues),
        )
        for tieu_de, nhan_gia_tri in cac_chi_so:
            hop_muc = QFrame(self)
            hop_muc.setObjectName("StatCard")
            hop_muc.setStyleSheet(
                f"QFrame#StatCard {{ background-color: {SURFACE};"
                f" border: 1px solid {BORDER_SOFT}; border-radius: 6px; }}"
                f"QLabel {{ border: none; background: transparent; }}"
            )
            bo_cuc_hop = QVBoxLayout(hop_muc)
            bo_cuc_hop.setContentsMargins(16, 12, 16, 12)
            bo_cuc_hop.setSpacing(6)

            nhan_tieu_de = QLabel(tieu_de, hop_muc)
            nhan_tieu_de.setStyleSheet(
                f"color: {TEXT_MUTED}; font-size: 12px; font-weight: 500;"
                f" border: none; background: transparent;"
            )
            nhan_gia_tri.setStyleSheet(
                f"font-size: 24px; font-weight: bold; color: {TEXT_MAIN};"
                f" border: none; background: transparent;"
            )

            bo_cuc_hop.addWidget(nhan_tieu_de)
            bo_cuc_hop.addWidget(nhan_gia_tri)
            hang_thong_tin.addWidget(hop_muc)
        return hang_thong_tin

    def cap_nhat_nhan_muc_do_loi(self, sev_dist: dict[str, int]) -> None:
        """Cập nhật số lượng lỗi cho 4 mức độ Critical, High, Medium, Low."""
        nghiem_trong = int(sev_dist.get("Critical") or sev_dist.get("critical") or 0)
        cao = int(sev_dist.get("High") or sev_dist.get("high") or 0)
        trung_binh = int(sev_dist.get("Medium") or sev_dist.get("medium") or 0)
        thap = int(sev_dist.get("Low") or sev_dist.get("low") or 0)
        self._lbl_crit_cnt.setText(str(nghiem_trong))
        self._lbl_high_cnt.setText(str(cao))
        self._lbl_med_cnt.setText(str(trung_binh))
        self._lbl_low_cnt.setText(str(thap))

    def cap_nhat_so_luong_tong_quan(
        self,
        files_count: Any,
        total_loc: Any,
        total_issues: Any,
    ) -> None:
        """Cập nhật các nhãn số lượng tệp tin, dòng mã và tổng số lỗi."""
        self._lbl_files.setText(str(files_count) if files_count is not None else "—")
        self._lbl_loc.setText(str(total_loc) if total_loc is not None else "—")
        self._lbl_issues.setText(str(total_issues) if total_issues is not None else "0")

    def lay_thong_ke_hien_thi(self) -> tuple[str, str, str]:
        """Lấy giá trị chuỗi hiển thị tệp tin, LOC và tổng lỗi."""
        return self._lbl_files.text(), self._lbl_loc.text(), self._lbl_issues.text()

    def _tao_the_nhan_xet_ai(self) -> QWidget:
        """Tạo khối hiển thị nhận định tổng hợp và lộ trình khắc phục của AI."""
        the = QFrame(self)
        the.setObjectName("AiReviewCard")
        the.setStyleSheet(
            f"QFrame#AiReviewCard {{ background-color: {SURFACE};"
            f" border: 1px solid {BORDER_SOFT}; border-radius: 6px; }}"
            f"QLabel {{ border: none; background: transparent; }}"
        )
        bo_cuc = QVBoxLayout(the)
        bo_cuc.setContentsMargins(18, 14, 18, 14)
        bo_cuc.setSpacing(8)

        nhan_tieu_de = QLabel("Đánh giá tổng hợp & Lộ trình khắc phục (AI)", the)
        nhan_tieu_de.setStyleSheet(f"font-size: 13px; font-weight: 700; color: {TEXT_MAIN};")
        bo_cuc.addWidget(nhan_tieu_de)

        self._lbl_ai_overview.setWordWrap(True)
        self._lbl_ai_overview.setStyleSheet(f"font-size: 12px; color: {TEXT_MAIN};")
        bo_cuc.addWidget(self._lbl_ai_overview)

        self._lbl_ai_verdict.setWordWrap(True)
        self._lbl_ai_verdict.setStyleSheet(f"font-size: 12px; font-weight: 600; color: {TEXT_MUTED};")
        bo_cuc.addWidget(self._lbl_ai_verdict)

        self._lbl_ai_actions.setWordWrap(True)
        self._lbl_ai_actions.setStyleSheet(f"font-size: 12px; color: {TEXT_MUTED};")
        bo_cuc.addWidget(self._lbl_ai_actions)

        self.ai_review_card = the
        return the

    def cap_nhat_nhan_xet_ai(self, review: dict[str, Any] | None) -> None:
        """Cập nhật nội dung nhận xét và đề xuất hành động từ AI."""
        if not review or not isinstance(review, dict):
            self._lbl_ai_overview.setText("Chưa có nhận xét từ AI.")
            self._lbl_ai_verdict.setText("")
            self._lbl_ai_actions.setText("")
            return

        tong_quan = str(review.get("overview") or "").strip()
        nhan_dinh = str(review.get("security_verdict") or "").strip()
        hanh_dong = review.get("priority_actions") or []

        self._lbl_ai_overview.setText(tong_quan or "Chưa có nhận xét tổng quan.")
        if nhan_dinh:
            self._lbl_ai_verdict.setText(f"Nhận định an ninh: {nhan_dinh}")
        else:
            self._lbl_ai_verdict.setText("")

        if hanh_dong and isinstance(hanh_dong, list):
            van_ban_hanh_dong = "Lộ trình ưu tiên:\n" + "\n".join(
                f"• {muc}" for muc in hanh_dong
            )
            self._lbl_ai_actions.setText(van_ban_hanh_dong)
        else:
            self._lbl_ai_actions.setText("")
