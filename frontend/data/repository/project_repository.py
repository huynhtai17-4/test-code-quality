"""Repository quản lý các thao tác truy xuất và cập nhật dữ liệu dự án."""

from __future__ import annotations

from typing import Any

from frontend.data.api import api_service


class ProjectRepository:
    """Bọc các lời gọi API CRUD cho thực thể Dự án (Project)."""

    def lay_danh_sach_du_an(self) -> dict[str, Any]:
        """Lấy danh sách tất cả dự án từ máy chủ Backend."""
        return api_service.lay_danh_sach_du_an()

    def lay_chi_tiet_du_an(self, project_id: int) -> dict[str, Any]:
        """Lấy thông tin chi tiết của một dự án theo mã định danh."""
        return api_service.lay_chi_tiet_du_an(project_id)

    def tao_du_an(
        self,
        name: str,
        path: str,
        desc: str = "",
        source_type: str = "local",
        timeout: float = 60.0,
    ) -> dict[str, Any]:
        """Đăng ký một dự án mới vào hệ thống."""
        return api_service.tao_du_an(
            name=name,
            path=path,
            desc=desc,
            source_type=source_type,
            timeout=timeout,
        )

    def cap_nhat_du_an(
        self,
        project_id: int,
        name: str | None = None,
        path: str | None = None,
        description: str | None = None,
        source_type: str | None = None,
    ) -> dict[str, Any]:
        """Cập nhật thông tin cấu hình của dự án."""
        return api_service.cap_nhat_du_an(
            project_id=project_id,
            name=name,
            path=path,
            description=description,
            source_type=source_type,
        )

    def xoa_du_an(self, project_id: int) -> dict[str, Any]:
        """Xóa một dự án cùng dữ liệu lịch sử liên quan."""
        return api_service.xoa_du_an(project_id)
