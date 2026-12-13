"""Handler xử lý yêu cầu chạy phân tích mã nguồn qua analysis_service."""

from typing import Any

from backend.handlers._base import phan_hoi_loi, phan_hoi_thanh_cong
from backend.services import chay_phan_tich_du_an


def xu_ly_chay_phan_tich(data: dict[str, Any]) -> dict[str, Any]:
    """Xử lý yêu cầu chạy phân tích mã nguồn dự án qua analysis_service.

    Args:
        data: Dữ liệu yêu cầu chứa 'project_id' (bắt buộc) và 'workspace_root' (tùy chọn).

    Returns:
        dict: Phản hồi chuẩn {"status": "ok", "data": ...} hoặc {"status": "error", "message": ...}.
    """
    try:
        raw_id = data.get("project_id")
        if raw_id is None:
            return phan_hoi_loi("project_id không hợp lệ hoặc bị thiếu")

        try:
            project_id = int(raw_id)
            if project_id <= 0:
                return phan_hoi_loi("project_id không hợp lệ hoặc bị thiếu")
        except (ValueError, TypeError):
            return phan_hoi_loi("project_id không hợp lệ hoặc bị thiếu")

        workspace_root = data.get("workspace_root")
        result = chay_phan_tich_du_an(project_id=project_id, workspace_root=workspace_root)

        if result.get("status") == "ok":
            return phan_hoi_thanh_cong(result)

        error_msg = result.get("message") or "Lỗi phân tích mã nguồn"
        return phan_hoi_loi(error_msg)

    except Exception as exc:  # pylint: disable=broad-exception-caught
        return phan_hoi_loi(f"Lỗi không mong muốn khi phân tích: {exc}")
