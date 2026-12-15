"""Các hàm tiện ích dùng chung cho tầng Handlers."""

import logging
from typing import Any

logger = logging.getLogger(__name__)


def phan_hoi_thanh_cong(data: Any = None) -> dict[str, Any]:
    """Tạo phản hồi chuẩn trạng thái thành công."""
    return {"status": "ok", "data": data}


def phan_hoi_loi(message: str) -> dict[str, Any]:
    """Tạo phản hồi chuẩn trạng thái lỗi."""
    return {"status": "error", "message": str(message)}


def doc_so_nguyen_duong(value: Any, field_name: str) -> int:
    """Chuyển đổi và kiểm tra giá trị là số nguyên dương (> 0)."""
    if value is None:
        raise ValueError(f"Thiếu trường bắt buộc: '{field_name}'")
    try:
        so_nguyen = int(value)
    except (TypeError, ValueError) as loi:
        raise ValueError(f"Trường '{field_name}' phải là số nguyên hợp lệ") from loi

    if so_nguyen <= 0:
        raise ValueError(f"Trường '{field_name}' phải lớn hơn 0")
    return so_nguyen
