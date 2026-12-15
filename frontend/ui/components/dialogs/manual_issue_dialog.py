"""Hộp thoại thêm mới lỗi phát hiện thủ công cho phiên phân tích."""

from __future__ import annotations

from typing import Any

from PyQt6.QtCore import Qt  # pylint: disable=no-name-in-module
from PyQt6.QtWidgets import (  # pylint: disable=no-name-in-module
    QComboBox,
    QDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from frontend.ui.theme import SEV_CRITICAL


class ManualIssueDialog(QDialog):  # pylint: disable=too-few-public-methods
    """
    Hộp thoại thêm lỗi phát hiện thủ công (ManualIssueDialog).

    Cho phép kiểm thử viên ghi nhận các lỗi logic hoặc bảo mật vào phiên quét.
    """

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Thêm lỗi phát hiện thủ công")
        self.setModal(True)
        self.resize(520, 480)

        self.file_edit = QLineEdit()
        self.file_edit.setPlaceholderText("ví dụ: backend/database/db.py")

        self.line_spin = QSpinBox()
        self.line_spin.setRange(1, 100000)
        self.line_spin.setValue(1)

        self.sev_combo = QComboBox()
        self.sev_combo.addItem("Nghiêm trọng", "critical")
        self.sev_combo.addItem("Cao", "high")
        self.sev_combo.addItem("Trung bình", "medium")
        self.sev_combo.addItem("Thấp", "low")
        self.sev_combo.setCurrentIndex(2)

        self.rule_edit = QLineEdit()
        self.rule_edit.setPlaceholderText("ví dụ: SEC-CUSTOM-01 hoặc CWE-89")

        self.message_edit = QTextEdit()
        self.message_edit.setPlaceholderText(
            "Mô tả chi tiết nguyên nhân rủi ro hoặc lỗ hổng bảo mật phát hiện..."
        )
        self.message_edit.setMinimumHeight(100)

        self.note_edit = QLineEdit()
        self.note_edit.setPlaceholderText("Ghi chú hướng khắc phục hoặc khuyến nghị xử lý...")

        self.error_label = QLabel()
        self.error_label.setStyleSheet(f"color: {SEV_CRITICAL}; font-size: 12px;")
        self.error_label.setVisible(False)

        self._khoi_tao_bo_cuc()

    def _khoi_tao_bo_cuc(self) -> None:
        """Thiết lập bố cục form nhập liệu và nút thao tác."""
        bo_cuc_chinh = QVBoxLayout(self)
        bo_cuc_chinh.setSpacing(12)
        bo_cuc_chinh.setContentsMargins(20, 20, 20, 20)

        bo_cuc_bieu_mau = QFormLayout()
        bo_cuc_bieu_mau.setSpacing(10)
        bo_cuc_bieu_mau.setLabelAlignment(Qt.AlignmentFlag.AlignRight)

        bo_cuc_bieu_mau.addRow("Đường dẫn tệp (*):", self.file_edit)
        bo_cuc_bieu_mau.addRow("Số dòng:", self.line_spin)
        bo_cuc_bieu_mau.addRow("Mức độ nghiêm trọng:", self.sev_combo)
        bo_cuc_bieu_mau.addRow("Tiêu đề / Mã kiểm thử:", self.rule_edit)
        bo_cuc_bieu_mau.addRow("Mô tả chi tiết (*):", self.message_edit)
        bo_cuc_bieu_mau.addRow("Ghi chú khắc phục:", self.note_edit)

        bo_cuc_chinh.addLayout(bo_cuc_bieu_mau)
        bo_cuc_chinh.addWidget(self.error_label)

        bo_cuc_nut = QHBoxLayout()
        bo_cuc_nut.addStretch()

        nut_huy = QPushButton("Hủy")
        nut_huy.clicked.connect(self.reject)

        nut_luu = QPushButton("Lưu lỗi")
        nut_luu.setProperty("role", "primary")
        nut_luu.clicked.connect(self._khi_luu)

        bo_cuc_nut.addWidget(nut_huy)
        bo_cuc_nut.addWidget(nut_luu)
        bo_cuc_chinh.addLayout(bo_cuc_nut)

        self.file_edit.setFocus()

    def _khi_luu(self) -> None:
        """Xác thực tính hợp lệ của dữ liệu trước khi hoàn tất."""
        duong_dan_tep = self.file_edit.text().strip()
        mo_ta = self.message_edit.toPlainText().strip()

        if not duong_dan_tep:
            self.error_label.setText("Đường dẫn tệp tin không được để trống.")
            self.error_label.setVisible(True)
            self.file_edit.setFocus()
            return

        if not mo_ta:
            self.error_label.setText("Mô tả chi tiết lỗ hổng không được để trống.")
            self.error_label.setVisible(True)
            self.message_edit.setFocus()
            return

        self.error_label.setVisible(False)
        self.accept()

    def get_issue_data(self) -> dict[str, Any]:
        """Lấy dictionary thông tin lỗi đã nhập."""
        return {
            "file_path": self.file_edit.text().strip(),
            "line_number": self.line_spin.value(),
            "severity": self.sev_combo.currentData(),
            "rule_code": self.rule_edit.text().strip() or "MANUAL-01",
            "message": self.message_edit.toPlainText().strip(),
            "note": self.note_edit.text().strip() or None,
            "tool": "manual",
        }
