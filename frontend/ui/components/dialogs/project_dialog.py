"""Hộp thoại thêm mới và chỉnh sửa thông tin dự án."""

from __future__ import annotations

from typing import Any

from PyQt6.QtCore import Qt  # pylint: disable=no-name-in-module
from PyQt6.QtWidgets import (  # pylint: disable=no-name-in-module
    QComboBox,
    QDialog,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from frontend.ui.theme import SURFACE, TEXT_MAIN


# pylint: disable=too-many-instance-attributes,too-few-public-methods
class ProjectDialog(QDialog):
    """Hộp thoại thêm mới hoặc chỉnh sửa dự án (Bo góc 8px, phím Enter/Esc)."""

    def __init__(
        self,
        project: dict[str, Any] | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._project = project
        self.is_edit_mode = project is not None

        tieu_de = "Chỉnh sửa dự án" if self.is_edit_mode else "Thêm dự án mới"
        self.setWindowTitle(tieu_de)
        self.resize(520, 360)
        self.setStyleSheet(
            f"QDialog {{ background-color: {SURFACE}; border-radius: 8px; }}"
        )

        self._txt_name = QLineEdit(self)
        self._cbo_source = QComboBox(self)
        self._txt_path = QLineEdit(self)
        self._btn_browse = QPushButton("Duyệt thư mục...", self)
        self._txt_desc = QTextEdit(self)
        self._lbl_error = QLabel("", self)
        self._btn_save = QPushButton("Lưu dự án", self)

        self._thiet_lap_giao_dien()
        if self._project:
            self._dien_du_lieu(self._project)

    def _thiet_lap_giao_dien(self) -> None:
        """Khởi tạo bố cục form nhập liệu."""
        bo_cuc = QVBoxLayout(self)
        bo_cuc.setContentsMargins(24, 20, 24, 20)
        bo_cuc.setSpacing(14)

        chu_tieu_de = "Chỉnh sửa dự án" if self.is_edit_mode else "Thêm dự án mới"
        nhan_tieu_de = QLabel(chu_tieu_de, self)
        nhan_tieu_de.setStyleSheet(f"font-size: 16px; font-weight: 600; color: {TEXT_MAIN};")
        bo_cuc.addWidget(nhan_tieu_de)

        bieu_mau = QFormLayout()
        bieu_mau.setSpacing(10)
        bieu_mau.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)

        self._txt_name.setPlaceholderText("Ví dụ: Flask, Django-Shop, Tool-Analyzer...")
        bieu_mau.addRow("Tên dự án (*):", self._txt_name)

        self._cbo_source.addItems(["Thư mục cục bộ", "Kho mã nguồn GitHub"])
        self._cbo_source.currentTextChanged.connect(self._khi_doi_loai_nguon)
        bieu_mau.addRow("Loại nguồn:", self._cbo_source)

        hop_duong_dan = QHBoxLayout()
        self._txt_path.setPlaceholderText("Ví dụ: D:/Projects/my-python-app")
        self._btn_browse.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_browse.clicked.connect(self._khi_duyet_thu_muc)
        hop_duong_dan.addWidget(self._txt_path, stretch=1)
        hop_duong_dan.addWidget(self._btn_browse)
        bieu_mau.addRow("Đường dẫn / URL (*):", hop_duong_dan)

        self._txt_desc.setFixedHeight(64)
        self._txt_desc.setPlaceholderText("Mô tả ngắn gọn về phạm vi kiểm định của dự án...")
        bieu_mau.addRow("Mô tả:", self._txt_desc)

        bo_cuc.addLayout(bieu_mau)

        self._lbl_error.setStyleSheet("color: #B42318; font-size: 12px;")
        self._lbl_error.hide()
        bo_cuc.addWidget(self._lbl_error)
        bo_cuc.addStretch()

        bo_cuc_nut = QHBoxLayout()
        bo_cuc_nut.setSpacing(10)
        bo_cuc_nut.addStretch()

        nut_huy = QPushButton("Hủy", self)
        nut_huy.clicked.connect(self.reject)

        self._btn_save.setProperty("role", "primary")
        self._btn_save.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_save.setDefault(True)
        self._btn_save.clicked.connect(self._khi_luu)

        bo_cuc_nut.addWidget(nut_huy)
        bo_cuc_nut.addWidget(self._btn_save)
        bo_cuc.addLayout(bo_cuc_nut)

        self._txt_name.setFocus()

    def _khi_doi_loai_nguon(self, text: str) -> None:
        """Đổi placeholder và trạng thái nút duyệt theo loại nguồn."""
        if "GitHub" in text:
            self._txt_path.setPlaceholderText("https://github.com/user/repository")
            self._btn_browse.setEnabled(False)
        else:
            self._txt_path.setPlaceholderText("Ví dụ: D:/Projects/my-python-app")
            self._btn_browse.setEnabled(True)

    def _khi_duyet_thu_muc(self) -> None:
        """Mở hộp thoại chọn thư mục mã nguồn từ máy tính."""
        thu_muc = QFileDialog.getExistingDirectory(self, "Chọn thư mục mã nguồn Python", "")
        if thu_muc:
            self._txt_path.setText(str(thu_muc).replace("\\", "/"))

    def _dien_du_lieu(self, du_an: dict[str, Any]) -> None:
        """Điền thông tin dự án hiện có khi chỉnh sửa."""
        self._txt_name.setText(str(du_an.get("name", "")))
        duong_dan = str(du_an.get("path") or du_an.get("source_path") or "")
        self._txt_path.setText(duong_dan)
        self._txt_desc.setPlainText(str(du_an.get("description", "")))

        if "github" in duong_dan.lower() or "http" in duong_dan.lower():
            self._cbo_source.setCurrentIndex(1)
        else:
            self._cbo_source.setCurrentIndex(0)

    def _khi_luu(self) -> None:
        """Kiểm tra hợp lệ trước khi lưu."""
        ten = self._txt_name.text().strip()
        duong_dan = self._txt_path.text().strip()

        if not ten:
            self._lbl_error.setText("Tên dự án không được để trống.")
            self._lbl_error.show()
            self._txt_name.setFocus()
            return

        if not duong_dan:
            self._lbl_error.setText("Đường dẫn mã nguồn hoặc URL không được để trống.")
            self._lbl_error.show()
            self._txt_path.setFocus()
            return

        self._lbl_error.hide()
        self.accept()

    def get_data(self) -> dict[str, str]:
        """Lấy dữ liệu đã nhập từ form."""
        loai_nguon = "github" if self._cbo_source.currentIndex() == 1 else "local"
        return {
            "name": self._txt_name.text().strip(),
            "path": self._txt_path.text().strip(),
            "description": self._txt_desc.toPlainText().strip(),
            "source_type": loai_nguon,
        }
