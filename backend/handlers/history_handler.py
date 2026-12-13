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
        project_id = doc_so_nguyen_duong(data.get("project_id"), "project_id")

        raw_limit = data.get("limit", 50)
        try:
            limit = int(raw_limit)
            if limit <= 0:
                limit = 50
        except (ValueError, TypeError):
            limit = 50

        sessions = session_repository.lay_lich_su_phien_theo_du_an(project_id=project_id, limit=limit)
        return phan_hoi_thanh_cong(sessions)
    except Exception as exc:  # pylint: disable=broad-exception-caught
        return phan_hoi_loi(f"Lỗi khi lấy lịch sử quét: {exc}")


def xu_ly_xoa_phien_quet(data: dict[str, Any]) -> dict[str, Any]:
    """Xóa một phiên quét theo session_id (tự động xóa kèm các issue thuộc phiên đó)."""
    try:
        session_id = doc_so_nguyen_duong(data.get("session_id"), "session_id")
        deleted = session_repository.xoa_phien_quet(session_id)
        return phan_hoi_thanh_cong({"deleted": deleted})
    except Exception as exc:  # pylint: disable=broad-exception-caught
        return phan_hoi_loi(f"Lỗi khi xóa phiên quét: {exc}")
