"""Handler xử lý các yêu cầu xem và cập nhật cấu hình trọng số và cấu hình AI."""

from typing import Any

from backend.data.repository import config_repository
from backend.handlers._base import phan_hoi_loi, phan_hoi_thanh_cong
from backend.services import ai_service


def xu_ly_lay_cau_hinh(data: dict[str, Any]) -> dict[str, Any]:
    """Lấy danh sách các tiêu chí và trọng số chấm điểm.

    Tùy chọn: active_only (bool, mặc định False).
    """
    try:
        chi_lay_dang_bat = bool(data.get("active_only", False))
        danh_sach_cau_hinh = config_repository.lay_tat_ca_cau_hinh(active_only=chi_lay_dang_bat)
        return phan_hoi_thanh_cong(danh_sach_cau_hinh)
    except Exception as loi:  # pylint: disable=broad-exception-caught
        return phan_hoi_loi(f"Lỗi khi đọc cấu hình trọng số: {loi}")


def _doc_bang_trong_so(du_lieu: dict[str, Any]) -> dict[str, float]:
    """Trích xuất và kiểm tra tính hợp lệ của dữ liệu trọng số từ yêu cầu."""
    bang_trong_so: dict[str, float] = {}

    if "weights" in du_lieu and isinstance(du_lieu["weights"], dict):
        for ma_tieu_chi, gia_tri in du_lieu["weights"].items():
            trong_so_so_thuc = float(gia_tri)
            if trong_so_so_thuc < 0 or trong_so_so_thuc > 100:
                raise ValueError(f"Trọng số của '{ma_tieu_chi}' phải từ 0 đến 100: {gia_tri}")
            bang_trong_so[str(ma_tieu_chi).strip()] = trong_so_so_thuc

    elif "weights" in du_lieu and isinstance(du_lieu["weights"], list):
        for muc in du_lieu["weights"]:
            if isinstance(muc, dict):
                ma_tieu_chi = str(muc.get("metric_key") or muc.get("criterion") or "").strip()
                gia_tri = float(muc.get("weight", 0.0))
                if not ma_tieu_chi:
                    raise ValueError(
                        "Mỗi tiêu chí trong danh sách phải có tên (metric_key/criterion)"
                    )
                if gia_tri < 0 or gia_tri > 100:
                    raise ValueError(f"Trọng số của '{ma_tieu_chi}' phải từ 0 đến 100: {gia_tri}")
                bang_trong_so[ma_tieu_chi] = gia_tri

    elif ("metric_key" in du_lieu or "criterion" in du_lieu) and "weight" in du_lieu:
        ma_tieu_chi = str(du_lieu.get("metric_key") or du_lieu.get("criterion") or "").strip()
        gia_tri = float(du_lieu["weight"])
        if not ma_tieu_chi:
            raise ValueError("Tên tiêu chí (metric_key / criterion) không được để trống")
        if gia_tri < 0 or gia_tri > 100:
            raise ValueError(f"Trọng số của '{ma_tieu_chi}' phải từ 0 đến 100: {gia_tri}")
        bang_trong_so[ma_tieu_chi] = gia_tri

    return bang_trong_so


def xu_ly_cap_nhat_cau_hinh(data: dict[str, Any]) -> dict[str, Any]:
    """Cập nhật trọng số chấm điểm cho một hoặc nhiều tiêu chí.

    Hỗ trợ:
    - Cập nhật đơn: {'metric_key': str, 'weight': float}
    - Cập nhật nhiều: {'weights': {key: weight, ...}} hoặc list các dict.
    """
    try:
        bang_trong_so = _doc_bang_trong_so(data)
        if not bang_trong_so:
            return phan_hoi_loi("Không tìm thấy dữ liệu trọng số hợp lệ cần cập nhật")

        if len(bang_trong_so) == 1:
            ma_tieu_chi, gia_tri = next(iter(bang_trong_so.items()))
            da_cap_nhat = config_repository.cap_nhat_trong_so(ma_tieu_chi, gia_tri)
            return phan_hoi_thanh_cong({"updated": da_cap_nhat, "updated_count": 1 if da_cap_nhat else 0})

        so_luong_cap_nhat = config_repository.cap_nhat_nhieu_trong_so(bang_trong_so)
        return phan_hoi_thanh_cong({"updated": so_luong_cap_nhat > 0, "updated_count": so_luong_cap_nhat})
    except Exception as loi:  # pylint: disable=broad-exception-caught
        return phan_hoi_loi(f"Lỗi khi cập nhật trọng số: {loi}")


def xu_ly_cap_nhat_cau_hinh_ai(data: dict[str, Any]) -> dict[str, Any]:
    """Cập nhật cấu hình runtime cho dịch vụ AI (endpoint và model)."""
    try:
        dia_chi_ai_tho = data.get("endpoint")
        ten_mo_hinh_tho = data.get("model")

        dia_chi_ai = str(dia_chi_ai_tho).strip() if dia_chi_ai_tho is not None else None
        ten_mo_hinh = str(ten_mo_hinh_tho).strip() if ten_mo_hinh_tho is not None else None

        if not dia_chi_ai and not ten_mo_hinh:
            return phan_hoi_loi("Cần cung cấp ít nhất một trường 'endpoint' hoặc 'model'")

        cau_hinh_moi = ai_service.cap_nhat_cau_hinh_ai(endpoint=dia_chi_ai, model=ten_mo_hinh)
        return phan_hoi_thanh_cong(cau_hinh_moi)
    except ValueError as loi:
        return phan_hoi_loi(str(loi))
    except Exception as loi:  # pylint: disable=broad-exception-caught
        return phan_hoi_loi(f"Lỗi khi cập nhật cấu hình AI: {loi}")
