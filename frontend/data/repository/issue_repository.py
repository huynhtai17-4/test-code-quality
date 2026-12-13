"""Repository quản lý các thao tác dữ liệu cho danh sách lỗi mã nguồn."""

from __future__ import annotations

import logging
from typing import Any

from frontend.data.api import api_service

logger = logging.getLogger(__name__)


class IssueRepository:
    """Bọc các lời gọi API quản lý, cập nhật hàng loạt và giải thích lỗi bằng AI."""

    def lay_danh_sach_loi(
        self,
        session_id: int,
        status: str | None = None,
        severity: str | None = None,
        tool: str | None = None,
    ) -> dict[str, Any]:
        """Tải danh sách lỗi của một phiên phân tích."""
        return api_service.lay_danh_sach_loi(
            session_id=session_id,
            status=status,
            severity=severity,
            tool=tool,
        )

    def cap_nhat_trang_thai_loi(
        self,
        issue_id: int,
        status: str,
        note: str | None = None,
    ) -> dict[str, Any]:
        """Cập nhật trạng thái xử lý và ghi chú của một lỗi."""
        return api_service.cap_nhat_trang_thai_loi(
            issue_id=issue_id,
            status=status,
            note=note,
        )

    def cap_nhat_hang_loat_trang_thai(
        self,
        issue_ids: list[int],
        new_status: str,
    ) -> list[int]:
        """Cập nhật trạng thái hàng loạt cho nhiều lỗi và trả về danh sách ID thành công."""
        succeeded: list[int] = []
        for iid in issue_ids:
            try:
                api_service.cap_nhat_trang_thai_loi(iid, new_status)
                succeeded.append(iid)
            except Exception as exc:  # pylint: disable=broad-exception-caught
                logger.debug("Lỗi cập nhật trạng thái issue %s: %s", iid, exc)
        return succeeded

    def xoa_loi(self, issue_id: int) -> dict[str, Any]:
        """Xóa một lỗi đơn lẻ khỏi cơ sở dữ liệu."""
        return api_service.xoa_loi(issue_id)

    def xoa_nhieu_loi(self, issue_ids: list[int]) -> list[int]:
        """Xóa nhiều lỗi và trả về danh sách ID đã xóa thành công."""
        deleted: list[int] = []
        for iid in issue_ids:
            try:
                api_service.xoa_loi(iid)
                deleted.append(iid)
            except Exception as exc:  # pylint: disable=broad-exception-caught
                logger.debug("Lỗi xóa issue %s: %s", iid, exc)
        return deleted

    def them_loi_thu_cong(
        self,
        session_id: int,
        file_path: str,
        line_number: int | None = None,
        severity: str = "medium",
        message: str = "",
        note: str | None = None,
    ) -> dict[str, Any]:
        """Tạo mới một lỗi ghi nhận thủ công trong phiên phân tích."""
        return api_service.them_loi_thu_cong(
            session_id=session_id,
            file=file_path,
            line=line_number,
            severity=severity,
            message=message,
            note=note,
        )

    def yeu_cau_ai_giai_thich_loi(self, issue_id: int) -> dict[str, Any]:
        """Yêu cầu AI phân tích chuyên sâu và đề xuất bản vá cho một lỗi."""
        return api_service.yeu_cau_ai_giai_thich_loi(issue_id)
