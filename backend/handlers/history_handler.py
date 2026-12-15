"""Handler xử lý các yêu cầu xem và xóa lịch sử phiên quét (history/sessions)."""

from typing import Any

from backend.data.repository import session_repository
from backend.handlers._base import phan_hoi_loi, doc_so_nguyen_duong, phan_hoi_thanh_cong


def xu_ly_lich_su_quet(data: dict[str, Any]) -> dict[str, Any]:
    """Lấy danh sách lịch sử các phiên quét của một dự án.

    Yêu cầu: project_id.
    Tùy chọn: limit (mặc định 50).
    """
    try:
        ma_du_an = doc_so_nguyen_duong(data.get("project_id"), "project_id")

        gioi_han_tho = data.get("limit", 50)
        try:
            gioi_han = int(gioi_han_tho)
            if gioi_han <= 0:
                gioi_han = 50
        except (ValueError, TypeError):
            gioi_han = 50

        danh_sach_phien = session_repository.lay_lich_su_phien_theo_du_an(
            project_id=ma_du_an,
            limit=gioi_han,
        )
        return phan_hoi_thanh_cong(danh_sach_phien)
    except Exception as loi:  # pylint: disable=broad-exception-caught
        return phan_hoi_loi(f"Lỗi khi lấy lịch sử quét: {loi}")


def xu_ly_xoa_phien_quet(data: dict[str, Any]) -> dict[str, Any]:
    """Xóa một phiên quét theo session_id (tự động xóa kèm các issue thuộc phiên đó)."""
    try:
        ma_phien = doc_so_nguyen_duong(data.get("session_id"), "session_id")
        da_xoa = session_repository.xoa_phien_quet(ma_phien)
        return phan_hoi_thanh_cong({"deleted": da_xoa})
    except Exception as loi:  # pylint: disable=broad-exception-caught
        return phan_hoi_loi(f"Lỗi khi xóa phiên quét: {loi}")
