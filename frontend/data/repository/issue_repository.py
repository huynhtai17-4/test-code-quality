"""Repository quản lý các thao tác dữ liệu cho danh sách lỗi mã nguồn."""

from __future__ import annotations

import logging
from typing import Any

from frontend.data.api import api_service

logger = logging.getLogger(__name__)


class IssueRepository:
    """Bọc các lời gọi API quản lý, cập nhật hàng loạt và giải thích lỗi bằng AI."""

    def list_issues(
        self,
        session_id: int,
        status: str | None = None,
        severity: str | None = None,
        tool: str | None = None,
    ) -> dict[str, Any]:
        """Tải danh sách lỗi của một phiên phân tích."""
        return api_service.list_issues(
            session_id=session_id,
            status=status,
            severity=severity,
            tool=tool,
        )

    def update_issue_status(
        self,
        issue_id: int,
        status: str,
        note: str | None = None,
    ) -> dict[str, Any]:
        """Cập nhật trạng thái xử lý và ghi chú của một lỗi."""
        return api_service.update_issue_status(
            issue_id=issue_id,
            status=status,
            note=note,
        )

    def batch_update_status(
        self,
        issue_ids: list[int],
        new_status: str,
    ) -> list[int]:
        """Cập nhật trạng thái hàng loạt cho nhiều lỗi và trả về danh sách ID thành công."""
        succeeded: list[int] = []
        for iid in issue_ids:
            try:
                api_service.update_issue_status(iid, new_status)
                succeeded.append(iid)
            except Exception as exc:  # pylint: disable=broad-exception-caught
                logger.debug("Lỗi cập nhật trạng thái issue %s: %s", iid, exc)
        return succeeded

    def delete_issue(self, issue_id: int) -> dict[str, Any]:
        """Xóa một lỗi đơn lẻ khỏi cơ sở dữ liệu."""
        return api_service.delete_issue(issue_id)

    def delete_issues(self, issue_ids: list[int]) -> list[int]:
        """Xóa nhiều lỗi và trả về danh sách ID đã xóa thành công."""
        deleted: list[int] = []
        for iid in issue_ids:
            try:
                api_service.delete_issue(iid)
                deleted.append(iid)
            except Exception as exc:  # pylint: disable=broad-exception-caught
                logger.debug("Lỗi xóa issue %s: %s", iid, exc)
        return deleted

    def create_manual_issue(
        self,
        session_id: int,
        file_path: str,
        line_number: int | None = None,
        severity: str = "medium",
        message: str = "",
        note: str | None = None,
    ) -> dict[str, Any]:
        """Tạo mới một lỗi ghi nhận thủ công trong phiên phân tích."""
        return api_service.create_manual_issue(
            session_id=session_id,
            file=file_path,
            line=line_number,
            severity=severity,
            message=message,
            note=note,
        )

    def explain_issue(self, issue_id: int) -> dict[str, Any]:
        """Yêu cầu AI phân tích chuyên sâu và đề xuất bản vá cho một lỗi."""
        return api_service.explain_issue(issue_id)
