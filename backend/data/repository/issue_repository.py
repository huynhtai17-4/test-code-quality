"""Repository xử lý các thao tác dữ liệu cho bảng issues."""

from typing import Any, Optional

from .base_repository import (
    thuc_thi_cap_nhat,
    thuc_thi_hang_loat,
    thuc_thi_them_moi,
    truy_van_mot_dong,
    truy_van_nhieu_dong,
)

VALID_ISSUE_STATUSES = frozenset({"open", "in_progress", "fixed", "ignored"})
VALID_ISSUE_SEVERITIES = frozenset({"info", "low", "medium", "high", "critical"})

_INSERT_ISSUE_SQL = """
    INSERT INTO issues (
        session_id, tool, rule_code, severity, category,
        file_path, line_number, column_number, message,
        code_snippet, remediation, status, note,
        ai_analysis, ai_triage, ai_patch
    )
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
"""

_SELECT_BY_SESSION_SQL = """
    SELECT id, session_id, tool, rule_code, severity, category,
           file_path, line_number, column_number, message,
           code_snippet, remediation, status, note,
           ai_analysis, ai_triage, ai_patch, created_at, updated_at
    FROM issues
    WHERE session_id = %s
      AND (%s IS NULL OR status = %s)
      AND (%s IS NULL OR severity = %s)
      AND (%s IS NULL OR tool = %s)
    ORDER BY CASE severity
        WHEN 'critical' THEN 1
        WHEN 'high' THEN 2
        WHEN 'medium' THEN 3
        WHEN 'low' THEN 4
        WHEN 'info' THEN 5
        ELSE 6 END, id ASC
"""

_SELECT_BY_ID_SQL = """
    SELECT id, session_id, tool, rule_code, severity, category,
           file_path, line_number, column_number, message,
           code_snippet, remediation, status, note,
           ai_analysis, ai_triage, ai_patch, created_at, updated_at
    FROM issues
    WHERE id = %s
"""


def tao_loi_moi(session_id: int, **fields: Any) -> int:
    """Thêm một lỗi thủ công hoặc đơn lẻ vào bảng issues và trả về ID."""
    severity = str(fields.get("severity", "medium")).lower()
    if severity not in VALID_ISSUE_SEVERITIES:
        raise ValueError(f"Mức độ lỗi không hợp lệ: {severity}")

    raw_status = str(fields.get("status", "open")).lower()
    clean_status = "ignored" if raw_status == "false_positive" else raw_status
    if clean_status not in VALID_ISSUE_STATUSES:
        raise ValueError(f"Trạng thái lỗi không hợp lệ: {raw_status}")

    line_number = fields.get("line_number")
    if line_number is None and "line" in fields:
        line_number = fields["line"]

    params = (
        session_id,
        str(fields.get("tool", "manual")),
        fields.get("rule_code"),
        severity,
        str(fields.get("category", "quality")),
        str(fields.get("file_path") or fields.get("file") or "."),
        line_number,
        fields.get("column_number"),
        str(fields.get("message", "")),
        fields.get("code_snippet"),
        fields.get("remediation"),
        clean_status,
        fields.get("note"),
        fields.get("ai_analysis"),
        fields.get("ai_triage"),
        fields.get("ai_patch"),
    )
    return thuc_thi_them_moi(_INSERT_ISSUE_SQL, params)


def them_nhieu_loi(session_id: int, issues: list[dict[str, Any]]) -> int:
    """Thêm hàng loạt lỗi phát hiện được trong một phiên quét và trả về số bản ghi đã chèn."""
    if not issues:
        return 0

    rows: list[tuple[Any, ...]] = []
    for item in issues:
        severity = item.get("severity", "medium")
        if severity not in VALID_ISSUE_SEVERITIES:
            raise ValueError(f"Mức độ lỗi không hợp lệ: {severity}")

        status = item.get("status", "open")
        if status not in VALID_ISSUE_STATUSES:
            raise ValueError(f"Trạng thái lỗi không hợp lệ: {status}")

        rows.append((
            session_id,
            item["tool"],
            item.get("rule_code"),
            severity,
            item.get("category", "quality"),
            item["file_path"],
            item.get("line_number"),
            item.get("column_number"),
            item["message"],
            item.get("code_snippet"),
            item.get("remediation"),
            status,
            item.get("note"),
            item.get("ai_analysis"),
            item.get("ai_triage"),
            item.get("ai_patch"),
        ))

    return thuc_thi_hang_loat(_INSERT_ISSUE_SQL, rows)


def lay_danh_sach_loi_theo_phien(
    session_id: int,
    status: Optional[str] = None,
    severity: Optional[str] = None,
    tool: Optional[str] = None,
) -> list[dict[str, Any]]:
    """Lấy danh sách lỗi của một phiên quét, hỗ trợ lọc theo status, severity, tool."""
    if status is not None and status not in VALID_ISSUE_STATUSES:
        raise ValueError(f"Trạng thái lỗi không hợp lệ: {status}")
    if severity is not None and severity not in VALID_ISSUE_SEVERITIES:
        raise ValueError(f"Mức độ lỗi không hợp lệ: {severity}")

    params = (session_id, status, status, severity, severity, tool, tool)
    return truy_van_nhieu_dong(_SELECT_BY_SESSION_SQL, params)


def lay_loi_theo_id(issue_id: int) -> Optional[dict[str, Any]]:
    """Lấy thông tin chi tiết một lỗi theo ID."""
    return truy_van_mot_dong(_SELECT_BY_ID_SQL, (issue_id,))


def cap_nhat_trang_thai_loi(
    issue_id: int,
    status: str,
    note: Optional[str] = None,
) -> bool:
    """Cập nhật trạng thái xử lý của lỗi (open, in_progress, fixed, ignored) và ghi chú."""
    mapped_status = "ignored" if status.lower() == "false_positive" else status.lower()
    if mapped_status not in VALID_ISSUE_STATUSES:
        raise ValueError(f"Trạng thái lỗi không hợp lệ: {status}")

    if note is not None:
        sql = "UPDATE issues SET status = %s, note = %s WHERE id = %s"
        return thuc_thi_cap_nhat(sql, (mapped_status, note, issue_id)) > 0

    return thuc_thi_cap_nhat(
        "UPDATE issues SET status = %s WHERE id = %s",
        (mapped_status, issue_id),
    ) > 0


def xoa_loi(issue_id: int) -> bool:
    """Xóa một lỗi theo ID."""
    return thuc_thi_cap_nhat("DELETE FROM issues WHERE id = %s", (issue_id,)) > 0


def cap_nhat_ket_qua_ai_cho_loi(
    issue_id: int,
    ai_analysis: str,
    ai_triage: str,
    ai_patch: str,
) -> bool:
    """Cập nhật thông tin phân tích và đề xuất sửa lỗi từ AI cho một lỗi."""
    sql = """
        UPDATE issues
        SET ai_analysis = %s, ai_triage = %s, ai_patch = %s
        WHERE id = %s
    """
    return thuc_thi_cap_nhat(sql, (ai_analysis, ai_triage, ai_patch, issue_id)) > 0


# Bí danh tương thích
bulk_create_issues = them_nhieu_loi
