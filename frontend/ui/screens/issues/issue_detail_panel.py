"""Component khung chi tiết lỗi và trình xem trích đoạn mã nguồn (IssueDetailPanel)."""

from __future__ import annotations

from typing import Any

from PyQt6.QtCore import Qt, pyqtSignal  # pylint: disable=no-name-in-module
from PyQt6.QtGui import QColor, QTextCursor, QTextFormat  # pylint: disable=no-name-in-module
from PyQt6.QtWidgets import (  # pylint: disable=no-name-in-module
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QSplitter,
    QStackedLayout,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from frontend.ui.table_models.issue_table_model import (
    TOOL_DISPLAY_MAP,
    dinh_dang_vi_tri_loi,
    chuan_hoa_muc_do_loi,
)
from frontend.ui.components.severity_badge import SeverityBadge
from frontend.ui.screens.issues.issue_ai_box import IssueAiBox
from frontend.ui.theme import (
    BORDER,
    BORDER_SOFT,
    SURFACE,
    SURFACE_ALT,
    TEXT_MAIN,
    TEXT_MUTED,
    lay_phong_chu_code,
)
from frontend.utils.snippet_utils import chuan_bi_cac_dong_ma

_MUC_TRANG_THAI: tuple[tuple[str, str], ...] = (
    ("Chưa sửa", "open"),
    ("Đang sửa", "in_progress"),
    ("Đã sửa", "fixed"),
    ("Báo sai", "ignored"),
)


# pylint: disable=too-many-instance-attributes
class IssueDetailPanel(QFrame):
    """Khung hiển thị chi tiết thông tin lỗi, trích đoạn code và cập nhật ghi chú."""

    save_note_requested = pyqtSignal(int, str, object)
    explain_requested = pyqtSignal(int)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._selected_issue: dict[str, Any] | None = None
        self.setStyleSheet(
            f"QFrame {{ background-color: {SURFACE}; border: 1px solid {BORDER}; border-radius: 4px; }}"
        )

        self._detail_stack = QStackedLayout(self)
        self._detail_stack.setContentsMargins(0, 0, 0, 0)

        self.lbl_detail_location = QLabel("—", self)
        self.badge_severity = SeverityBadge("Medium", parent=self)
        self.lbl_detail_rule = QLabel("—", self)
        self.txt_detail_desc = QTextEdit(self)
        self.txt_code_snippet = QPlainTextEdit(self)
        self.ai_box = IssueAiBox(self)
        self.combo_detail_status = QComboBox(self)
        self.edit_detail_note = QLineEdit(self)
        self.btn_save_note = QPushButton("Lưu ghi chú", self)

        self.ai_box.explain_requested.connect(self.explain_requested.emit)
        self._detail_stack.addWidget(self._tao_trang_cho())
        self._detail_stack.addWidget(self._tao_bieu_mau_chi_tiet())
        self._detail_stack.setCurrentIndex(0)

    def _tao_trang_cho(self) -> QWidget:
        """Tạo trang thông báo khi chưa chọn lỗi nào trên bảng."""
        trang_cho = QWidget(self)
        bo_cuc = QVBoxLayout(trang_cho)
        bo_cuc.setContentsMargins(20, 24, 20, 24)
        bo_cuc.setAlignment(Qt.AlignmentFlag.AlignCenter)
        nhan_goi_y = QLabel(
            "Chọn một dòng lỗi trên bảng để xem chi tiết và khuyến nghị sửa chữa.", trang_cho
        )
        nhan_goi_y.setAlignment(Qt.AlignmentFlag.AlignCenter)
        nhan_goi_y.setStyleSheet(
            f"color: {TEXT_MUTED}; font-size: 13px; font-weight: 500; border: none;"
        )
        bo_cuc.addWidget(nhan_goi_y)
        return trang_cho

    def _tao_bieu_mau_chi_tiet(self) -> QWidget:
        """Tạo trang chi tiết gồm vị trí, code snippet, khối AI và thanh lưu ghi chú."""
        widget_bieu_mau = QWidget(self)
        bo_cuc = QVBoxLayout(widget_bieu_mau)
        bo_cuc.setContentsMargins(14, 12, 14, 12)
        bo_cuc.setSpacing(8)

        phan_dau = QHBoxLayout()
        phan_dau.setSpacing(10)
        self.lbl_detail_location.setFont(lay_phong_chu_code(12))
        self.lbl_detail_location.setStyleSheet("font-weight: 600; border: none;")
        self.lbl_detail_rule.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 13px; border: none;")
        for widget_con in (self.lbl_detail_location, self.badge_severity, self.lbl_detail_rule):
            phan_dau.addWidget(widget_con)
        phan_dau.addStretch()
        bo_cuc.addLayout(phan_dau)

        khung_tren = QWidget(widget_bieu_mau)
        bo_cuc_tren = QVBoxLayout(khung_tren)
        bo_cuc_tren.setContentsMargins(0, 0, 0, 0)
        bo_cuc_tren.setSpacing(6)

        self.txt_detail_desc.setReadOnly(True)
        self.txt_detail_desc.setMinimumHeight(44)
        self.txt_detail_desc.setStyleSheet(
            "QTextEdit { border: none; background: transparent; font-size: 13px; }"
        )
        bo_cuc_tren.addWidget(self.txt_detail_desc, 1)

        self.txt_code_snippet.setReadOnly(True)
        self.txt_code_snippet.setFont(lay_phong_chu_code(11))
        self.txt_code_snippet.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self.txt_code_snippet.setStyleSheet(
            f"QPlainTextEdit {{ background-color: {SURFACE_ALT}; border: 1px solid {BORDER_SOFT}; "
            f"border-radius: 4px; padding: 6px; color: {TEXT_MAIN}; }}"
        )
        self.txt_code_snippet.setVisible(False)
        bo_cuc_tren.addWidget(self.txt_code_snippet, 2)

        bo_chia_chi_tiet = QSplitter(Qt.Orientation.Vertical, widget_bieu_mau)
        bo_chia_chi_tiet.setChildrenCollapsible(False)
        bo_chia_chi_tiet.setHandleWidth(8)
        bo_chia_chi_tiet.addWidget(khung_tren)
        bo_chia_chi_tiet.addWidget(self.ai_box)
        bo_chia_chi_tiet.setSizes([110, 190])
        bo_chia_chi_tiet.setStretchFactor(0, 1)
        bo_chia_chi_tiet.setStretchFactor(1, 2)
        bo_cuc.addWidget(bo_chia_chi_tiet, 1)

        thanh_trang_thai = QHBoxLayout()
        thanh_trang_thai.setSpacing(8)
        for van_ban, gia_tri in _MUC_TRANG_THAI:
            self.combo_detail_status.addItem(van_ban, gia_tri)
        self.edit_detail_note.setPlaceholderText("Ghi chú hướng khắc phục hoặc tiến độ...")
        self.btn_save_note.clicked.connect(self._khi_nhan_luu)

        for nhan_chu, widget_con, co_gian in (
            ("Trạng thái:", self.combo_detail_status, 0),
            ("Ghi chú:", self.edit_detail_note, 1),
        ):
            nhan = QLabel(nhan_chu, widget_bieu_mau)
            nhan.setStyleSheet("border: none; font-size: 13px;")
            thanh_trang_thai.addWidget(nhan)
            thanh_trang_thai.addWidget(widget_con, co_gian)
        thanh_trang_thai.addWidget(self.btn_save_note)
        bo_cuc.addLayout(thanh_trang_thai)
        return widget_bieu_mau

    def _khi_nhan_luu(self) -> None:
        """Phát tín hiệu yêu cầu lưu ghi chú lên màn hình cha."""
        if not self._selected_issue:
            return
        ma_tho = self._selected_issue.get("id") or self._selected_issue.get("issue_id")
        ma_loi = int(ma_tho) if ma_tho is not None else 0
        trang_thai = str(self.combo_detail_status.currentData() or "open")
        ghi_chu = self.edit_detail_note.text().strip() or None
        self.save_note_requested.emit(ma_loi, trang_thai, ghi_chu)

    def bat_tat_nut_luu(self, enabled: bool) -> None:
        """Bật/tắt trạng thái nút lưu ghi chú."""
        self.btn_save_note.setEnabled(enabled)

    def lay_loi_dang_chon(self) -> dict[str, Any] | None:
        """Lấy thông tin lỗi hiện đang được chọn hiển thị."""
        return self._selected_issue

    def hien_thi_chi_tiet_loi(self, issue: dict[str, Any]) -> None:
        """Hiển thị thông tin chi tiết một lỗi vào panel dưới."""
        self._detail_stack.setCurrentIndex(1)
        self._selected_issue = issue
        self.lbl_detail_location.setText(dinh_dang_vi_tri_loi(issue))
        self.badge_severity.dat_muc_do_nghiem_trong(chuan_hoa_muc_do_loi(issue.get("severity")))

        cong_cu_tho = str(issue.get("tool") or "")
        ten_cong_cu = TOOL_DISPLAY_MAP.get(cong_cu_tho.lower(), cong_cu_tho.capitalize())
        ma_quy_tac = str(issue.get("rule_code") or "").strip()
        hau_to = f" · Mã kiểm thử: {ma_quy_tac}" if ma_quy_tac else ""
        self.lbl_detail_rule.setText(f"Công cụ: {ten_cong_cu}{hau_to}")

        mo_ta = str(issue.get("message") or "")
        huong_khac_phuc = str(issue.get("remediation") or "").strip()
        self.txt_detail_desc.setPlainText(
            f"{mo_ta}\n\nĐề xuất khắc phục:\n{huong_khac_phuc}" if huong_khac_phuc else mo_ta
        )

        dong_tho = (
            issue.get("line_number") if issue.get("line_number") is not None else issue.get("line")
        )
        try:
            dong_muc_tieu = int(dong_tho) if dong_tho is not None else 0
        except (ValueError, TypeError):
            dong_muc_tieu = 0
        self._hien_thi_doan_ma(issue.get("code_snippet"), dong_muc_tieu)

        chi_so = self.combo_detail_status.findData(str(issue.get("status") or "open").lower())
        self.combo_detail_status.setCurrentIndex(chi_so if chi_so >= 0 else 0)
        self.edit_detail_note.setText(str(issue.get("note") or ""))
        self.ai_box.hien_thi_chi_tiet_loi(issue)

    def _hien_thi_doan_ma(self, doan_ma_tho: Any, dong_muc_tieu: int) -> None:
        """Hiển thị đoạn trích mã nguồn có số dòng và tô màu đỏ nhạt dòng lỗi."""
        self.txt_code_snippet.clear()
        self.txt_code_snippet.setExtraSelections([])
        cac_dong = chuan_bi_cac_dong_ma(doan_ma_tho, dong_muc_tieu) if doan_ma_tho else []
        if not cac_dong:
            self.txt_code_snippet.setVisible(False)
            self.txt_detail_desc.setMaximumHeight(16777215)
            return

        self.txt_code_snippet.setVisible(True)
        self.txt_detail_desc.setMaximumHeight(85)
        self.txt_code_snippet.setPlainText("\n".join(van_ban for _, van_ban in cac_dong))

        vung_to_sang: list[QTextEdit.ExtraSelection] = []
        tai_lieu = self.txt_code_snippet.document()
        for chi_so_khoi, (so_dong, _) in enumerate(cac_dong):
            if 0 < dong_muc_tieu == so_dong:
                khoi = tai_lieu.findBlockByLineNumber(chi_so_khoi)
                if khoi.isValid():
                    vung_chon = QTextEdit.ExtraSelection()
                    vung_chon.format.setBackground(QColor("#FDECEC"))
                    vung_chon.format.setProperty(QTextFormat.Property.FullWidthSelection, True)
                    vung_chon.cursor = QTextCursor(khoi)
                    vung_to_sang.append(vung_chon)
        self.txt_code_snippet.setExtraSelections(vung_to_sang)

    def clear(self) -> None:
        """Xóa trắng nội dung panel chi tiết và quay về trang hướng dẫn."""
        self._selected_issue = None
        self.lbl_detail_location.setText("—")
        self.badge_severity.dat_muc_do_nghiem_trong("Medium")
        self.lbl_detail_rule.setText("—")
        self.txt_detail_desc.clear()
        self.txt_code_snippet.clear()
        self.txt_code_snippet.setVisible(False)
        self.ai_box.clear()
        self.edit_detail_note.clear()
        self._detail_stack.setCurrentIndex(0)
