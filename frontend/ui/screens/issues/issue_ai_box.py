"""Component hiển thị thẩm định và đề xuất bản vá AI cho lỗi mã nguồn."""

from __future__ import annotations

from typing import Any

from PyQt6.QtCore import Qt, pyqtSignal  # pylint: disable=no-name-in-module
from PyQt6.QtGui import QFont  # pylint: disable=no-name-in-module
from PyQt6.QtWidgets import (  # pylint: disable=no-name-in-module
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from frontend.ui.theme import (
    TEXT_MAIN,
    lay_phong_chu_code,
)

_KIEU_PILL_THAM_DINH: dict[str, tuple[str, str, str]] = {
    "confirmed_risk": ("#B42318", "#FEF2F2", "#FECACA"),
    "false_positive": ("#047857", "#ECFDF5", "#A7F3D0"),
    "pending": ("#475569", "#F1F5F9", "#CBD5E1"),
}


class IssueAiBox(QFrame):
    """Khối giao diện hiển thị giải thích nguyên nhân và mã sửa lỗi từ AI."""

    explain_requested = pyqtSignal(int)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._issue_id: int | None = None

        self.setObjectName("AiDetailBox")
        self.setStyleSheet(
            "QFrame#AiDetailBox {"
            "  background-color: #F8FAFC;"
            "  border: 1px solid #E2E8F0;"
            "  border-radius: 6px;"
            "}"
        )

        self.lbl_ai_triage = QLabel("", self)
        self.txt_ai_analysis = QTextEdit(self)
        self._lbl_patch_title = QLabel("Mã sửa đề xuất", self)
        self.txt_ai_patch = QPlainTextEdit(self)
        self.btn_copy_patch = QPushButton("Sao chép mã sửa", self)
        self.btn_explain_ai = QPushButton("Phân tích bằng AI", self)

        self._khoi_tao_giao_dien()

    def _khoi_tao_giao_dien(self) -> None:
        """Khởi tạo bố cục tiêu đề, phân tích AI và khung mã đề xuất sửa."""
        bo_cuc_ai = QVBoxLayout(self)
        bo_cuc_ai.setContentsMargins(12, 8, 12, 8)
        bo_cuc_ai.setSpacing(6)

        tieu_de_ai = QHBoxLayout()
        tieu_de_ai.setSpacing(8)
        nhan_tieu_de_ai = QLabel("Thẩm định & Đề xuất sửa (AI)", self)
        nhan_tieu_de_ai.setStyleSheet(
            f"font-weight: 600; font-size: 13px; color: {TEXT_MAIN}; "
            "border: none; background: transparent;"
        )
        self.lbl_ai_triage.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_ai_triage.setVisible(False)
        tieu_de_ai.addWidget(nhan_tieu_de_ai)
        tieu_de_ai.addWidget(self.lbl_ai_triage)
        tieu_de_ai.addStretch()

        self.btn_copy_patch.setStyleSheet(
            "QPushButton {"
            "  background-color: #FFFFFF;"
            "  border: 1px solid #CBD5E1;"
            "  border-radius: 4px;"
            "  color: #0F172A;"
            "  font-size: 12px;"
            "  font-weight: 500;"
            "  min-height: 24px;"
            "  max-height: 26px;"
            "  padding: 2px 10px;"
            "}"
            "QPushButton:hover { background-color: #F1F5F9; border-color: #94A3B8; }"
        )
        self.btn_copy_patch.clicked.connect(self._khi_sao_chep_ma_sua)
        tieu_de_ai.addWidget(self.btn_copy_patch)

        self.btn_explain_ai.setStyleSheet(
            "QPushButton {"
            "  background-color: #0F172A;"
            "  border: 1px solid #0F172A;"
            "  border-radius: 4px;"
            "  color: #FFFFFF;"
            "  font-size: 12px;"
            "  font-weight: 600;"
            "  min-height: 24px;"
            "  max-height: 26px;"
            "  padding: 2px 10px;"
            "}"
            "QPushButton:hover { background-color: #1E293B; border-color: #1E293B; }"
        )
        self.btn_explain_ai.clicked.connect(self._khi_yeu_cau_ai_phan_tich)
        tieu_de_ai.addWidget(self.btn_explain_ai)
        bo_cuc_ai.addLayout(tieu_de_ai)

        self.txt_ai_analysis.setReadOnly(True)
        self.txt_ai_analysis.setStyleSheet(
            "QTextEdit {"
            "  border: none;"
            "  background: transparent;"
            "  color: #1E293B;"
            "  font-size: 12.5px;"
            "  padding: 2px 0px;"
            "  min-height: 44px;"
            "}"
        )
        self.txt_ai_analysis.setMinimumHeight(48)
        bo_cuc_ai.addWidget(self.txt_ai_analysis, 1)

        phong_sub = self._lbl_patch_title.font()
        phong_sub.setCapitalization(QFont.Capitalization.AllUppercase)
        self._lbl_patch_title.setFont(phong_sub)
        self._lbl_patch_title.setStyleSheet(
            "color: #64748B; font-size: 11px; font-weight: 600; "
            "letter-spacing: 0.4px; border: none; background: transparent;"
        )
        self._lbl_patch_title.setVisible(False)
        bo_cuc_ai.addWidget(self._lbl_patch_title)

        self.txt_ai_patch.setReadOnly(True)
        self.txt_ai_patch.setFont(lay_phong_chu_code(11))
        self.txt_ai_patch.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self.txt_ai_patch.setMinimumHeight(100)
        self.txt_ai_patch.setStyleSheet(
            "QPlainTextEdit {"
            "  background-color: #FFFFFF;"
            "  border: 1px solid #CBD5E1;"
            "  border-radius: 6px;"
            "  padding: 8px 10px;"
            f"  color: {TEXT_MAIN};"
            "}"
        )
        bo_cuc_ai.addWidget(self.txt_ai_patch, 2)

    def _ap_dung_pill_tham_dinh(self, van_ban: str, trang_thai: str) -> None:
        """Cập nhật nhãn và màu sắc pill trạng thái thẩm định AI."""
        mau_chu, mau_nen, mau_vien = _KIEU_PILL_THAM_DINH.get(
            trang_thai, _KIEU_PILL_THAM_DINH["pending"]
        )
        self.lbl_ai_triage.setText(van_ban)
        self.lbl_ai_triage.setStyleSheet(
            f"background-color: {mau_nen};"
            f"color: {mau_chu};"
            f"border: 1px solid {mau_vien};"
            "border-radius: 10px;"
            "padding: 2px 10px;"
            "font-size: 11px;"
            "font-weight: 600;"
        )
        self.lbl_ai_triage.setVisible(True)

    def _khi_sao_chep_ma_sua(self) -> None:
        """Sao chép đoạn mã sửa lỗi do AI đề xuất vào clipboard."""
        ma_sua = self.txt_ai_patch.toPlainText().strip()
        if ma_sua:
            bang_nhap = QApplication.clipboard()
            if bang_nhap:
                bang_nhap.setText(ma_sua)

    def _khi_yeu_cau_ai_phan_tich(self) -> None:
        """Phát tín hiệu yêu cầu AI phân tích lỗi hiện tại."""
        if self._issue_id:
            self.explain_requested.emit(self._issue_id)

    def hien_thi_chi_tiet_loi(self, issue: dict[str, Any]) -> None:
        """Cập nhật giao diện thẩm định và bản vá theo bản ghi lỗi hiện tại."""
        ma_tho = issue.get("id") or issue.get("issue_id")
        self._issue_id = int(ma_tho) if ma_tho else None

        phan_tich_ai = str(issue.get("ai_analysis") or "").strip()
        tham_dinh_ai = str(issue.get("ai_triage") or "").strip()
        ma_sua_ai = str(issue.get("ai_patch") or "").strip()

        if phan_tich_ai:
            la_rui_ro = tham_dinh_ai == "confirmed_risk"
            nhan_tham_dinh = "Rủi ro xác nhận" if la_rui_ro else "Nghi ngờ báo giả"
            self._ap_dung_pill_tham_dinh(
                nhan_tham_dinh, "confirmed_risk" if la_rui_ro else "false_positive"
            )
            self.txt_ai_analysis.setPlainText(phan_tich_ai)
            self.txt_ai_analysis.setVisible(True)
            self.btn_explain_ai.setVisible(False)
            co_ma_sua = bool(ma_sua_ai)
            self.txt_ai_analysis.setMaximumHeight(96 if co_ma_sua else 16777215)
            if co_ma_sua:
                self.txt_ai_patch.setPlainText(ma_sua_ai)
            else:
                self.txt_ai_patch.clear()
            self._lbl_patch_title.setVisible(co_ma_sua)
            self.txt_ai_patch.setVisible(co_ma_sua)
            self.btn_copy_patch.setVisible(co_ma_sua)
        else:
            self._ap_dung_pill_tham_dinh("Chưa thẩm định", "pending")
            self.txt_ai_analysis.setMaximumHeight(16777215)
            self.txt_ai_analysis.setPlainText(
                "Nhấn 'Phân tích bằng AI' để AI giải thích nguyên nhân và đề xuất mã sửa."
            )
            self.txt_ai_analysis.setVisible(True)
            self.txt_ai_patch.clear()
            self._lbl_patch_title.setVisible(False)
            self.txt_ai_patch.setVisible(False)
            self.btn_copy_patch.setVisible(False)
            self.btn_explain_ai.setVisible(True)

    def clear(self) -> None:
        """Xóa trắng toàn bộ nội dung AI trong khối chi tiết."""
        self._issue_id = None
        self.lbl_ai_triage.setText("")
        self.lbl_ai_triage.setVisible(False)
        self.txt_ai_analysis.clear()
        self.txt_ai_analysis.setMaximumHeight(16777215)
        self.txt_ai_patch.clear()
        self._lbl_patch_title.setVisible(False)
        self.txt_ai_patch.setVisible(False)
        self.btn_copy_patch.setVisible(False)
        self.btn_explain_ai.setVisible(False)
