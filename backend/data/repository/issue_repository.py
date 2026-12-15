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

_SQL_THEM_LOI = """
    INSERT INTO issues (
        session_id, tool, rule_code, severity, category,
        file_path, line_number, column_number, message,
        code_snippet, remediation, status, note,
        ai_analysis, ai_triage, ai_patch
    )
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
"""

_SQL_LAY_THEO_PHIEN = """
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

_SQL_LAY_THEO_ID = """
    SELECT id, session_id, tool, rule_code, severity, category,
           file_path, line_number, column_number, message,
           code_snippet, remediation, status, note,
           ai_analysis, ai_triage, ai_patch, created_at, updated_at
    FROM issues
    WHERE id = %s
"""


def tao_loi_moi(session_id: int, **fields: Any) -> int:
    """Thêm một lỗi thủ công hoặc đơn lẻ vào bảng issues và trả về ID."""
    muc_do = str(fields.get("severity", "medium")).lower()
    if muc_do not in VALID_ISSUE_SEVERITIES:
        raise ValueError(f"Mức độ lỗi không hợp lệ: {muc_do}")

    trang_thai_tho = str(fields.get("status", "open")).lower()
    trang_thai_sach = "ignored" if trang_thai_tho == "false_positive" else trang_thai_tho
    if trang_thai_sach not in VALID_ISSUE_STATUSES:
        raise ValueError(f"Trạng thái lỗi không hợp lệ: {trang_thai_tho}")

    so_dong = fields.get("line_number")
    if so_dong is None and "line" in fields:
        so_dong = fields["line"]

    tham_so = (
        session_id,
        str(fields.get("tool", "manual")),
        fields.get("rule_code"),
        muc_do,
        str(fields.get("category", "quality")),
        str(fields.get("file_path") or fields.get("file") or "."),
        so_dong,
        fields.get("column_number"),
        str(fields.get("message", "")),
        fields.get("code_snippet"),
        fields.get("remediation"),
        trang_thai_sach,
        fields.get("note"),
        fields.get("ai_analysis"),
        fields.get("ai_triage"),
        fields.get("ai_patch"),
    )
    return thuc_thi_them_moi(_SQL_THEM_LOI, tham_so)


def them_nhieu_loi(session_id: int, issues: list[dict[str, Any]]) -> int:
    """Thêm hàng loạt lỗi phát hiện được trong một phiên quét và trả về số bản ghi đã chèn."""
    if not issues:
        return 0

    cac_dong: list[tuple[Any, ...]] = []
    for muc in issues:
        muc_do = muc.get("severity", "medium")
        if muc_do not in VALID_ISSUE_SEVERITIES:
            raise ValueError(f"Mức độ lỗi không hợp lệ: {muc_do}")

        trang_thai = muc.get("status", "open")
        if trang_thai not in VALID_ISSUE_STATUSES:
            raise ValueError(f"Trạng thái lỗi không hợp lệ: {trang_thai}")

        cac_dong.append((
            session_id,
            muc["tool"],
            muc.get("rule_code"),
            muc_do,
            muc.get("category", "quality"),
            muc["file_path"],
            muc.get("line_number"),
            muc.get("column_number"),
            muc["message"],
            muc.get("code_snippet"),
            muc.get("remediation"),
            trang_thai,
            muc.get("note"),
            muc.get("ai_analysis"),
            muc.get("ai_triage"),
            muc.get("ai_patch"),
        ))

    return thuc_thi_hang_loat(_SQL_THEM_LOI, cac_dong)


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

    tham_so = (session_id, status, status, severity, severity, tool, tool)
    return truy_van_nhieu_dong(_SQL_LAY_THEO_PHIEN, tham_so)


def lay_loi_theo_id(issue_id: int) -> Optional[dict[str, Any]]:
    """Lấy thông tin chi tiết một lỗi theo ID."""
    return truy_van_mot_dong(_SQL_LAY_THEO_ID, (issue_id,))


def cap_nhat_trang_thai_loi(
    issue_id: int,
    status: str,
    note: Optional[str] = None,
) -> bool:
    """Cập nhật trạng thái xử lý của lỗi (open, in_progress, fixed, ignored) và ghi chú."""
    trang_thai_anh_xa = "ignored" if status.lower() == "false_positive" else status.lower()
    if trang_thai_anh_xa not in VALID_ISSUE_STATUSES:
        raise ValueError(f"Trạng thái lỗi không hợp lệ: {status}")

    if note is not None:
        query = "UPDATE issues SET status = %s, note = %s WHERE id = %s"
        return thuc_thi_cap_nhat(query, (trang_thai_anh_xa, note, issue_id)) > 0

    return thuc_thi_cap_nhat(
        "UPDATE issues SET status = %s WHERE id = %s",
        (trang_thai_anh_xa, issue_id),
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
    query = """
        UPDATE issues
        SET ai_analysis = %s, ai_triage = %s, ai_patch = %s
        WHERE id = %s
    """
    return thuc_thi_cap_nhat(query, (ai_analysis, ai_triage, ai_patch, issue_id)) > 0


# Bí danh tương thích
bulk_create_issues = them_nhieu_loi
