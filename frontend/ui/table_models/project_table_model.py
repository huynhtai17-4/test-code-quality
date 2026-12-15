"""Data Model và Proxy Model quản lý danh sách dự án cho PyQt6 QTableView."""

from __future__ import annotations

from typing import Any

from PyQt6.QtCore import (  # pylint: disable=no-name-in-module
    QAbstractTableModel,
    QModelIndex,
    QObject,
    QSortFilterProxyModel,
    Qt,
)
from PyQt6.QtGui import QColor  # pylint: disable=no-name-in-module

from frontend.ui import theme
from frontend.ui.theme import dinh_dang_ngay_gio, lay_phong_chu_code

_TIEU_DE_BANG = (
    "Tên dự án",
    "Nguồn",
    "Đường dẫn / Liên kết",
    "Lần phân tích cuối",
    "Điểm số",
)


def _lay_phien_moi_nhat(du_an: dict[str, Any]) -> dict[str, Any]:
    """Lấy bản ghi phiên phân tích gần nhất từ trường latest_session nếu tồn tại."""
    phien_moi_nhat = du_an.get("latest_session")
    return phien_moi_nhat if isinstance(phien_moi_nhat, dict) else {}


def _trich_xuat_xep_loai(du_an: dict[str, Any]) -> str:
    """Trích xuất hạng xếp loại từ latest_session hoặc cấp trên của dự án."""
    phien_moi_nhat = _lay_phien_moi_nhat(du_an)
    xep_loai_tho = (
        phien_moi_nhat.get("grade")
        or phien_moi_nhat.get("overall_grade")
        or du_an.get("grade")
        or du_an.get("overall_grade")
        or ""
    )
    return str(xep_loai_tho).strip().upper()


def _dinh_dang_diem(du_an: dict[str, Any]) -> str:
    """Định dạng điểm số và xếp loại: 82 (B) hoặc — (ưu tiên đọc từ latest_session)."""
    phien_moi_nhat = _lay_phien_moi_nhat(du_an)
    diem = phien_moi_nhat.get("total_score")
    if diem is None:
        diem = du_an.get("total_score")
    if diem is None:
        return "—"
    try:
        gia_tri_diem = int(round(float(diem)))
        xep_loai = _trich_xuat_xep_loai(du_an)
        return f"{gia_tri_diem} ({xep_loai})" if xep_loai else f"{gia_tri_diem}"
    except (ValueError, TypeError):
        return "—"


def _dinh_dang_loai_nguon(du_an: dict[str, Any]) -> str:
    """Xác định loại nguồn: Thư mục hoặc GitHub."""
    loai_tho = str(du_an.get("source_type", "")).strip().lower()
    duong_dan = str(du_an.get("path") or du_an.get("source_path") or "").strip().lower()
    if "git" in loai_tho or duong_dan.startswith(("http://", "https://", "git@")):
        return "GitHub"
    return "Thư mục"


def _lay_du_lieu_hien_thi(du_an: dict[str, Any], cot: int) -> str:
    """Trích xuất chuỗi hiển thị theo từng cột dữ liệu."""
    if cot == 0:
        return str(du_an.get("name", "—"))
    if cot == 1:
        return _dinh_dang_loai_nguon(du_an)
    if cot == 2:
        return str(du_an.get("path") or du_an.get("source_path") or "—")
    if cot == 3:
        phien_moi_nhat = _lay_phien_moi_nhat(du_an)
        thoi_gian_tho = (
            phien_moi_nhat.get("completed_at")
            or phien_moi_nhat.get("started_at")
            or du_an.get("last_analyzed_at")
            or du_an.get("completed_at")
            or du_an.get("started_at")
        )
        return dinh_dang_ngay_gio(thoi_gian_tho)
    if cot == 4:
        return _dinh_dang_diem(du_an)
    return "—"


class ProjectTableModel(QAbstractTableModel):
    """Data Model cho bảng hiển thị danh sách dự án (5 cột chuẩn)."""

    def __init__(self, projects: list[dict[str, Any]] | None = None, parent: QObject | None = None):
        super().__init__(parent)
        self._projects: list[dict[str, Any]] = list(projects) if projects else []
        self._font_code = lay_phong_chu_code(11)

    def rowCount(self, _parent: QModelIndex = QModelIndex()) -> int:  # pylint: disable=invalid-name
        """Trả về tổng số dòng trong bảng dữ liệu."""
        return len(self._projects)

    def columnCount(self, _parent: QModelIndex = QModelIndex()) -> int:  # pylint: disable=invalid-name
        """Trả về tổng số cột trong bảng dữ liệu."""
        return len(_TIEU_DE_BANG)

    def data(self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole) -> Any:
        """Trả về dữ liệu hiển thị, phông chữ và căn lề cho từng ô trong bảng."""
        if not index.isValid() or index.row() >= len(self._projects):
            return None

        du_an = self._projects[index.row()]
        cot = index.column()

        if role == Qt.ItemDataRole.DisplayRole:
            return _lay_du_lieu_hien_thi(du_an, cot)
        if role == Qt.ItemDataRole.FontRole:
            return self._font_code if cot in (2, 3, 4) else None
        if role == Qt.ItemDataRole.TextAlignmentRole:
            can_le = Qt.AlignmentFlag.AlignRight if cot == 4 else Qt.AlignmentFlag.AlignLeft
            return can_le | Qt.AlignmentFlag.AlignVCenter
        if role == Qt.ItemDataRole.ForegroundRole and cot == 4:
            xep_loai = _trich_xuat_xep_loai(du_an)
            return QColor(theme.GRADE_COLORS[xep_loai]) if xep_loai in theme.GRADE_COLORS else None
        return du_an if role == Qt.ItemDataRole.UserRole else None

    def headerData(  # pylint: disable=invalid-name
        self,
        section: int,
        orientation: Qt.Orientation,
        role: int = Qt.ItemDataRole.DisplayRole,
    ) -> Any:
        """Trả về tiêu đề các cột ở phần đầu bảng."""
        if orientation == Qt.Orientation.Horizontal:
            if role == Qt.ItemDataRole.DisplayRole and 0 <= section < len(_TIEU_DE_BANG):
                return _TIEU_DE_BANG[section]
            if role == Qt.ItemDataRole.TextAlignmentRole:
                if section == 4:
                    return Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
                return Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        return None

    def nap_danh_sach_du_an(self, projects: list[dict[str, Any]]) -> None:
        """Cập nhật dữ liệu danh sách dự án và làm mới bảng."""
        self.beginResetModel()
        self._projects = list(projects)
        self.endResetModel()

    def lay_chi_tiet_du_an(self, row: int) -> dict[str, Any] | None:
        """Lấy thông tin dự án tại chỉ số dòng xác định."""
        if 0 <= row < len(self._projects):
            return self._projects[row]
        return None


class ProjectFilterProxyModel(QSortFilterProxyModel):
    """Bộ lọc dữ liệu động theo từ khóa tìm kiếm và loại nguồn."""

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._search_keyword: str = ""
        self._source_filter: str = "Tất cả"

    def loc_du_an_theo_tu_khoa(self, keyword: str) -> None:
        """Cập nhật từ khóa tìm kiếm."""
        self._search_keyword = str(keyword).strip().lower()
        self.invalidateFilter()

    def loc_du_an_theo_nguon(self, source: str) -> None:
        """Cập nhật bộ lọc loại nguồn (Tất cả, Thư mục, GitHub)."""
        self._source_filter = str(source).strip()
        self.invalidateFilter()

    def filterAcceptsRow(  # pylint: disable=invalid-name
        self,
        source_row: int,
        _source_parent: QModelIndex,
    ) -> bool:
        """Kiểm tra điều kiện hiển thị của từng dòng dữ liệu."""
        mo_hinh = self.sourceModel()
        if not isinstance(mo_hinh, ProjectTableModel):
            return True

        du_an = mo_hinh.lay_chi_tiet_du_an(source_row)
        if not du_an:
            return False

        if self._search_keyword:
            ten = str(du_an.get("name", "")).lower()
            duong_dan = str(du_an.get("path") or du_an.get("source_path") or "").lower()
            if self._search_keyword not in ten and self._search_keyword not in duong_dan:
                return False

        if self._source_filter not in ("Tất cả", "Tất cả nguồn"):
            loai_nguon = _dinh_dang_loai_nguon(du_an)
            if self._source_filter == "Thư mục cục bộ" and loai_nguon != "Thư mục":
                return False
            if self._source_filter in ("Kho mã nguồn GitHub", "GitHub") and loai_nguon != "GitHub":
                return False

        return True
