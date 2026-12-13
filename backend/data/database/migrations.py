"""Module quản lý di trú (migrations) lược đồ CSDL cho MySQL.

Đảm bảo các bảng hiện hữu luôn có đầy đủ cột cần thiết (code_snippet, remediation,
ai_analysis, ai_triage, ai_patch) và chuẩn hóa 6 tiêu chí chấm điểm chuẩn (tổng = 1.00).
"""

from __future__ import annotations

import importlib
import logging
from typing import Any

logger = logging.getLogger(__name__)

CANONICAL_SCORING_CONFIGS: tuple[tuple[str, str, float, str], ...] = (
    (
        "complexity",
        "Độ phức tạp & Bảo trì",
        0.20,
        "Chỉ số độ phức tạp vòng lặp và khả năng bảo trì mã nguồn từ Radon",
    ),
    (
        "security",
        "An ninh & Bảo mật",
        0.20,
        "Điểm an toàn mã nguồn Python và phát hiện lỗ hổng từ Bandit",
    ),
    (
        "pylint",
        "Chất lượng mã (Pylint)",
        0.15,
        "Điểm chuẩn mã nguồn và phát hiện lỗi tĩnh từ Pylint",
    ),
    (
        "health",
        "Sức khỏe dự án",
        0.15,
        "Đánh giá cấu trúc, tài liệu, kiểm thử và cấu hình dự án",
    ),
    (
        "dependency",
        "Thư viện phụ thuộc",
        0.15,
        "Kiểm tra lỗ hổng CVE thư viện phụ thuộc từ pip-audit",
    ),
    (
        "malware",
        "Phát hiện mã độc & AST",
        0.15,
        "Phát hiện mã độc tĩnh, reverse shell và quét độ hỗn loạn secret qua AST",
    ),
)

CANONICAL_CONFIG_MAP: dict[str, tuple[str, float, str]] = {
    key: (name, weight, desc) for key, name, weight, desc in CANONICAL_SCORING_CONFIGS
}
CANONICAL_KEYS: tuple[str, ...] = tuple(item[0] for item in CANONICAL_SCORING_CONFIGS)

LEGACY_KEY_MAP: dict[str, str] = {
    "radon_mi": "complexity",
    "radon_cc": "complexity",
    "maintainability": "complexity",
    "bandit": "security",
    "code_style": "pylint",
    "project_health": "health",
    "pip_audit": "dependency",
    "pip-audit": "dependency",
    "malware_ast": "malware",
}

_ISSUE_COLUMN_DDL_MYSQL: dict[str, str] = {
    "code_snippet": "ALTER TABLE issues ADD COLUMN code_snippet TEXT NULL;",
    "remediation": "ALTER TABLE issues ADD COLUMN remediation TEXT NULL;",
    "ai_analysis": "ALTER TABLE issues ADD COLUMN ai_analysis TEXT NULL;",
    "ai_triage": "ALTER TABLE issues ADD COLUMN ai_triage VARCHAR(50) NULL;",
    "ai_patch": "ALTER TABLE issues ADD COLUMN ai_patch TEXT NULL;",
}

_DELETE_NON_CANONICAL_SQL = (
    "DELETE FROM scoring_config "
    "WHERE metric_key NOT IN ('complexity', 'security', 'pylint', 'health', 'dependency', 'malware')"
)

_UPDATE_CANONICAL_MYSQL = (
    "UPDATE scoring_config SET metric_name = %s, weight = %s, description = %s, is_active = 1 "
    "WHERE metric_key = %s"
)
_INSERT_CANONICAL_MYSQL = (
    "INSERT INTO scoring_config (metric_key, metric_name, weight, description, is_active) "
    "VALUES (%s, %s, %s, %s, 1)"
)


def _lay_danh_sach_cot_bang_issues(cursor: Any) -> set[str]:
    """Lấy tập tên cột hiện có của bảng issues trong MySQL."""
    cursor.execute("SHOW COLUMNS FROM issues;")
    return {str(row[0]) for row in cursor.fetchall()}


def _bo_sung_cot_thieu_bang_issues(cursor: Any) -> None:
    """Đảm bảo bảng issues có đủ các cột trích đoạn mã, hướng dẫn sửa và AI."""
    existing_cols = _lay_danh_sach_cot_bang_issues(cursor)
    if not existing_cols:
        return

    for col_name, alter_sql in _ISSUE_COLUMN_DDL_MYSQL.items():
        if col_name not in existing_cols:
            logger.info("Di trú bảng issues: bổ sung cột '%s'", col_name)
            cursor.execute(alter_sql)


def _chuan_hoa_trong_so_csdl(weights: dict[str, float]) -> dict[str, float]:
    """Chuẩn hóa bộ 6 trọng số về tổng bằng đúng 1.00."""
    total = sum(max(0.0, float(weights.get(k, 0.0))) for k in CANONICAL_KEYS)
    if total <= 0.0:
        return {key: default_w for key, _, default_w, _ in CANONICAL_SCORING_CONFIGS}

    normalized = {
        key: round(max(0.0, float(weights.get(key, 0.0))) / total, 2)
        for key in CANONICAL_KEYS
    }
    diff = round(1.00 - sum(normalized.values()), 2)
    if diff != 0.0:
        first_key = CANONICAL_KEYS[0]
        normalized[first_key] = round(max(0.0, normalized[first_key] + diff), 2)
    return normalized


def _cap_nhat_cau_hinh_chuan(
    cursor: Any,
    metric_key: str,
    weight: float,
) -> None:
    """Cập nhật hoặc chèn mới một tiêu chí chuẩn vào bảng scoring_config."""
    metric_name, default_weight, description = CANONICAL_CONFIG_MAP[metric_key]
    resolved_weight = default_weight if weight < 0 else weight

    cursor.execute(
        _UPDATE_CANONICAL_MYSQL,
        (metric_name, resolved_weight, description, metric_key),
    )
    if cursor.rowcount == 0:
        cursor.execute(
            _INSERT_CANONICAL_MYSQL,
            (metric_key, metric_name, resolved_weight, description),
        )


def _cap_nhat_bang_cau_hinh_diem(cursor: Any) -> None:
    """Đồng bộ hóa bảng scoring_config về đúng 6 tiêu chí chuẩn có tổng trọng số = 1.00."""
    cursor.execute("SELECT metric_key, weight FROM scoring_config;")
    rows = cursor.fetchall()
    existing: dict[str, float] = {str(row[0]).strip(): float(row[1]) for row in rows}

    has_legacy = any(key not in CANONICAL_CONFIG_MAP for key in existing)
    missing_keys = [key for key in CANONICAL_KEYS if key not in existing]
    canonical_sum = sum(existing[key] for key in CANONICAL_KEYS if key in existing)
    needs_normalize = bool(existing) and abs(canonical_sum - 1.00) > 0.02

    if not existing:
        logger.info("Khởi tạo 6 tiêu chí chấm điểm chuẩn trong scoring_config.")
        for key, _, default_w, _ in CANONICAL_SCORING_CONFIGS:
            _cap_nhat_cau_hinh_chuan(cursor, key, default_w)
        return

    if not has_legacy and not missing_keys and not needs_normalize:
        return

    logger.info(
        "Di trú scoring_config (legacy=%s, missing=%s, sum=%.2f).",
        has_legacy,
        missing_keys,
        canonical_sum,
    )
    if has_legacy:
        cursor.execute(_DELETE_NON_CANONICAL_SQL)
        target_weights = {key: default_w for key, _, default_w, _ in CANONICAL_SCORING_CONFIGS}
    else:
        raw_weights = {
            key: existing.get(key, CANONICAL_CONFIG_MAP[key][1])
            for key in CANONICAL_KEYS
        }
        target_weights = _chuan_hoa_trong_so_csdl(raw_weights)

    for key in CANONICAL_KEYS:
        _cap_nhat_cau_hinh_chuan(cursor, key, target_weights[key])


def chay_cap_nhat_csdl(conn: Any = None) -> None:
    """Thực thi an toàn toàn bộ bước di trú lược đồ MySQL (idempotent).

    Có thể truyền kết nối MySQL sẵn có hoặc gọi không tham số
    để tự động mở kết nối từ connection.get_connection().
    """
    if conn is not None:
        cursor = conn.cursor()
        try:
            _bo_sung_cot_thieu_bang_issues(cursor)
            _cap_nhat_bang_cau_hinh_diem(cursor)
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()
        return

    # Nạp động connection để tránh vòng lặp import giữa database.connection và migrations
    conn_module = importlib.import_module("backend.data.database.connection")
    with conn_module.lay_ket_noi_mysql() as active_conn:
        chay_cap_nhat_csdl(conn=active_conn)
