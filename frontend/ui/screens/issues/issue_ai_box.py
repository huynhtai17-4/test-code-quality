"""Component hiển thị thẩm định và đề xuất bản vá AI cho lỗi mã nguồn."""

from __future__ import annotations

from typing import Any

from PyQt6.QtCore import pyqtSignal  # pylint: disable=no-name-in-module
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
    BORDER_SOFT,
    SURFACE,
    SURFACE_ALT,
    TEXT_MAIN,
    TEXT_MUTED,
    lay_phong_chu_code,
)


class IssueAiBox(QFrame):
    """Khối giao diện hiển thị giải thích nguyên nhân và mã sửa lỗi từ AI."""

    explain_requested = pyqtSignal(int)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._issue_id: int | None = None

        self.setObjectName("AiDetailBox")
        self.setStyleSheet(
            f"QFrame#AiDetailBox {{ background-color: {SURFACE_ALT}; "
            f"border: 1px solid {BORDER_SOFT}; border-radius: 4px; padding: 4px; }}"
        )

        self.lbl_ai_triage = QLabel("", self)
        self.txt_ai_analysis = QTextEdit(self)
        self.txt_ai_patch = QPlainTextEdit(self)
        self.btn_copy_patch = QPushButton("Sao chép mã sửa", self)
        self.btn_explain_ai = QPushButton("Phân tích bằng AI", self)

        self._khoi_tao_giao_dien()

    def _khoi_tao_giao_dien(self) -> None:
        """Khởi tạo bố cục tiêu đề, phân tích AI và khung mã đề xuất sửa."""
        ai_layout = QVBoxLayout(self)
        ai_layout.setContentsMargins(8, 6, 8, 6)
        ai_layout.setSpacing(6)

        ai_header = QHBoxLayout()
        ai_title = QLabel("Thẩm định & Đề xuất sửa (AI):", self)
        ai_title.setStyleSheet(
            f"font-weight: 600; font-size: 12px; color: {TEXT_MAIN}; border: none;"
        )
        self.lbl_ai_triage.setStyleSheet(
            f"font-size: 11px; font-weight: 600; color: {TEXT_MUTED}; border: none;"
        )
        ai_header.addWidget(ai_title)
        ai_header.addWidget(self.lbl_ai_triage)
        ai_header.addStretch()

        self.btn_copy_patch.setFixedHeight(26)
        self.btn_copy_patch.clicked.connect(self._on_copy_patch_clicked)
        ai_header.addWidget(self.btn_copy_patch)

        self.btn_explain_ai.setFixedHeight(26)
        self.btn_explain_ai.clicked.connect(self._on_explain_clicked)
        ai_header.addWidget(self.btn_explain_ai)
        ai_layout.addLayout(ai_header)

        self.txt_ai_analysis.setReadOnly(True)
        self.txt_ai_analysis.setStyleSheet(
            "QTextEdit { border: none; background: transparent; font-size: 12px; }"
        )
        self.txt_ai_analysis.setMinimumHeight(40)
        ai_layout.addWidget(self.txt_ai_analysis, 1)

        self.txt_ai_patch.setReadOnly(True)
        self.txt_ai_patch.setFont(lay_phong_chu_code(11))
        self.txt_ai_patch.setMinimumHeight(56)
        self.txt_ai_patch.setStyleSheet(
            f"QPlainTextEdit {{ background-color: {SURFACE}; "
            f"border: 1px solid {BORDER_SOFT}; border-radius: 3px; }}"
        )
        ai_layout.addWidget(self.txt_ai_patch, 2)

    def _on_copy_patch_clicked(self) -> None:
        """Sao chép đoạn mã sửa lỗi do AI đề xuất vào clipboard."""
        patch_text = self.txt_ai_patch.toPlainText().strip()
        if patch_text:
            clipboard = QApplication.clipboard()
            if clipboard:
                clipboard.setText(patch_text)

    def _on_explain_clicked(self) -> None:
        """Phát tín hiệu yêu cầu AI phân tích lỗi hiện tại."""
        if self._issue_id:
            self.explain_requested.emit(self._issue_id)

    def hien_thi_chi_tiet_loi(self, issue: dict[str, Any]) -> None:
        """Cập nhật giao diện thẩm định và bản vá theo bản ghi lỗi hiện tại."""
        raw_id = issue.get("id") or issue.get("issue_id")
        self._issue_id = int(raw_id) if raw_id else None

        ai_analysis = str(issue.get("ai_analysis") or "").strip()
        ai_triage = str(issue.get("ai_triage") or "").strip()
        ai_patch = str(issue.get("ai_patch") or "").strip()

        if ai_analysis:
            triage_label = (
                "Rủi ro xác nhận" if ai_triage == "confirmed_risk" else "Nghi ngờ báo giả"
            )
            self.lbl_ai_triage.setText(f"· Đánh giá: {triage_label}")
            self.txt_ai_analysis.setPlainText(ai_analysis)
            self.txt_ai_analysis.setVisible(True)
            self.btn_explain_ai.setVisible(False)
            has_patch = bool(ai_patch)
            if has_patch:
                self.txt_ai_patch.setPlainText(ai_patch)
            else:
                self.txt_ai_patch.clear()
            self.txt_ai_patch.setVisible(has_patch)
            self.btn_copy_patch.setVisible(has_patch)
        else:
            self.lbl_ai_triage.setText("· Chưa thẩm định")
            self.txt_ai_analysis.setPlainText(
                "Nhấn 'Phân tích bằng AI' để AI giải thích nguyên nhân và đề xuất mã sửa."
            )
            self.txt_ai_analysis.setVisible(True)
            self.txt_ai_patch.clear()
            self.txt_ai_patch.setVisible(False)
            self.btn_copy_patch.setVisible(False)
            self.btn_explain_ai.setVisible(True)

    def clear(self) -> None:
        """Xóa trắng toàn bộ nội dung AI trong khối chi tiết."""
        self._issue_id = None
        self.lbl_ai_triage.setText("")
        self.txt_ai_analysis.clear()
        self.txt_ai_patch.clear()
        self.txt_ai_patch.setVisible(False)
        self.btn_copy_patch.setVisible(False)
        self.btn_explain_ai.setVisible(False)
