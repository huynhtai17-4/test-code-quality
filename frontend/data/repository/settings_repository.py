"""Repository quản lý cấu hình kết nối máy chủ, dịch vụ AI và trọng số tiêu chí."""

from __future__ import annotations

from typing import Any

from frontend import config as frontend_config
from frontend.data.api import api_service


class SettingsRepository:
    """Bọc các lời gọi API cấu hình hệ thống và cập nhật tham số động cục bộ."""

    def ping_server(
        self,
        host: str | None = None,
        port: int | None = None,
        timeout: float = 3.0,
    ) -> bool:
        """Kiểm tra kết nối TCP tới Backend Server."""
        return bool(api_service.ping_server(host=host, port=port, timeout=timeout))

    def get_config(self, active_only: bool = False) -> dict[str, Any]:
        """Lấy danh sách cấu hình trọng số các tiêu chí từ Backend."""
        return api_service.get_config(active_only=active_only)

    def update_config(
        self,
        criterion_or_weights: str | dict[str, float],
        weight: float | None = None,
    ) -> dict[str, Any]:
        """Cập nhật trọng số cho một hoặc nhiều tiêu chí đánh giá."""
        return api_service.update_config(criterion_or_weights, weight=weight)

    def check_ai_health(self, endpoint: str | None = None) -> dict[str, Any]:
        """Kiểm tra trạng thái hoạt động của dịch vụ AI."""
        return api_service.check_ai_health(endpoint=endpoint)

    def update_ai_config(self, endpoint: str, model: str) -> dict[str, Any]:
        """Đồng bộ cấu hình AI endpoint và mô hình lên Backend."""
        return api_service.update_ai_config(endpoint=endpoint, model=model)

    def update_local_server_config(self, host: str, port: int) -> None:
        """Cập nhật động cấu hình Host và Port của Backend ở phía Client."""
        frontend_config.update_server_config(host, port)

    def update_local_ai_config(self, endpoint: str, model: str) -> None:
        """Cập nhật động cấu hình AI Endpoint và Model ở phía Client."""
        frontend_config.update_ai_config(endpoint, model)

    def save_all_settings(
        self,
        ai_endpoint: str,
        ai_model: str,
        weights: dict[str, float],
    ) -> dict[str, Any]:
        """Đồng bộ cấu hình AI và bộ trọng số 6 tiêu chí lên máy chủ Backend."""
        ai_resp = api_service.update_ai_config(ai_endpoint, ai_model)
        if isinstance(ai_resp, dict) and ai_resp.get("status") == "error":
            return ai_resp
        return api_service.update_config(weights)
