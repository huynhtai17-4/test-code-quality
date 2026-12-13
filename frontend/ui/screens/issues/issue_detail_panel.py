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

_STATUS_ITEMS: tuple[tuple[str, str], ...] = (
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
        self._detail_stack.addWidget(self._create_placeholder())
        self._detail_stack.addWidget(self._create_form())
        self._detail_stack.setCurrentIndex(0)

    def _create_placeholder(self) -> QWidget:
        """Tạo trang thông báo khi chưa chọn lỗi nào trên bảng."""
        placeholder = QWidget(self)
        layout = QVBoxLayout(placeholder)
        layout.setContentsMargins(20, 24, 20, 24)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_hint = QLabel(
            "Chọn một dòng lỗi trên bảng để xem chi tiết và khuyến nghị sửa chữa.", placeholder
        )
        lbl_hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_hint.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 13px; font-weight: 500; border: none;")
        layout.addWidget(lbl_hint)
        return placeholder

    def _create_form(self) -> QWidget:
        """Tạo trang chi tiết gồm vị trí, code snippet, khối AI và thanh lưu ghi chú."""
        form_widget = QWidget(self)
        layout = QVBoxLayout(form_widget)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(8)

        header = QHBoxLayout()
        header.setSpacing(10)
        self.lbl_detail_location.setFont(lay_phong_chu_code(12))
        self.lbl_detail_location.setStyleSheet("font-weight: 600; border: none;")
        self.lbl_detail_rule.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 13px; border: none;")
        for widget in (self.lbl_detail_location, self.badge_severity, self.lbl_detail_rule):
            header.addWidget(widget)
        header.addStretch()
        layout.addLayout(header)

        top_pane = QWidget(form_widget)
        top_layout = QVBoxLayout(top_pane)
        top_layout.setContentsMargins(0, 0, 0, 0)
        top_layout.setSpacing(6)

        self.txt_detail_desc.setReadOnly(True)
        self.txt_detail_desc.setMinimumHeight(44)
        self.txt_detail_desc.setStyleSheet(
            "QTextEdit { border: none; background: transparent; font-size: 13px; }"
        )
        top_layout.addWidget(self.txt_detail_desc, 1)

        self.txt_code_snippet.setReadOnly(True)
        self.txt_code_snippet.setFont(lay_phong_chu_code(11))
        self.txt_code_snippet.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self.txt_code_snippet.setStyleSheet(
            f"QPlainTextEdit {{ background-color: {SURFACE_ALT}; border: 1px solid {BORDER_SOFT}; "
            f"border-radius: 4px; padding: 6px; color: {TEXT_MAIN}; }}"
        )
        self.txt_code_snippet.setVisible(False)
        top_layout.addWidget(self.txt_code_snippet, 2)

        detail_splitter = QSplitter(Qt.Orientation.Vertical, form_widget)
        detail_splitter.setChildrenCollapsible(False)
        detail_splitter.setHandleWidth(8)
        detail_splitter.addWidget(top_pane)
        detail_splitter.addWidget(self.ai_box)
        detail_splitter.setSizes([110, 190])
        detail_splitter.setStretchFactor(0, 1)
        detail_splitter.setStretchFactor(1, 2)
        layout.addWidget(detail_splitter, 1)

        status_bar = QHBoxLayout()
        status_bar.setSpacing(8)
        for text, val in _STATUS_ITEMS:
            self.combo_detail_status.addItem(text, val)
        self.edit_detail_note.setPlaceholderText("Ghi chú hướng khắc phục hoặc tiến độ...")
        self.btn_save_note.clicked.connect(self._on_save_clicked)

        for lbl_text, widget, stretch in (
            ("Trạng thái:", self.combo_detail_status, 0),
            ("Ghi chú:", self.edit_detail_note, 1),
        ):
            lbl = QLabel(lbl_text, form_widget)
            lbl.setStyleSheet("border: none; font-size: 13px;")
            status_bar.addWidget(lbl)
            status_bar.addWidget(widget, stretch)
        status_bar.addWidget(self.btn_save_note)
        layout.addLayout(status_bar)
        return form_widget

    def _on_save_clicked(self) -> None:
        """Phát tín hiệu yêu cầu lưu ghi chú lên màn hình cha."""
        if not self._selected_issue:
            return
        raw_id = self._selected_issue.get("id") or self._selected_issue.get("issue_id")
        issue_id = int(raw_id) if raw_id is not None else 0
        status = str(self.combo_detail_status.currentData() or "open")
        note = self.edit_detail_note.text().strip() or None
        self.save_note_requested.emit(issue_id, status, note)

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

        raw_tool = str(issue.get("tool") or "")
        tool_name = TOOL_DISPLAY_MAP.get(raw_tool.lower(), raw_tool.capitalize())
        rule_code = str(issue.get("rule_code") or "").strip()
        suffix = f" · Mã kiểm thử: {rule_code}" if rule_code else ""
        self.lbl_detail_rule.setText(f"Công cụ: {tool_name}{suffix}")

        desc = str(issue.get("message") or "")
        remediation = str(issue.get("remediation") or "").strip()
        self.txt_detail_desc.setPlainText(
            f"{desc}\n\nĐề xuất khắc phục:\n{remediation}" if remediation else desc
        )

        raw_line = issue.get("line_number") if issue.get("line_number") is not None else issue.get("line")
        try:
            target_line = int(raw_line) if raw_line is not None else 0
        except (ValueError, TypeError):
            target_line = 0
        self._display_code_snippet(issue.get("code_snippet"), target_line)

        idx = self.combo_detail_status.findData(str(issue.get("status") or "open").lower())
        self.combo_detail_status.setCurrentIndex(idx if idx >= 0 else 0)
        self.edit_detail_note.setText(str(issue.get("note") or ""))
        self.ai_box.hien_thi_chi_tiet_loi(issue)

    def _display_code_snippet(self, snippet_raw: Any, target_line: int) -> None:
        """Hiển thị đoạn trích mã nguồn có số dòng và tô màu đỏ nhạt dòng lỗi."""
        self.txt_code_snippet.clear()
        self.txt_code_snippet.setExtraSelections([])
        lines = chuan_bi_cac_dong_ma(snippet_raw, target_line) if snippet_raw else []
        if not lines:
            self.txt_code_snippet.setVisible(False)
            self.txt_detail_desc.setMaximumHeight(16777215)
            return

        self.txt_code_snippet.setVisible(True)
        self.txt_detail_desc.setMaximumHeight(85)
        self.txt_code_snippet.setPlainText("\n".join(text for _, text in lines))

        selections: list[QTextEdit.ExtraSelection] = []
        doc = self.txt_code_snippet.document()
        for block_idx, (ln, _) in enumerate(lines):
            if 0 < target_line == ln:
                block = doc.findBlockByLineNumber(block_idx)
                if block.isValid():
                    sel = QTextEdit.ExtraSelection()
                    sel.format.setBackground(QColor("#FDECEC"))
                    sel.format.setProperty(QTextFormat.Property.FullWidthSelection, True)
                    sel.cursor = QTextCursor(block)
                    selections.append(sel)
        self.txt_code_snippet.setExtraSelections(selections)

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
