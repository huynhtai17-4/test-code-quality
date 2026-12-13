"""Repository xử lý các thao tác dữ liệu cho bảng analysis_sessions."""

from typing import Any, Optional

from .base_repository import thuc_thi_them_moi, thuc_thi_cap_nhat, truy_van_nhieu_dong

VALID_SESSION_STATUSES = frozenset({"pending", "running", "completed", "failed"})
_ALLOWED_METRIC_FIELDS = frozenset({
    "total_files",
    "total_loc",
    "total_issues",
    "maintainability_index",
    "cyclomatic_complexity",
    "pylint_score",
    "security_issues_count",
    "summary",
})


def tao_phien_quet(
    project_id: int,
    total_score: Optional[float] = None,
    grade: Optional[str] = None,
    summary: Optional[str] = None,
    status: Optional[str] = None,
) -> int:
    """Tạo phiên quét mã nguồn mới cho dự án và trả về session ID."""
    resolved_status = status or ("completed" if total_score is not None else "pending")
    if resolved_status not in VALID_SESSION_STATUSES:
        raise ValueError(f"Trạng thái phiên quét không hợp lệ: {resolved_status}")

    sql = """
        INSERT INTO analysis_sessions (
            project_id, status, total_score, grade, summary, completed_at
        )
        VALUES (
            %s, %s, %s, %s, %s,
            CASE WHEN %s IN ('completed', 'failed') THEN CURRENT_TIMESTAMP ELSE NULL END
        )
    """
    params = (
        project_id,
        resolved_status,
        total_score,
        grade,
        summary,
        resolved_status,
    )
    return thuc_thi_them_moi(sql, params)


def cap_nhat_ket_qua_phien(
    session_id: int,
    total_score: Optional[float] = None,
    grade: Optional[str] = None,
    status: str = "completed",
    metrics: Optional[dict[str, Any]] = None,
) -> bool:
    """Cập nhật điểm tổng kết, xếp loại, trạng thái và các chỉ số phân tích của phiên quét."""
    if status not in VALID_SESSION_STATUSES:
        raise ValueError(f"Trạng thái phiên quét không hợp lệ: {status}")

    metric_data = metrics or {}
    invalid_keys = set(metric_data.keys()) - _ALLOWED_METRIC_FIELDS
    if invalid_keys:
        raise ValueError(f"Chỉ số không hợp lệ: {', '.join(sorted(invalid_keys))}")

    sql = """
        UPDATE analysis_sessions
        SET status = %s,
            total_score = CASE WHEN %s THEN %s ELSE total_score END,
            grade = CASE WHEN %s THEN %s ELSE grade END,
            total_files = CASE WHEN %s THEN %s ELSE total_files END,
            total_loc = CASE WHEN %s THEN %s ELSE total_loc END,
            total_issues = CASE WHEN %s THEN %s ELSE total_issues END,
            maintainability_index = CASE WHEN %s THEN %s ELSE maintainability_index END,
            cyclomatic_complexity = CASE WHEN %s THEN %s ELSE cyclomatic_complexity END,
            pylint_score = CASE WHEN %s THEN %s ELSE pylint_score END,
            security_issues_count = CASE WHEN %s THEN %s ELSE security_issues_count END,
            summary = CASE WHEN %s THEN %s ELSE summary END,
            completed_at = CASE WHEN %s IN ('completed', 'failed') THEN CURRENT_TIMESTAMP ELSE completed_at END
        WHERE id = %s
    """
    params = (
        status,
        total_score is not None,
        total_score,
        grade is not None,
        grade,
        "total_files" in metric_data,
        metric_data.get("total_files"),
        "total_loc" in metric_data,
        metric_data.get("total_loc"),
        "total_issues" in metric_data,
        metric_data.get("total_issues"),
        "maintainability_index" in metric_data,
        metric_data.get("maintainability_index"),
        "cyclomatic_complexity" in metric_data,
        metric_data.get("cyclomatic_complexity"),
        "pylint_score" in metric_data,
        metric_data.get("pylint_score"),
        "security_issues_count" in metric_data,
        metric_data.get("security_issues_count"),
        "summary" in metric_data,
        metric_data.get("summary"),
        status,
        session_id,
    )
    return thuc_thi_cap_nhat(sql, params) > 0


def lay_lich_su_phien_theo_du_an(project_id: int, limit: int = 50) -> list[dict[str, Any]]:
    """Truy vấn lịch sử các phiên quét của một dự án theo thứ tự mới nhất."""
    sql = """
        SELECT id, project_id, status, total_files, total_loc, total_issues,
               maintainability_index, cyclomatic_complexity, pylint_score,
               security_issues_count, total_score, grade, summary,
               started_at, completed_at
        FROM analysis_sessions
        WHERE project_id = %s
        ORDER BY started_at DESC, id DESC
        LIMIT %s
    """
    return truy_van_nhieu_dong(sql, (project_id, limit))


def xoa_phien_quet(session_id: int) -> bool:
    """Xóa một phiên quét theo ID."""
    return thuc_thi_cap_nhat("DELETE FROM analysis_sessions WHERE id = %s", (session_id,)) > 0
