"""Data Model quản lý danh sách các phiên phân tích trong lịch sử kiểm định."""

from __future__ import annotations

import json
from typing import Any

from PyQt6.QtCore import (  # pylint: disable=no-name-in-module
    QAbstractTableModel,
    QModelIndex,
    Qt,
)
from PyQt6.QtGui import QColor, QFont  # pylint: disable=no-name-in-module

from frontend.ui.theme import (
    GRADE_COLORS,
    SEV_CRITICAL,
    SEV_HIGH,
    TEXT_MAIN,
    TEXT_MUTED,
    dinh_dang_ngay_gio,
    lay_phong_chu_code,
)

_TIEU_DE_BANG = (
    "Mã phiên",
    "Thời gian",
    "Điểm số",
    "Xếp loại",
    "Tổng lỗi",
    "Nghiêm trọng (C / H)",
    "Khác (M / L)",
)


def dinh_dang_ngay_ngan(raw_dt: Any) -> str:
    """Định dạng ngày ngắn dd/MM cho biểu đồ xu hướng."""
    if not raw_dt:
        return ""
    chuoi_day_du = dinh_dang_ngay_gio(raw_dt)
    if " " in chuoi_day_du:
        return chuoi_day_du.split(" ")[0]
    return chuoi_day_du


def doc_json_tom_tat(summary_data: Any) -> dict[str, Any]:
    """Phân tích trường summary sang dictionary an toàn."""
    if isinstance(summary_data, dict):
        return summary_data
    if isinstance(summary_data, str) and summary_data.strip():
        try:
            du_lieu_phan_tich = json.loads(summary_data)
            if isinstance(du_lieu_phan_tich, dict):
                return du_lieu_phan_tich
        except (json.JSONDecodeError, TypeError):
            pass
    return {}


def lay_so_luong_theo_muc_do(session: dict[str, Any]) -> tuple[int, int, int, int]:
    """Trích xuất bộ (Critical, High, Medium, Low) từ session."""
    tom_tat = doc_json_tom_tat(session.get("summary"))
    phan_bo = tom_tat.get("severity_distribution", {})
    if not isinstance(phan_bo, dict):
        phan_bo = {}

    nghiem_trong = int(phan_bo.get("Critical", 0))
    cao = int(phan_bo.get("High", 0))
    trung_binh = int(phan_bo.get("Medium", 0))
    thap = int(phan_bo.get("Low", 0))

    if nghiem_trong == 0 and cao == 0 and session.get("security_issues_count"):
        cao = int(session.get("security_issues_count") or 0)

    return nghiem_trong, cao, trung_binh, thap


def lay_diem_6_tieu_chi(session: dict[str, Any]) -> dict[str, float]:
    """Trích xuất điểm số đầy đủ 6 tiêu chí từ session summary hoặc chỉ số trực tiếp."""
    tom_tat = doc_json_tom_tat(session.get("summary"))
    diem_so = tom_tat.get("criteria_scores", {})
    if not isinstance(diem_so, dict):
        diem_so = {}

    do_phuc_tap = diem_so.get("complexity")
    if do_phuc_tap is None:
        do_phuc_tap = session.get("maintainability_index") or 0.0

    diem_pylint = diem_so.get("pylint")
    if diem_pylint is None:
        diem_pylint = session.get("pylint_score") or 0.0

    return {
        "complexity": float(do_phuc_tap),
        "security": float(diem_so.get("security") or 0.0),
        "pylint": float(diem_pylint),
        "health": float(diem_so.get("health") or 0.0),
        "dependency": float(diem_so.get("dependency") or 0.0),
        "malware": float(diem_so.get("malware") or 0.0),
    }


class HistoryTableModel(QAbstractTableModel):
    """
    Model dữ liệu hiển thị danh sách các phiên quét trong lịch sử (7 cột chuẩn).

    0: Mã phiên (#ID), 1: Thời gian, 2: Điểm số, 3: Xếp loại,
    4: Tổng lỗi, 5: Nghiêm trọng (C / H), 6: Khác (M / L).
    """

    def __init__(self, sessions: list[dict[str, Any]] | None = None) -> None:
        super().__init__()
        self._sessions: list[dict[str, Any]] = []
        self._font_code: QFont = lay_phong_chu_code(11)
        if sessions:
            self.nap_lich_su_phien(sessions)

    def rowCount(self, parent: QModelIndex = QModelIndex()) -> int:  # pylint: disable=invalid-name
        """Số dòng trong bảng dữ liệu."""
        return 0 if parent.isValid() else len(self._sessions)

    def columnCount(self, parent: QModelIndex = QModelIndex()) -> int:  # pylint: disable=invalid-name
        """Số lượng 7 cột dữ liệu lịch sử."""
        return 0 if parent.isValid() else len(_TIEU_DE_BANG)

    def headerData(  # pylint: disable=invalid-name
        self,
        section: int,
        orientation: Qt.Orientation,
        role: int = Qt.ItemDataRole.DisplayRole,
    ) -> Any:
        """Cung cấp tiêu đề cột theo phương ngang."""
        if orientation == Qt.Orientation.Horizontal and role == Qt.ItemDataRole.DisplayRole:
            if 0 <= section < len(_TIEU_DE_BANG):
                return _TIEU_DE_BANG[section]
        return None

    def data(self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole) -> Any:
        """Cung cấp nội dung, màu sắc, phông chữ và căn lề cho các ô."""
        if not index.isValid() or not 0 <= index.row() < len(self._sessions):
            return None

        phien = self._sessions[index.row()]
        cot = index.column()
        ket_qua: Any = None

        if role == Qt.ItemDataRole.DisplayRole:
            ket_qua = self._lay_du_lieu_hien_thi(phien, cot)
        elif role == Qt.ItemDataRole.ForegroundRole:
            ket_qua = self._lay_mau_chu(phien, cot)
        elif role == Qt.ItemDataRole.FontRole and cot in (0, 5, 6):
            ket_qua = self._font_code
        elif role == Qt.ItemDataRole.TextAlignmentRole:
            if cot in (2, 4):
                ket_qua = int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            elif cot in (0, 3, 5, 6):
                ket_qua = int(Qt.AlignmentFlag.AlignCenter)
        elif role == Qt.ItemDataRole.UserRole:
            ket_qua = phien

        return ket_qua

    @staticmethod
    def _lay_du_lieu_hien_thi(phien: dict[str, Any], cot: int) -> str:
        """Trích xuất nội dung văn bản hiển thị theo cột."""
        nghiem_trong, cao, trung_binh, thap = lay_so_luong_theo_muc_do(phien)

        ham_trich_xuat = (
            lambda p: f"#{p.get('id', '—')}",
            lambda p: dinh_dang_ngay_gio(p.get("started_at") or p.get("completed_at")),
            lambda p: (
                f"{float(p['total_score']):.1f} / 100" if p.get("total_score") is not None else "—"
            ),
            lambda p: str(p.get("grade") or "—").upper(),
            lambda p: str(p.get("total_issues") if p.get("total_issues") is not None else 0),
            lambda _p: f"C: {nghiem_trong} | H: {cao}",
            lambda _p: f"M: {trung_binh} | L: {thap}",
        )
        if 0 <= cot < len(ham_trich_xuat):
            return ham_trich_xuat[cot](phien)
        return ""

    @staticmethod
    def _lay_mau_chu(phien: dict[str, Any], cot: int) -> QColor | None:
        """Cung cấp màu sắc chữ trực quan theo xếp loại hoặc mức độ nghiêm trọng."""
        if cot == 3:
            xep_loai = str(phien.get("grade") or "").upper()
            return QColor(GRADE_COLORS.get(xep_loai, TEXT_MAIN))
        if cot == 5:
            nghiem_trong, cao, _, _ = lay_so_luong_theo_muc_do(phien)
            if nghiem_trong > 0:
                return QColor(SEV_CRITICAL)
            if cao > 0:
                return QColor(SEV_HIGH)
            return QColor(TEXT_MUTED)
        return None

    def nap_lich_su_phien(self, sessions: list[dict[str, Any]]) -> None:
        """Nạp danh sách phiên quét mới và tự động sắp xếp mới nhất lên đầu."""
        self.beginResetModel()
        self._sessions = list(sessions)
        self._sessions.sort(
            key=lambda muc: (
                str(muc.get("started_at") or muc.get("completed_at") or ""),
                int(muc.get("id") or 0),
            ),
            reverse=True,
        )
        self.endResetModel()

    def lay_tat_ca_phien(self) -> list[dict[str, Any]]:
        """Lấy danh sách phiên quét hiện tại."""
        return list(self._sessions)

    def lay_phien_tai_dong(self, row: int) -> dict[str, Any] | None:
        """Lấy bản ghi phiên quét tại vị trí chỉ định."""
        if 0 <= row < len(self._sessions):
            return self._sessions[row]
        return None

    def xoa_dong_phien(self, session_id: int) -> bool:
        """Xóa một phiên quét khỏi model theo session_id."""
        for chi_so_dong, muc in enumerate(self._sessions):
            if muc.get("id") == session_id:
                self.beginRemoveRows(QModelIndex(), chi_so_dong, chi_so_dong)
                self._sessions.pop(chi_so_dong)
                self.endRemoveRows()
                return True
        return False
