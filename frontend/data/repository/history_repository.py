"""Repository quản lý dữ liệu lịch sử các phiên phân tích của dự án."""

from __future__ import annotations

from typing import Any

from frontend.data.api import api_service


class HistoryRepository:
    """Bọc các lời gọi API đọc và xóa lịch sử phiên phân tích."""

    def lay_lich_su_quet(self, project_id: int, limit: int = 50) -> dict[str, Any]:
        """Lấy danh sách các phiên phân tích trước đây của dự án."""
        return api_service.lay_lich_su_quet(project_id=project_id, limit=limit)

    def xoa_lich_su_quet(self, session_id: int) -> dict[str, Any]:
        """Xóa một phiên phân tích khỏi lịch sử lưu trữ."""
        return api_service.xoa_lich_su_quet(session_id)
