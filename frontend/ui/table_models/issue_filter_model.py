"""Proxy Model lọc đa tiêu chí thời gian thực cho bảng danh sách lỗi mã nguồn."""

from __future__ import annotations

from typing import Any

from PyQt6.QtCore import (  # pylint: disable=no-name-in-module
    QModelIndex,
    QSortFilterProxyModel,
    Qt,
)


def chuan_hoa_trang_thai_loi(status: Any) -> str:
    """Chuẩn hóa mã trạng thái lỗi về 4 nhóm chuẩn (open, in_progress, fixed, ignored)."""
    raw = str(status or "open").strip().lower()
    if raw == "false_positive":
        return "ignored"
    if raw in ("open", "in_progress", "fixed", "ignored"):
        return raw
    return "open"


class IssueFilterProxyModel(QSortFilterProxyModel):
    """
    Bộ lọc đa tiêu chí thời gian thực cho danh sách lỗi.

    Hỗ trợ lọc đồng thời theo: Mức độ, Trạng thái, Công cụ và Từ khóa tìm kiếm.
    """

    def __init__(self, parent: Any = None) -> None:
        super().__init__(parent)
        self._filter_severity: str = "all"
        self._filter_status: str = "all"
        self._filter_tool: str = "all"
        self._filter_text: str = ""

    def loc_theo_muc_do(self, severity: str) -> None:
        """Thiết lập bộ lọc mức độ ('all', 'critical', 'high', 'medium', 'low')."""
        norm = str(severity or "all").strip().lower()
        if self._filter_severity != norm:
            self._filter_severity = norm
            self.invalidateFilter()

    def loc_theo_trang_thai(self, status: str) -> None:
        """Thiết lập bộ lọc trạng thái ('all', 'open', 'in_progress', 'fixed', 'ignored')."""
        norm = chuan_hoa_trang_thai_loi(status) if status != "all" else "all"
        if self._filter_status != norm:
            self._filter_status = norm
            self.invalidateFilter()

    def loc_theo_cong_cu(self, tool: str) -> None:
        """Thiết lập bộ lọc công cụ ('all', 'bandit', 'pylint', 'radon', 'pip-audit', 'malware-ast', 'manual')."""
        norm = str(tool or "all").strip().lower().replace("_", "-")
        if self._filter_tool != norm:
            self._filter_tool = norm
            self.invalidateFilter()

    def loc_theo_tu_khoa(self, text: str) -> None:
        """Thiết lập từ khóa tìm kiếm (lọc theo file, mã lỗi hoặc mô tả)."""
        norm = str(text or "").strip().lower()
        if self._filter_text != norm:
            self._filter_text = norm
            self.invalidateFilter()

    def filterAcceptsRow(  # pylint: disable=invalid-name
        self,
        source_row: int,
        source_parent: QModelIndex,
    ) -> bool:
        """Đánh giá xem dòng dữ liệu nguồn có thỏa mãn toàn bộ bộ lọc hay không."""
        source_model = self.sourceModel()
        if not source_model:
            return False

        idx = source_model.index(source_row, 0, source_parent)
        issue = source_model.data(idx, Qt.ItemDataRole.UserRole)
        if not isinstance(issue, dict):
            return False

        return (
            self._matches_severity(issue)
            and self._matches_status(issue)
            and self._matches_tool(issue)
            and self._matches_search(issue)
        )

    def _matches_severity(self, issue: dict[str, Any]) -> bool:
        """Kiểm tra điều kiện lọc mức độ nghiêm trọng."""
        if self._filter_severity == "all":
            return True
        raw_sev = str(issue.get("severity") or "").strip().lower()
        return raw_sev == self._filter_severity

    def _matches_status(self, issue: dict[str, Any]) -> bool:
        """Kiểm tra điều kiện lọc trạng thái."""
        if self._filter_status == "all":
            return True
        return chuan_hoa_trang_thai_loi(issue.get("status")) == self._filter_status

    def _matches_tool(self, issue: dict[str, Any]) -> bool:
        """Kiểm tra điều kiện lọc công cụ phát hiện."""
        if self._filter_tool == "all":
            return True
        tool = str(issue.get("tool") or "").strip().lower().replace("_", "-")
        return tool == self._filter_tool

    def _matches_search(self, issue: dict[str, Any]) -> bool:
        """Kiểm tra điều kiện từ khóa tìm kiếm."""
        if not self._filter_text:
            return True
        file_path = str(issue.get("file_path") or "").lower()
        msg = str(issue.get("message") or "").lower()
        rule = str(issue.get("rule_code") or "").lower()
        tool = str(issue.get("tool") or "").lower()
        return (
            self._filter_text in file_path
            or self._filter_text in msg
            or self._filter_text in rule
            or self._filter_text in tool
        )

    def lessThan(self, left: QModelIndex, right: QModelIndex) -> bool:  # pylint: disable=invalid-name
        """Hỗ trợ sắp xếp thông minh theo mức độ nghiêm trọng hoặc chuỗi ký tự."""
        if left.column() == 1:
            src = self.sourceModel()
            issue_l = src.data(left, Qt.ItemDataRole.UserRole) if src else None
            issue_r = src.data(right, Qt.ItemDataRole.UserRole) if src else None
            if isinstance(issue_l, dict) and isinstance(issue_r, dict):
                sev_ranks = {"critical": 0, "high": 1, "medium": 2, "low": 3}
                rank_l = sev_ranks.get(str(issue_l.get("severity", "")).lower(), 9)
                rank_r = sev_ranks.get(str(issue_r.get("severity", "")).lower(), 9)
                return rank_l < rank_r
        return super().lessThan(left, right)
