"""Repository xử lý các thao tác dữ liệu cho bảng scoring_config."""

from typing import Any, Optional

from backend.data.database.connection import get_connection
from backend.data.database.migrations import CANONICAL_CONFIG_MAP

from .base_repository import fetch_all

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


def _validate_weight(weight: float) -> None:
    """Kiểm tra trọng số nằm trong khoảng hợp lệ [0, 100]."""
    if weight < 0 or weight > 100:
        raise ValueError(f"Trọng số phải nằm trong khoảng 0 đến 100 (nhận được: {weight})")


def _resolve_metric_metadata(metric_key: str) -> tuple[str, str]:
    """Lấy tên hiển thị và mô tả chuẩn cho tiêu chí chấm điểm."""
    if metric_key in CANONICAL_CONFIG_MAP:
        name, _, desc = CANONICAL_CONFIG_MAP[metric_key]
        return name, desc
    return metric_key.replace("_", " ").title(), f"Trọng số đánh giá tiêu chí {metric_key}"


def _upsert_one(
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

    metric_name, description = _resolve_metric_metadata(metric_key)
    active_val = True if is_active is None else bool(is_active)
    cursor.execute(
        _INSERT_WEIGHT_SQL,
        (metric_key, metric_name, weight, description, active_val),
    )
    return int(cursor.rowcount) if cursor.rowcount > 0 else 1


def get_all_configs(active_only: bool = False) -> list[dict[str, Any]]:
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
    return fetch_all(sql_active if active_only else sql_all)


def update_weight(
    metric_key: str,
    weight: float,
    is_active: Optional[bool] = None,
) -> bool:
    """Cập nhật (hoặc chèn mới) trọng số và trạng thái cho một tiêu chí chấm điểm."""
    clean_key = str(metric_key).strip()
    if not clean_key:
        raise ValueError("metric_key không được để trống")
    _validate_weight(weight)

    with get_connection() as conn:
        cursor = conn.cursor()
        try:
            affected = _upsert_one(cursor, clean_key, weight, is_active)
            conn.commit()
            return affected > 0
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()


def update_weights_bulk(weights: dict[str, float]) -> int:
    """Cập nhật (hoặc chèn mới) hàng loạt trọng số cho nhiều tiêu chí trong cùng transaction."""
    if not weights:
        return 0

    cleaned: list[tuple[str, float]] = []
    for key, value in weights.items():
        clean_key = str(key).strip()
        if not clean_key:
            raise ValueError("metric_key không được để trống")
        _validate_weight(value)
        cleaned.append((clean_key, value))

    total_affected = 0
    with get_connection() as conn:
        cursor = conn.cursor()
        try:
            for clean_key, value in cleaned:
                total_affected += _upsert_one(cursor, clean_key, value)
            conn.commit()
            return total_affected
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()


def update_config(
    metric_key: str,
    weight: float,
    is_active: Optional[bool] = None,
) -> bool:
    """Bí danh cho update_weight để hỗ trợ các tầng nghiệp vụ."""
    return update_weight(metric_key, weight, is_active)
