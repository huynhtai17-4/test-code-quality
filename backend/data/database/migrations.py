"""Module quản lý di trú (migrations) lược đồ CSDL cho MySQL.

Đảm bảo các bảng hiện hữu luôn có đầy đủ cột cần thiết (code_snippet, remediation,
ai_analysis, ai_triage, ai_patch) và chuẩn hóa 6 tiêu chí chấm điểm chuẩn (tổng = 1.00).
"""

from __future__ import annotations

import logging
from typing import Any

from backend.data.database.connection import lay_ket_noi_mysql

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
    khoa: (ten, trong_so, mo_ta) for khoa, ten, trong_so, mo_ta in CANONICAL_SCORING_CONFIGS
}
CANONICAL_KEYS: tuple[str, ...] = tuple(muc[0] for muc in CANONICAL_SCORING_CONFIGS)

_DDL_THEM_COT_ISSUES_MYSQL: dict[str, str] = {
    "code_snippet": "ALTER TABLE issues ADD COLUMN code_snippet MEDIUMTEXT NULL;",
    "remediation": "ALTER TABLE issues ADD COLUMN remediation MEDIUMTEXT NULL;",
    "ai_analysis": "ALTER TABLE issues ADD COLUMN ai_analysis MEDIUMTEXT NULL;",
    "ai_triage": "ALTER TABLE issues ADD COLUMN ai_triage VARCHAR(50) NULL;",
    "ai_patch": "ALTER TABLE issues ADD COLUMN ai_patch MEDIUMTEXT NULL;",
}

_DDL_NANG_CAP_KICH_THUOC_COT: tuple[tuple[str, str, str], ...] = (
    (
        "analysis_sessions",
        "summary",
        "ALTER TABLE analysis_sessions MODIFY COLUMN summary LONGTEXT NULL;",
    ),
    ("issues", "message", "ALTER TABLE issues MODIFY COLUMN message MEDIUMTEXT NOT NULL;"),
    ("issues", "code_snippet", "ALTER TABLE issues MODIFY COLUMN code_snippet MEDIUMTEXT NULL;"),
    ("issues", "remediation", "ALTER TABLE issues MODIFY COLUMN remediation MEDIUMTEXT NULL;"),
    ("issues", "ai_analysis", "ALTER TABLE issues MODIFY COLUMN ai_analysis MEDIUMTEXT NULL;"),
    ("issues", "ai_patch", "ALTER TABLE issues MODIFY COLUMN ai_patch MEDIUMTEXT NULL;"),
)

_SQL_XOA_CAU_HINH_CU = (
    "DELETE FROM scoring_config "
    "WHERE metric_key NOT IN ('complexity', 'security', 'pylint', 'health', 'dependency', 'malware')"
)

_SQL_CAP_NHAT_CHUAN_MYSQL = (
    "UPDATE scoring_config SET metric_name = %s, weight = %s, description = %s, is_active = 1 "
    "WHERE metric_key = %s"
)
_SQL_THEM_CHUAN_MYSQL = (
    "INSERT INTO scoring_config (metric_key, metric_name, weight, description, is_active) "
    "VALUES (%s, %s, %s, %s, 1)"
)


def _lay_danh_sach_cot_bang_issues(cursor: Any) -> set[str]:
    """Lấy tập tên cột hiện có của bảng issues trong MySQL."""
    cursor.execute("SHOW COLUMNS FROM issues;")
    return {str(dong[0]) for dong in cursor.fetchall()}


def _bo_sung_cot_thieu_bang_issues(cursor: Any) -> None:
    """Đảm bảo bảng issues có đủ các cột trích đoạn mã, hướng dẫn sửa và AI."""
    cac_cot_hien_co = _lay_danh_sach_cot_bang_issues(cursor)
    if not cac_cot_hien_co:
        return

    for ten_cot, cau_lenh_sua in _DDL_THEM_COT_ISSUES_MYSQL.items():
        if ten_cot not in cac_cot_hien_co:
            logger.info("Di trú bảng issues: bổ sung cột '%s'", ten_cot)
            cursor.execute(cau_lenh_sua)


def _chuan_hoa_trong_so_csdl(bang_trong_so: dict[str, float]) -> dict[str, float]:
    """Chuẩn hóa bộ 6 trọng số về tổng bằng đúng 1.00."""
    tong = sum(max(0.0, float(bang_trong_so.get(khoa, 0.0))) for khoa in CANONICAL_KEYS)
    if tong <= 0.0:
        return {
            khoa: trong_so_mac_dinh
            for khoa, _, trong_so_mac_dinh, _ in CANONICAL_SCORING_CONFIGS
        }

    da_chuan_hoa = {
        khoa: round(max(0.0, float(bang_trong_so.get(khoa, 0.0))) / tong, 2)
        for khoa in CANONICAL_KEYS
    }
    chenh_lech = round(1.00 - sum(da_chuan_hoa.values()), 2)
    if chenh_lech != 0.0:
        khoa_dau = CANONICAL_KEYS[0]
        da_chuan_hoa[khoa_dau] = round(max(0.0, da_chuan_hoa[khoa_dau] + chenh_lech), 2)
    return da_chuan_hoa


def _cap_nhat_cau_hinh_chuan(
    cursor: Any,
    khoa_tieu_chi: str,
    trong_so: float,
) -> None:
    """Cập nhật hoặc chèn mới một tiêu chí chuẩn vào bảng scoring_config."""
    ten_tieu_chi, trong_so_mac_dinh, mo_ta = CANONICAL_CONFIG_MAP[khoa_tieu_chi]
    trong_so_ap_dung = trong_so_mac_dinh if trong_so < 0 else trong_so

    cursor.execute(
        _SQL_CAP_NHAT_CHUAN_MYSQL,
        (ten_tieu_chi, trong_so_ap_dung, mo_ta, khoa_tieu_chi),
    )
    if cursor.rowcount == 0:
        cursor.execute(
            _SQL_THEM_CHUAN_MYSQL,
            (khoa_tieu_chi, ten_tieu_chi, trong_so_ap_dung, mo_ta),
        )


def _cap_nhat_bang_cau_hinh_diem(cursor: Any) -> None:
    """Đồng bộ hóa bảng scoring_config về đúng 6 tiêu chí chuẩn có tổng trọng số = 1.00."""
    cursor.execute("SELECT metric_key, weight FROM scoring_config;")
    cac_dong = cursor.fetchall()
    hien_co: dict[str, float] = {str(dong[0]).strip(): float(dong[1]) for dong in cac_dong}

    co_khoa_cu = any(khoa not in CANONICAL_CONFIG_MAP for khoa in hien_co)
    cac_khoa_thieu = [khoa for khoa in CANONICAL_KEYS if khoa not in hien_co]
    tong_chuan = sum(hien_co[khoa] for khoa in CANONICAL_KEYS if khoa in hien_co)
    can_chuan_hoa = bool(hien_co) and abs(tong_chuan - 1.00) > 0.02

    if not hien_co:
        logger.info("Khởi tạo 6 tiêu chí chấm điểm chuẩn trong scoring_config.")
        for khoa, _, trong_so_mac_dinh, _ in CANONICAL_SCORING_CONFIGS:
            _cap_nhat_cau_hinh_chuan(cursor, khoa, trong_so_mac_dinh)
        return

    if not co_khoa_cu and not cac_khoa_thieu and not can_chuan_hoa:
        return

    logger.info(
        "Di trú scoring_config (legacy=%s, missing=%s, sum=%.2f).",
        co_khoa_cu,
        cac_khoa_thieu,
        tong_chuan,
    )
    if co_khoa_cu:
        cursor.execute(_SQL_XOA_CAU_HINH_CU)
        trong_so_dich = {
            khoa: trong_so_mac_dinh
            for khoa, _, trong_so_mac_dinh, _ in CANONICAL_SCORING_CONFIGS
        }
    else:
        trong_so_tho = {
            khoa: hien_co.get(khoa, CANONICAL_CONFIG_MAP[khoa][1])
            for khoa in CANONICAL_KEYS
        }
        trong_so_dich = _chuan_hoa_trong_so_csdl(trong_so_tho)

    for khoa in CANONICAL_KEYS:
        _cap_nhat_cau_hinh_chuan(cursor, khoa, trong_so_dich[khoa])


def _nang_cap_kieu_cot_van_ban_dai(cursor: Any) -> None:
    """Nâng cấp các cột lưu chuỗi JSON/trích đoạn dài từ TEXT lên MEDIUMTEXT/LONGTEXT."""
    kieu_theo_bang: dict[str, dict[str, str]] = {}
    for bang in ("analysis_sessions", "issues"):
        cursor.execute(f"SHOW COLUMNS FROM {bang};")
        kieu_theo_bang[bang] = {str(dong[0]): str(dong[1]).lower() for dong in cursor.fetchall()}

    for bang, cot, cau_lenh_sua in _DDL_NANG_CAP_KICH_THUOC_COT:
        kieu_hien_tai = kieu_theo_bang.get(bang, {}).get(cot, "")
        if not kieu_hien_tai:
            continue
        kieu_muc_tieu = "longtext" if "LONGTEXT" in cau_lenh_sua else "mediumtext"
        if kieu_hien_tai != kieu_muc_tieu and not (
            kieu_muc_tieu == "mediumtext" and kieu_hien_tai == "longtext"
        ):
            logger.info("Di trú bảng %s: nâng cấp cột '%s' (%s -> %s)", bang, cot, kieu_hien_tai, kieu_muc_tieu)
            cursor.execute(cau_lenh_sua)


def chay_cap_nhat_csdl(conn: Any = None) -> None:
    """Thực thi an toàn toàn bộ bước di trú lược đồ MySQL (idempotent).

    Có thể truyền kết nối MySQL sẵn có hoặc gọi không tham số
    để tự động mở kết nối từ connection.lay_ket_noi_mysql().
    """
    if conn is not None:
        cursor = conn.cursor()
        try:
            _bo_sung_cot_thieu_bang_issues(cursor)
            _nang_cap_kieu_cot_van_ban_dai(cursor)
            _cap_nhat_bang_cau_hinh_diem(cursor)
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()
        return

    with lay_ket_noi_mysql() as active_conn:
        chay_cap_nhat_csdl(conn=active_conn)
