"""Module điều phối và định tuyến các yêu cầu từ Client tới Handler tương ứng."""

import logging
from collections.abc import Callable
from typing import Any

from backend.handlers import (
    xu_ly_kiem_tra_ai,
    xu_ly_them_loi,
    xu_ly_tao_du_an,
    xu_ly_xoa_phien_quet,
    xu_ly_xoa_loi,
    xu_ly_xoa_du_an,
    xu_ly_giai_thich_loi_ai,
    xu_ly_lay_cau_hinh,
    xu_ly_chi_tiet_du_an,
    xu_ly_lich_su_quet,
    xu_ly_danh_sach_loi,
    xu_ly_danh_sach_du_an,
    xu_ly_chay_phan_tich,
    xu_ly_cap_nhat_cau_hinh_ai,
    xu_ly_cap_nhat_cau_hinh,
    xu_ly_cap_nhat_trang_thai_loi,
    xu_ly_cap_nhat_du_an,
)

logger = logging.getLogger(__name__)

HandlerType = Callable[[dict[str, Any]], dict[str, Any]]

ACTION_ROUTES: dict[str, HandlerType] = {
    # Nhóm dự án
    "project.create": xu_ly_tao_du_an,
    "project.list": xu_ly_danh_sach_du_an,
    "project.get": xu_ly_chi_tiet_du_an,
    "project.update": xu_ly_cap_nhat_du_an,
    "project.delete": xu_ly_xoa_du_an,
    # Nhóm phân tích
    "analysis.run": xu_ly_chay_phan_tich,
    # Nhóm sự cố (Issues)
    "issue.list": xu_ly_danh_sach_loi,
    "issue.update_status": xu_ly_cap_nhat_trang_thai_loi,
    "issue.delete": xu_ly_xoa_loi,
    "issue.create": xu_ly_them_loi,
    # Nhóm lịch sử quét
    "history.list": xu_ly_lich_su_quet,
    "history.delete": xu_ly_xoa_phien_quet,
    # Nhóm cấu hình
    "config.get": xu_ly_lay_cau_hinh,
    "config.update": xu_ly_cap_nhat_cau_hinh,
    # Nhóm trí tuệ nhân tạo (AI)
    "ai.explain_issue": xu_ly_giai_thich_loi_ai,
    "ai.health": xu_ly_kiem_tra_ai,
    "ai.config": xu_ly_cap_nhat_cau_hinh_ai,
}


def dieu_phoi_yeu_cau(request: Any) -> dict[str, Any]:
    """
    Điều phối yêu cầu từ Client dựa trên trường 'action' tới handler tương ứng.

    Args:
        request: Dữ liệu yêu cầu từ Client (phải là dict dạng JSON đối tượng).

    Returns:
        dict: Kết quả phản hồi từ handler hoặc thông báo lỗi chuẩn.
    """
    if not isinstance(request, dict):
        return {
            "status": "error",
            "message": "Yêu cầu phải ở định dạng JSON đối tượng",
        }

    action = request.get("action")
    if not action or not isinstance(action, str):
        return {
            "status": "error",
            "message": "Thiếu trường 'action' trong yêu cầu",
        }

    clean_action = action.strip()
    handler_func = ACTION_ROUTES.get(clean_action)
    if not handler_func:
        return {
            "status": "error",
            "message": f"Hành động '{clean_action}' không được hỗ trợ",
        }

    data = request.get("data")
    if not isinstance(data, dict):
        data = {}

    try:
        return handler_func(data)
    except Exception as exc:  # pylint: disable=broad-exception-caught
        logger.exception("Lỗi bất thường khi xử lý hành động '%s': %s", clean_action, exc)
        return {
            "status": "error",
            "message": f"Lỗi nội bộ khi xử lý '{clean_action}': {exc}",
        }
