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

_TIEU_DE_BANG = (
    "Tệp : Dòng",
    "Mức độ",
    "Trạng thái",
    "Công cụ",
    "Mô tả tóm tắt",
)

_NHAN_MUC_DO: dict[str, str] = {
    "critical": "Critical",
    "high": "High",
    "medium": "Medium",
    "low": "Low",
    "info": "Low",
}

_BANG_HIEN_THI_TRANG_THAI: dict[str, str] = {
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
    "npm-audit": "Npm-audit",
    "npm_audit": "Npm-audit",
    "multi_lang": "Đa ngôn ngữ",
    "malware_ast": "Mã độc & AST",
    "malware": "Mã độc & AST",
    "project_health": "Sức khỏe dự án",
    "manual": "Manual",
}


def chuan_hoa_muc_do_loi(sev: Any) -> str:
    """Chuẩn hóa chuỗi mức độ nghiêm trọng."""
    gia_tri_tho = str(sev or "medium").strip().lower()
    return _NHAN_MUC_DO.get(gia_tri_tho, "Medium")


def dinh_dang_vi_tri_loi(issue: dict[str, Any]) -> str:
    """Định dạng vị trí tệp và dòng dạng filename.py:42."""
    duong_dan_tep = str(issue.get("file_path") or issue.get("file") or "").strip()
    so_dong = issue.get("line_number")
    if so_dong is None:
        so_dong = issue.get("line")
    if so_dong is not None and str(so_dong).strip():
        return f"{duong_dan_tep}:{so_dong}"
    return duong_dan_tep or "—"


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
        return 0 if parent.isValid() else len(_TIEU_DE_BANG)

    def headerData(  # pylint: disable=invalid-name
        self,
        section: int,
        orientation: Qt.Orientation,
        role: int = Qt.ItemDataRole.DisplayRole,
    ) -> Any:
        """Tiêu đề các cột dữ liệu."""
        if orientation == Qt.Orientation.Horizontal and role == Qt.ItemDataRole.DisplayRole:
            if 0 <= section < len(_TIEU_DE_BANG):
                return _TIEU_DE_BANG[section]
        return None

    def data(self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole) -> Any:
        """Cung cấp dữ liệu, màu sắc và phông chữ cho từng ô."""
        if not index.isValid() or not 0 <= index.row() < len(self._issues):
            return None

        su_co = self._issues[index.row()]
        cot = index.column()
        ket_qua: Any = None

        if role == Qt.ItemDataRole.DisplayRole:
            ket_qua = self._lay_du_lieu_hien_thi(su_co, cot)
        elif role == Qt.ItemDataRole.ForegroundRole:
            ket_qua = self._lay_mau_chu(su_co, cot)
        elif role == Qt.ItemDataRole.FontRole and cot == 0:
            ket_qua = self._font_code
        elif role == Qt.ItemDataRole.UserRole:
            ket_qua = su_co
        elif role == Qt.ItemDataRole.ToolTipRole:
            ket_qua = str(su_co.get("message") or "")

        return ket_qua

    @staticmethod
    def _lay_du_lieu_hien_thi(su_co: dict[str, Any], cot: int) -> str:
        """Trích xuất chuỗi hiển thị theo cột."""
        ham_trich_xuat = (
            dinh_dang_vi_tri_loi,
            lambda muc: chuan_hoa_muc_do_loi(muc.get("severity")),
            lambda muc: _BANG_HIEN_THI_TRANG_THAI.get(
                chuan_hoa_trang_thai_loi(muc.get("status")), "● Chưa sửa"
            ),
            lambda muc: TOOL_DISPLAY_MAP.get(
                str(muc.get("tool") or "").strip().lower(),
                str(muc.get("tool") or "").capitalize(),
            ),
            lambda muc: (str(muc.get("message") or "").strip().splitlines() or [""])[0],
        )
        if 0 <= cot < len(ham_trich_xuat):
            return ham_trich_xuat[cot](su_co)
        return ""

    @staticmethod
    def _lay_mau_chu(su_co: dict[str, Any], cot: int) -> QColor | None:
        """Lấy màu chữ theo mức độ hoặc trạng thái lỗi."""
        if cot == 1:
            nhan_muc_do = chuan_hoa_muc_do_loi(su_co.get("severity"))
            return QColor(SEVERITY_COLORS.get(nhan_muc_do, TEXT_MAIN))
        if cot == 2:
            ma_trang_thai = chuan_hoa_trang_thai_loi(su_co.get("status"))
            bang_mau = {
                "open": STATUS_OPEN,
                "in_progress": STATUS_IN_PROGRESS,
                "fixed": STATUS_FIXED,
                "ignored": STATUS_IGNORED,
            }
            return QColor(bang_mau.get(ma_trang_thai, TEXT_MAIN))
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
        for chi_so_dong, muc in enumerate(self._issues):
            ma_hien_tai = muc.get("id") if muc.get("id") is not None else muc.get("issue_id")
            if ma_hien_tai == issue_id:
                if status is not None:
                    muc["status"] = chuan_hoa_trang_thai_loi(status)
                if note is not None:
                    muc["note"] = note
                if ai_analysis is not None:
                    muc["ai_analysis"] = ai_analysis
                if ai_triage is not None:
                    muc["ai_triage"] = ai_triage
                if ai_patch is not None:
                    muc["ai_patch"] = ai_patch
                goc_tren_trai = self.index(chi_so_dong, 0)
                goc_duoi_phai = self.index(chi_so_dong, len(_TIEU_DE_BANG) - 1)
                self.dataChanged.emit(goc_tren_trai, goc_duoi_phai)
                return True
        return False

    def xoa_dong_loi(self, issue_id: int) -> bool:
        """Xóa một lỗi khỏi danh sách dữ liệu."""
        for chi_so_dong, muc in enumerate(self._issues):
            ma_hien_tai = muc.get("id") if muc.get("id") is not None else muc.get("issue_id")
            if ma_hien_tai == issue_id:
                self.beginRemoveRows(QModelIndex(), chi_so_dong, chi_so_dong)
                self._issues.pop(chi_so_dong)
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
