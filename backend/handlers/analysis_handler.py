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
        ma_du_an_tho = data.get("project_id")
        if ma_du_an_tho is None:
            return phan_hoi_loi("project_id không hợp lệ hoặc bị thiếu")

        try:
            ma_du_an = int(ma_du_an_tho)
            if ma_du_an <= 0:
                return phan_hoi_loi("project_id không hợp lệ hoặc bị thiếu")
        except (ValueError, TypeError):
            return phan_hoi_loi("project_id không hợp lệ hoặc bị thiếu")

        thu_muc_goc = data.get("workspace_root")
        ket_qua = chay_phan_tich_du_an(project_id=ma_du_an, workspace_root=thu_muc_goc)

        if ket_qua.get("status") == "ok":
            return phan_hoi_thanh_cong(ket_qua)

        thong_bao_loi = ket_qua.get("message") or "Lỗi phân tích mã nguồn"
        return phan_hoi_loi(thong_bao_loi)

    except Exception as loi:  # pylint: disable=broad-exception-caught
        return phan_hoi_loi(f"Lỗi không mong muốn khi phân tích: {loi}")
