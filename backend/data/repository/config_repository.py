"""Repository xử lý các thao tác dữ liệu cho bảng scoring_config."""

from typing import Any, Optional

from backend.data.database.connection import lay_ket_noi_mysql
from backend.data.database.migrations import CANONICAL_CONFIG_MAP

from .base_repository import truy_van_nhieu_dong

_SQL_CAP_NHAT_TRONG_SO = """
    UPDATE scoring_config
    SET weight = %s,
        is_active = CASE WHEN %s THEN %s ELSE is_active END
    WHERE metric_key = %s
"""

_SQL_THEM_TRONG_SO = """
    INSERT INTO scoring_config (metric_key, metric_name, weight, description, is_active)
    VALUES (%s, %s, %s, %s, %s)
"""


def _kiem_tra_gia_tri_trong_so(trong_so: float) -> None:
    """Kiểm tra trọng số nằm trong khoảng hợp lệ [0, 100]."""
    if trong_so < 0 or trong_so > 100:
        raise ValueError(f"Trọng số phải nằm trong khoảng 0 đến 100 (nhận được: {trong_so})")


def _tra_cuu_mo_ta_tieu_chi(khoa_tieu_chi: str) -> tuple[str, str]:
    """Lấy tên hiển thị và mô tả chuẩn cho tiêu chí chấm điểm."""
    if khoa_tieu_chi in CANONICAL_CONFIG_MAP:
        ten, _, mo_ta = CANONICAL_CONFIG_MAP[khoa_tieu_chi]
        return ten, mo_ta
    return (
        khoa_tieu_chi.replace("_", " ").title(),
        f"Trọng số đánh giá tiêu chí {khoa_tieu_chi}",
    )


def _luu_mot_cau_hinh(
    cursor: Any,
    khoa_tieu_chi: str,
    trong_so: float,
    dang_kich_hoat: Optional[bool] = None,
) -> int:
    """Cập nhật bản ghi trọng số hoặc tự động chèn mới nếu tiêu chí chưa tồn tại."""
    cursor.execute(
        _SQL_CAP_NHAT_TRONG_SO,
        (trong_so, dang_kich_hoat is not None, dang_kich_hoat, khoa_tieu_chi),
    )
    if cursor.rowcount > 0:
        return int(cursor.rowcount)

    ten_tieu_chi, mo_ta = _tra_cuu_mo_ta_tieu_chi(khoa_tieu_chi)
    trang_thai_kich_hoat = True if dang_kich_hoat is None else bool(dang_kich_hoat)
    cursor.execute(
        _SQL_THEM_TRONG_SO,
        (khoa_tieu_chi, ten_tieu_chi, trong_so, mo_ta, trang_thai_kich_hoat),
    )
    return int(cursor.rowcount) if cursor.rowcount > 0 else 1


def lay_tat_ca_cau_hinh(active_only: bool = False) -> list[dict[str, Any]]:
    """Lấy danh sách cấu hình trọng số chấm điểm."""
    query_kich_hoat = """
        SELECT id, metric_key, metric_name, weight, description, is_active, updated_at
        FROM scoring_config
        WHERE is_active = 1
        ORDER BY id ASC
    """
    query_tat_ca = """
        SELECT id, metric_key, metric_name, weight, description, is_active, updated_at
        FROM scoring_config
        ORDER BY id ASC
    """
    return truy_van_nhieu_dong(query_kich_hoat if active_only else query_tat_ca)


def cap_nhat_mot_trong_so(
    metric_key: str,
    weight: float,
    is_active: Optional[bool] = None,
) -> bool:
    """Cập nhật (hoặc chèn mới) trọng số và trạng thái cho một tiêu chí chấm điểm."""
    khoa_sach = str(metric_key).strip()
    if not khoa_sach:
        raise ValueError("metric_key không được để trống")
    _kiem_tra_gia_tri_trong_so(weight)

    with lay_ket_noi_mysql() as conn:
        cursor = conn.cursor()
        try:
            so_dong_anh_huong = _luu_mot_cau_hinh(cursor, khoa_sach, weight, is_active)
            conn.commit()
            return so_dong_anh_huong > 0
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()


def cap_nhat_nhieu_trong_so(weights: dict[str, float]) -> int:
    """Cập nhật (hoặc chèn mới) hàng loạt trọng số cho nhiều tiêu chí trong cùng transaction."""
    if not weights:
        return 0

    danh_sach_hop_le: list[tuple[str, float]] = []
    for khoa, gia_tri in weights.items():
        khoa_sach = str(khoa).strip()
        if not khoa_sach:
            raise ValueError("metric_key không được để trống")
        _kiem_tra_gia_tri_trong_so(gia_tri)
        danh_sach_hop_le.append((khoa_sach, gia_tri))

    tong_dong_anh_huong = 0
    with lay_ket_noi_mysql() as conn:
        cursor = conn.cursor()
        try:
            for khoa_sach, gia_tri in danh_sach_hop_le:
                tong_dong_anh_huong += _luu_mot_cau_hinh(cursor, khoa_sach, gia_tri)
            conn.commit()
            return tong_dong_anh_huong
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()


def cap_nhat_trong_so(
    metric_key: str,
    weight: float,
    is_active: Optional[bool] = None,
) -> bool:
    """Bí danh cho update_weight để hỗ trợ các tầng nghiệp vụ."""
    return cap_nhat_mot_trong_so(metric_key, weight, is_active)
