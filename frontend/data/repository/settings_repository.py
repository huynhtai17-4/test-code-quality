"""Repository quản lý cấu hình kết nối máy chủ, dịch vụ AI và trọng số tiêu chí."""

from __future__ import annotations

from typing import Any

from frontend import config as frontend_config
from frontend.data.api import api_service


class SettingsRepository:
    """Bọc các lời gọi API cấu hình hệ thống và cập nhật tham số động cục bộ."""

    def kiem_tra_ket_noi_server(
        self,
        host: str | None = None,
        port: int | None = None,
        timeout: float = 3.0,
    ) -> bool:
        """Kiểm tra kết nối TCP tới Backend Server."""
        return bool(api_service.kiem_tra_ket_noi_server(host=host, port=port, timeout=timeout))

    def lay_cau_hinh_trong_so(self, active_only: bool = False) -> dict[str, Any]:
        """Lấy danh sách cấu hình trọng số các tiêu chí từ Backend."""
        return api_service.lay_cau_hinh_trong_so(active_only=active_only)

    def cap_nhat_trong_so(
        self,
        criterion_or_weights: str | dict[str, float],
        weight: float | None = None,
    ) -> dict[str, Any]:
        """Cập nhật trọng số cho một hoặc nhiều tiêu chí đánh giá."""
        return api_service.cap_nhat_trong_so(criterion_or_weights, weight=weight)

    def kiem_tra_trang_thai_ai(self, endpoint: str | None = None) -> dict[str, Any]:
        """Kiểm tra trạng thái hoạt động của dịch vụ AI."""
        return api_service.kiem_tra_trang_thai_ai(endpoint=endpoint)

    def cap_nhat_cau_hinh_ai_client(self, endpoint: str, model: str) -> dict[str, Any]:
        """Đồng bộ cấu hình AI endpoint và mô hình lên Backend."""
        return api_service.cap_nhat_cau_hinh_ai_client(endpoint=endpoint, model=model)

    def cap_nhat_cau_hinh_server_cuc_bo(self, host: str, port: int) -> None:
        """Cập nhật động cấu hình Host và Port của Backend ở phía Client."""
        frontend_config.cap_nhat_cau_hinh_server(host, port)

    def cap_nhat_cau_hinh_ai_cuc_bo(self, endpoint: str, model: str) -> None:
        """Cập nhật động cấu hình AI Endpoint và Model ở phía Client."""
        frontend_config.cap_nhat_cau_hinh_ai_client(endpoint, model)

    def luu_toan_bo_cai_dat(
        self,
        ai_endpoint: str,
        ai_model: str,
        weights: dict[str, float],
    ) -> dict[str, Any]:
        """Đồng bộ cấu hình AI và bộ trọng số 6 tiêu chí lên máy chủ Backend."""
        phan_hoi_ai = api_service.cap_nhat_cau_hinh_ai_client(ai_endpoint, ai_model)
        if isinstance(phan_hoi_ai, dict) and phan_hoi_ai.get("status") == "error":
            return phan_hoi_ai
        return api_service.cap_nhat_trong_so(weights)
