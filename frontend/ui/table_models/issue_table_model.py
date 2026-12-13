"""Data Model quản lý danh sách lỗi mã nguồn cho PyQt6 QTableView."""

from __future__ import annotations

from typing import Any

from PyQt6.QtCore import (  # pylint: disable=no-name-in-module
    QAbstractTableModel,
    QModelIndex,
    Qt,
)
from PyQt6.QtGui import QColor, QFont  # pylint: disable=no-name-in-module

from frontend.ui.table_models.issue_filter_model import IssueFilterProxyModel, chuan_hoa_trang_thai_loi
from frontend.ui.theme import (
    SEVERITY_COLORS,
    STATUS_FIXED,
    STATUS_IGNORED,
    STATUS_IN_PROGRESS,
    STATUS_OPEN,
    TEXT_MAIN,
    lay_phong_chu_code,
)

_HEADERS = (
    "Tệp : Dòng",
    "Mức độ",
    "Trạng thái",
    "Công cụ",
    "Mô tả tóm tắt",
)

_SEVERITY_TITLES: dict[str, str] = {
    "critical": "Critical",
    "high": "High",
    "medium": "Medium",
    "low": "Low",
    "info": "Low",
}

_STATUS_DISPLAY_MAP: dict[str, str] = {
    "open": "● Chưa sửa",
    "in_progress": "● Đang sửa",
    "fixed": "● Đã sửa",
    "ignored": "● Báo sai",
    "false_positive": "● Báo sai",
}

TOOL_DISPLAY_MAP: dict[str, str] = {
    "bandit": "Bandit",
    "pylint": "Pylint",
    "radon": "Radon",
    "pip-audit": "Pip-audit",
    "pip_audit": "Pip-audit",
    "malware_ast": "Mã độc & AST",
    "malware": "Mã độc & AST",
    "manual": "Manual",
}


def chuan_hoa_muc_do_loi(sev: Any) -> str:
    """Chuẩn hóa chuỗi mức độ nghiêm trọng."""
    raw = str(sev or "medium").strip().lower()
    return _SEVERITY_TITLES.get(raw, "Medium")


def dinh_dang_vi_tri_loi(issue: dict[str, Any]) -> str:
    """Định dạng vị trí tệp và dòng dạng filename.py:42."""
    file_path = str(issue.get("file_path") or issue.get("file") or "").strip()
    line_no = issue.get("line_number")
    if line_no is None:
        line_no = issue.get("line")
    if line_no is not None and str(line_no).strip():
        return f"{file_path}:{line_no}"
    return file_path or "—"


class IssueTableModel(QAbstractTableModel):
    """
    Model bảng dữ liệu danh sách lỗi (IssueTableModel).

    Quản lý 5 cột chuẩn:
    0: Tệp : Dòng, 1: Mức độ, 2: Trạng thái, 3: Công cụ, 4: Mô tả tóm tắt.
    """

    def __init__(self, issues: list[dict[str, Any]] | None = None) -> None:
        super().__init__()
        self._issues: list[dict[str, Any]] = list(issues or [])
        self._font_code: QFont = lay_phong_chu_code(11)

    def rowCount(self, parent: QModelIndex = QModelIndex()) -> int:  # pylint: disable=invalid-name
        """Số dòng dữ liệu trong bảng."""
        return 0 if parent.isValid() else len(self._issues)

    def columnCount(self, parent: QModelIndex = QModelIndex()) -> int:  # pylint: disable=invalid-name
        """Số cột dữ liệu cố định (5 cột)."""
        return 0 if parent.isValid() else len(_HEADERS)

    def headerData(  # pylint: disable=invalid-name
        self,
        section: int,
        orientation: Qt.Orientation,
        role: int = Qt.ItemDataRole.DisplayRole,
    ) -> Any:
        """Tiêu đề các cột dữ liệu."""
        if orientation == Qt.Orientation.Horizontal and role == Qt.ItemDataRole.DisplayRole:
            if 0 <= section < len(_HEADERS):
                return _HEADERS[section]
        return None

    def data(self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole) -> Any:
        """Cung cấp dữ liệu, màu sắc và phông chữ cho từng ô."""
        if not index.isValid() or not 0 <= index.row() < len(self._issues):
            return None

        issue = self._issues[index.row()]
        col = index.column()
        result: Any = None

        if role == Qt.ItemDataRole.DisplayRole:
            result = self._get_display_data(issue, col)
        elif role == Qt.ItemDataRole.ForegroundRole:
            result = self._get_foreground_color(issue, col)
        elif role == Qt.ItemDataRole.FontRole and col == 0:
            result = self._font_code
        elif role == Qt.ItemDataRole.UserRole:
            result = issue
        elif role == Qt.ItemDataRole.ToolTipRole:
            result = str(issue.get("message") or "")

        return result

    @staticmethod
    def _get_display_data(issue: dict[str, Any], col: int) -> str:
        """Trích xuất chuỗi hiển thị theo cột."""
        extractors = (
            dinh_dang_vi_tri_loi,
            lambda it: chuan_hoa_muc_do_loi(it.get("severity")),
            lambda it: _STATUS_DISPLAY_MAP.get(chuan_hoa_trang_thai_loi(it.get("status")), "● Chưa sửa"),
            lambda it: TOOL_DISPLAY_MAP.get(
                str(it.get("tool") or "").strip().lower(),
                str(it.get("tool") or "").capitalize(),
            ),
            lambda it: (str(it.get("message") or "").strip().splitlines() or [""])[0],
        )
        if 0 <= col < len(extractors):
            return extractors[col](issue)
        return ""

    @staticmethod
    def _get_foreground_color(issue: dict[str, Any], col: int) -> QColor | None:
        """Lấy màu chữ theo mức độ hoặc trạng thái lỗi."""
        if col == 1:
            sev_title = chuan_hoa_muc_do_loi(issue.get("severity"))
            return QColor(SEVERITY_COLORS.get(sev_title, TEXT_MAIN))
        if col == 2:
            st_key = chuan_hoa_trang_thai_loi(issue.get("status"))
            color_map = {
                "open": STATUS_OPEN,
                "in_progress": STATUS_IN_PROGRESS,
                "fixed": STATUS_FIXED,
                "ignored": STATUS_IGNORED,
            }
            return QColor(color_map.get(st_key, TEXT_MAIN))
        return None

    def nap_danh_sach_loi(self, issues: list[dict[str, Any]]) -> None:
        """Cập nhật toàn bộ danh sách lỗi và vẽ lại bảng."""
        self.beginResetModel()
        self._issues = list(issues)
        self.endResetModel()

    def lay_toan_bo_loi_bang(self) -> list[dict[str, Any]]:
        """Lấy danh sách lỗi hiện tại."""
        return list(self._issues)

    def lay_loi_tai_dong(self, row: int) -> dict[str, Any] | None:
        """Lấy bản ghi lỗi tại vị trí dòng chỉ định."""
        if 0 <= row < len(self._issues):
            return self._issues[row]
        return None

    def cap_nhat_o_loi(  # pylint: disable=too-many-arguments,too-many-positional-arguments
        self,
        issue_id: int,
        status: str | None = None,
        note: str | None = None,
        ai_analysis: str | None = None,
        ai_triage: str | None = None,
        ai_patch: str | None = None,
    ) -> bool:
        """Cập nhật trường trạng thái, ghi chú hoặc thông tin AI của lỗi theo ID."""
        for row_idx, item in enumerate(self._issues):
            curr_id = item.get("id") if item.get("id") is not None else item.get("issue_id")
            if curr_id == issue_id:
                if status is not None:
                    item["status"] = chuan_hoa_trang_thai_loi(status)
                if note is not None:
                    item["note"] = note
                if ai_analysis is not None:
                    item["ai_analysis"] = ai_analysis
                if ai_triage is not None:
                    item["ai_triage"] = ai_triage
                if ai_patch is not None:
                    item["ai_patch"] = ai_patch
                top_left = self.index(row_idx, 0)
                bottom_right = self.index(row_idx, len(_HEADERS) - 1)
                self.dataChanged.emit(top_left, bottom_right)
                return True
        return False

    def xoa_dong_loi(self, issue_id: int) -> bool:
        """Xóa một lỗi khỏi danh sách dữ liệu."""
        for row_idx, item in enumerate(self._issues):
            curr_id = item.get("id") if item.get("id") is not None else item.get("issue_id")
            if curr_id == issue_id:
                self.beginRemoveRows(QModelIndex(), row_idx, row_idx)
                self._issues.pop(row_idx)
                self.endRemoveRows()
                return True
        return False


__all__ = [
    "TOOL_DISPLAY_MAP",
    "dinh_dang_vi_tri_loi",
    "chuan_hoa_muc_do_loi",
    "chuan_hoa_trang_thai_loi",
    "IssueTableModel",
    "IssueFilterProxyModel",
]
