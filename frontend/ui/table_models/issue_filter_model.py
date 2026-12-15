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
    gia_tri_tho = str(status or "open").strip().lower()
    if gia_tri_tho == "false_positive":
        return "ignored"
    if gia_tri_tho in ("open", "in_progress", "fixed", "ignored"):
        return gia_tri_tho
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
        chuan_hoa = str(severity or "all").strip().lower()
        if self._filter_severity != chuan_hoa:
            self._filter_severity = chuan_hoa
            self.invalidateFilter()

    def loc_theo_trang_thai(self, status: str) -> None:
        """Thiết lập bộ lọc trạng thái ('all', 'open', 'in_progress', 'fixed', 'ignored')."""
        chuan_hoa = chuan_hoa_trang_thai_loi(status) if status != "all" else "all"
        if self._filter_status != chuan_hoa:
            self._filter_status = chuan_hoa
            self.invalidateFilter()

    def loc_theo_cong_cu(self, tool: str) -> None:
        """Thiết lập bộ lọc công cụ ('all', 'bandit', 'pylint', 'radon', 'pip-audit', 'malware-ast', 'manual')."""
        chuan_hoa = str(tool or "all").strip().lower().replace("_", "-")
        if self._filter_tool != chuan_hoa:
            self._filter_tool = chuan_hoa
            self.invalidateFilter()

    def loc_theo_tu_khoa(self, text: str) -> None:
        """Thiết lập từ khóa tìm kiếm (lọc theo file, mã lỗi hoặc mô tả)."""
        chuan_hoa = str(text or "").strip().lower()
        if self._filter_text != chuan_hoa:
            self._filter_text = chuan_hoa
            self.invalidateFilter()

    def filterAcceptsRow(  # pylint: disable=invalid-name
        self,
        source_row: int,
        source_parent: QModelIndex,
    ) -> bool:
        """Đánh giá xem dòng dữ liệu nguồn có thỏa mãn toàn bộ bộ lọc hay không."""
        model_nguon = self.sourceModel()
        if not model_nguon:
            return False

        chi_muc = model_nguon.index(source_row, 0, source_parent)
        su_co = model_nguon.data(chi_muc, Qt.ItemDataRole.UserRole)
        if not isinstance(su_co, dict):
            return False

        return (
            self._khop_muc_do(su_co)
            and self._khop_trang_thai(su_co)
            and self._khop_cong_cu(su_co)
            and self._khop_tu_khoa(su_co)
        )

    def _khop_muc_do(self, su_co: dict[str, Any]) -> bool:
        """Kiểm tra điều kiện lọc mức độ nghiêm trọng."""
        if self._filter_severity == "all":
            return True
        muc_do_tho = str(su_co.get("severity") or "").strip().lower()
        return muc_do_tho == self._filter_severity

    def _khop_trang_thai(self, su_co: dict[str, Any]) -> bool:
        """Kiểm tra điều kiện lọc trạng thái."""
        if self._filter_status == "all":
            return True
        return chuan_hoa_trang_thai_loi(su_co.get("status")) == self._filter_status

    def _khop_cong_cu(self, su_co: dict[str, Any]) -> bool:
        """Kiểm tra điều kiện lọc công cụ phát hiện."""
        if self._filter_tool == "all":
            return True
        cong_cu = str(su_co.get("tool") or "").strip().lower().replace("_", "-")
        return cong_cu == self._filter_tool

    def _khop_tu_khoa(self, su_co: dict[str, Any]) -> bool:
        """Kiểm tra điều kiện từ khóa tìm kiếm."""
        if not self._filter_text:
            return True
        duong_dan_tep = str(su_co.get("file_path") or "").lower()
        thong_bao = str(su_co.get("message") or "").lower()
        ma_quy_tac = str(su_co.get("rule_code") or "").lower()
        cong_cu = str(su_co.get("tool") or "").lower()
        return (
            self._filter_text in duong_dan_tep
            or self._filter_text in thong_bao
            or self._filter_text in ma_quy_tac
            or self._filter_text in cong_cu
        )

    def lessThan(self, left: QModelIndex, right: QModelIndex) -> bool:  # pylint: disable=invalid-name
        """Hỗ trợ sắp xếp thông minh theo mức độ nghiêm trọng hoặc chuỗi ký tự."""
        if left.column() == 1:
            model_nguon = self.sourceModel()
            su_co_trai = model_nguon.data(left, Qt.ItemDataRole.UserRole) if model_nguon else None
            su_co_phai = model_nguon.data(right, Qt.ItemDataRole.UserRole) if model_nguon else None
            if isinstance(su_co_trai, dict) and isinstance(su_co_phai, dict):
                thu_tu_muc_do = {"critical": 0, "high": 1, "medium": 2, "low": 3}
                hang_trai = thu_tu_muc_do.get(str(su_co_trai.get("severity", "")).lower(), 9)
                hang_phai = thu_tu_muc_do.get(str(su_co_phai.get("severity", "")).lower(), 9)
                return hang_trai < hang_phai
        return super().lessThan(left, right)
