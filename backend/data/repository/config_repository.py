"""Repository xử lý các thao tác dữ liệu cho bảng scoring_config."""

from typing import Any, Optional

from backend.data.database.connection import lay_ket_noi_mysql
from backend.data.database.migrations import CANONICAL_CONFIG_MAP

from .base_repository import truy_van_nhieu_dong

_UPDATE_WEIGHT_SQL = """
    UPDATE scoring_config
    SET weight = %s,
        is_active = CASE WHEN %s THEN %s ELSE is_active END
    WHERE metric_key = %s
"""

_INSERT_WEIGHT_SQL = """
    INSERT INTO scoring_config (metric_key, metric_name, weight, description, is_active)
    VALUES (%s, %s, %s, %s, %s)
"""


def _kiem_tra_gia_tri_trong_so(weight: float) -> None:
    """Kiểm tra trọng số nằm trong khoảng hợp lệ [0, 100]."""
    if weight < 0 or weight > 100:
        raise ValueError(f"Trọng số phải nằm trong khoảng 0 đến 100 (nhận được: {weight})")


def _tra_cuu_mo_ta_tieu_chi(metric_key: str) -> tuple[str, str]:
    """Lấy tên hiển thị và mô tả chuẩn cho tiêu chí chấm điểm."""
    if metric_key in CANONICAL_CONFIG_MAP:
        name, _, desc = CANONICAL_CONFIG_MAP[metric_key]
        return name, desc
    return metric_key.replace("_", " ").title(), f"Trọng số đánh giá tiêu chí {metric_key}"


def _luu_mot_cau_hinh(
    cursor: Any,
    metric_key: str,
    weight: float,
    is_active: Optional[bool] = None,
) -> int:
    """Cập nhật bản ghi trọng số hoặc tự động chèn mới nếu tiêu chí chưa tồn tại."""
    cursor.execute(
        _UPDATE_WEIGHT_SQL,
        (weight, is_active is not None, is_active, metric_key),
    )
    if cursor.rowcount > 0:
        return int(cursor.rowcount)

    metric_name, description = _tra_cuu_mo_ta_tieu_chi(metric_key)
    active_val = True if is_active is None else bool(is_active)
    cursor.execute(
        _INSERT_WEIGHT_SQL,
        (metric_key, metric_name, weight, description, active_val),
    )
    return int(cursor.rowcount) if cursor.rowcount > 0 else 1


def lay_tat_ca_cau_hinh(active_only: bool = False) -> list[dict[str, Any]]:
    """Lấy danh sách cấu hình trọng số chấm điểm."""
    sql_active = """
        SELECT id, metric_key, metric_name, weight, description, is_active, updated_at
        FROM scoring_config
        WHERE is_active = 1
        ORDER BY id ASC
    """
    sql_all = """
        SELECT id, metric_key, metric_name, weight, description, is_active, updated_at
        FROM scoring_config
        ORDER BY id ASC
    """
    return truy_van_nhieu_dong(sql_active if active_only else sql_all)


def cap_nhat_mot_trong_so(
    metric_key: str,
    weight: float,
    is_active: Optional[bool] = None,
) -> bool:
    """Cập nhật (hoặc chèn mới) trọng số và trạng thái cho một tiêu chí chấm điểm."""
    clean_key = str(metric_key).strip()
    if not clean_key:
        raise ValueError("metric_key không được để trống")
    _kiem_tra_gia_tri_trong_so(weight)

    with lay_ket_noi_mysql() as conn:
        cursor = conn.cursor()
        try:
            affected = _luu_mot_cau_hinh(cursor, clean_key, weight, is_active)
            conn.commit()
            return affected > 0
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()


def cap_nhat_nhieu_trong_so(weights: dict[str, float]) -> int:
    """Cập nhật (hoặc chèn mới) hàng loạt trọng số cho nhiều tiêu chí trong cùng transaction."""
    if not weights:
        return 0

    cleaned: list[tuple[str, float]] = []
    for key, value in weights.items():
        clean_key = str(key).strip()
        if not clean_key:
            raise ValueError("metric_key không được để trống")
        _kiem_tra_gia_tri_trong_so(value)
        cleaned.append((clean_key, value))

    total_affected = 0
    with lay_ket_noi_mysql() as conn:
        cursor = conn.cursor()
        try:
            for clean_key, value in cleaned:
                total_affected += _luu_mot_cau_hinh(cursor, clean_key, value)
            conn.commit()
            return total_affected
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
