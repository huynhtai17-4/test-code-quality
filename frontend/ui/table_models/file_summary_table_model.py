"""Data Model quản lý bảng tổng kết chi tiết từng tệp tin trong phiên phân tích."""

from __future__ import annotations

from typing import Any

from PyQt6.QtCore import (  # pylint: disable=no-name-in-module
    QAbstractTableModel,
    QModelIndex,
    QObject,
    Qt,
)
from PyQt6.QtGui import QColor  # pylint: disable=no-name-in-module

from frontend.ui.theme import lay_phong_chu_code

_TIEU_DE_TEP = (
    "Tên tệp tin",
    "Tổng lỗi",
    "Nghiêm trọng",
    "Cao",
    "Trung bình",
    "Thấp",
    "Độ phức tạp (CC)",
    "Bảo trì (MI)",
)


def _dinh_dang_chi_so(gia_tri: Any) -> str:
    """Định dạng giá trị số CC hoặc MI."""
    return f"{gia_tri:.1f}" if isinstance(gia_tri, (int, float)) else "—"


def _dinh_dang_so_luong(gia_tri: Any) -> str:
    """Hiển thị số lượng hoặc gạch ngang nếu là 0."""
    try:
        so_luong = int(gia_tri)
        return str(so_luong) if so_luong > 0 else "—"
    except (ValueError, TypeError):
        return "—"


def _lay_gia_tri_hien_thi(thong_tin_tep: dict[str, Any], cot: int) -> str:
    """Trích xuất chuỗi hiển thị theo từng cột dữ liệu."""
    ham_trich_xuat = (
        lambda muc: str(muc.get("file", "—")),
        lambda muc: str(muc.get("total_issues", 0)),
        lambda muc: _dinh_dang_so_luong(muc.get("critical_count")),
        lambda muc: _dinh_dang_so_luong(muc.get("high_count")),
        lambda muc: _dinh_dang_so_luong(muc.get("medium_count")),
        lambda muc: _dinh_dang_so_luong(muc.get("low_count")),
        lambda muc: _dinh_dang_chi_so(muc.get("cc")),
        lambda muc: _dinh_dang_chi_so(muc.get("mi")),
    )
    if 0 <= cot < len(ham_trich_xuat):
        return ham_trich_xuat[cot](thong_tin_tep)
    return "—"


class FileSummaryTableModel(QAbstractTableModel):
    """Mô hình dữ liệu bảng tổng kết theo từng file mã nguồn (8 cột chuẩn)."""

    def __init__(self, files: list[dict[str, Any]] | None = None, parent: QObject | None = None):
        super().__init__(parent)
        self._files: list[dict[str, Any]] = []
        self._font_code = lay_phong_chu_code(11)
        if files:
            self.nap_danh_sach_tep(files)

    def rowCount(self, _parent: QModelIndex = QModelIndex()) -> int:  # pylint: disable=invalid-name
        """Trả về số lượng dòng trong bảng."""
        return len(self._files)

    def columnCount(self, _parent: QModelIndex = QModelIndex()) -> int:  # pylint: disable=invalid-name
        """Trả về số lượng cột của bảng."""
        return len(_TIEU_DE_TEP)

    def data(  # pylint: disable=too-many-return-statements
        self,
        index: QModelIndex,
        role: int = Qt.ItemDataRole.DisplayRole,
    ) -> Any:
        """Trả về dữ liệu hiển thị, phông chữ và căn lề cho từng ô."""
        if not index.isValid() or index.row() >= len(self._files):
            return None

        thong_tin_tep = self._files[index.row()]
        cot = index.column()

        if role == Qt.ItemDataRole.DisplayRole:
            return _lay_gia_tri_hien_thi(thong_tin_tep, cot)

        if role == Qt.ItemDataRole.ForegroundRole:
            return self._lay_mau_o(thong_tin_tep, cot)

        if role == Qt.ItemDataRole.FontRole:
            return self._font_code

        if role == Qt.ItemDataRole.TextAlignmentRole:
            can_trai = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
            return can_trai if cot == 0 else Qt.AlignmentFlag.AlignCenter

        if role == Qt.ItemDataRole.UserRole:
            return thong_tin_tep

        return None

    @staticmethod
    def _lay_mau_o(  # pylint: disable=too-many-return-statements,too-many-branches
        thong_tin_tep: dict[str, Any],
        cot: int,
    ) -> QColor | None:
        """Tính toán màu sắc chữ cho từng ô dữ liệu kỹ thuật."""
        if cot == 1:
            tong_so = int(thong_tin_tep.get("total_issues", 0))
            return QColor("#0F172A") if tong_so > 0 else QColor("#94A3B8")
        if cot == 2:
            nghiem_trong = int(thong_tin_tep.get("critical_count", 0))
            return QColor("#DC2626") if nghiem_trong > 0 else QColor("#94A3B8")
        if cot == 3:
            cao = int(thong_tin_tep.get("high_count", 0))
            return QColor("#EA580C") if cao > 0 else QColor("#94A3B8")
        if cot == 4:
            trung_binh = int(thong_tin_tep.get("medium_count", 0))
            return QColor("#D97706") if trung_binh > 0 else QColor("#94A3B8")
        if cot == 5:
            thap = int(thong_tin_tep.get("low_count", 0))
            return QColor("#2563EB") if thap > 0 else QColor("#94A3B8")
        if cot == 6:
            gia_tri_cc = thong_tin_tep.get("cc")
            if isinstance(gia_tri_cc, (int, float)):
                if gia_tri_cc >= 15:
                    return QColor("#DC2626")
                if gia_tri_cc >= 10:
                    return QColor("#D97706")
                return QColor("#0F172A")
            return QColor("#94A3B8")
        if cot == 7:
            gia_tri_mi = thong_tin_tep.get("mi")
            if isinstance(gia_tri_mi, (int, float)):
                if gia_tri_mi < 50:
                    return QColor("#DC2626")
                if gia_tri_mi < 65:
                    return QColor("#D97706")
                return QColor("#059669")
            return QColor("#94A3B8")
        return None

    def headerData(  # pylint: disable=invalid-name
        self,
        section: int,
        orientation: Qt.Orientation,
        role: int = Qt.ItemDataRole.DisplayRole,
    ) -> Any:
        """Trả về tiêu đề các cột ở phần đầu bảng."""
        if orientation == Qt.Orientation.Horizontal and role == Qt.ItemDataRole.DisplayRole:
            if 0 <= section < len(_TIEU_DE_TEP):
                return _TIEU_DE_TEP[section]
        return None

    def nap_danh_sach_tep(self, files: list[dict[str, Any]]) -> None:
        """Cập nhật dữ liệu danh sách tệp và sắp xếp ưu tiên lỗi Critical/High lên đầu."""
        self.beginResetModel()
        danh_sach_sap_xep = sorted(
            files,
            key=lambda muc: (
                int(muc.get("critical_count", 0)),
                int(muc.get("high_count", 0)),
                int(muc.get("total_issues", 0)),
            ),
            reverse=True,
        )
        self._files = danh_sach_sap_xep
        self.endResetModel()

    def lay_thong_tin_tep(self, row: int) -> dict[str, Any] | None:
        """Lấy thông tin tệp tin tại dòng chỉ định."""
        if 0 <= row < len(self._files):
            return self._files[row]
        return None
