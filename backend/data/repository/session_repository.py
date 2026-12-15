"""Repository xử lý các thao tác dữ liệu cho bảng analysis_sessions."""

from typing import Any, Optional

from .base_repository import thuc_thi_them_moi, thuc_thi_cap_nhat, truy_van_nhieu_dong

VALID_SESSION_STATUSES = frozenset({"pending", "running", "completed", "failed"})
_TRUONG_CHI_SO_HOP_LE = frozenset({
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
    trang_thai_ap_dung = status or ("completed" if total_score is not None else "pending")
    if trang_thai_ap_dung not in VALID_SESSION_STATUSES:
        raise ValueError(f"Trạng thái phiên quét không hợp lệ: {trang_thai_ap_dung}")

    query = """
        INSERT INTO analysis_sessions (
            project_id, status, total_score, grade, summary, completed_at
        )
        VALUES (
            %s, %s, %s, %s, %s,
            CASE WHEN %s IN ('completed', 'failed') THEN CURRENT_TIMESTAMP ELSE NULL END
        )
    """
    tham_so = (
        project_id,
        trang_thai_ap_dung,
        total_score,
        grade,
        summary,
        trang_thai_ap_dung,
    )
    return thuc_thi_them_moi(query, tham_so)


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

    du_lieu_chi_so = metrics or {}
    khoa_khong_hop_le = set(du_lieu_chi_so.keys()) - _TRUONG_CHI_SO_HOP_LE
    if khoa_khong_hop_le:
        raise ValueError(f"Chỉ số không hợp lệ: {', '.join(sorted(khoa_khong_hop_le))}")

    query = """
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
    tham_so = (
        status,
        total_score is not None,
        total_score,
        grade is not None,
        grade,
        "total_files" in du_lieu_chi_so,
        du_lieu_chi_so.get("total_files"),
        "total_loc" in du_lieu_chi_so,
        du_lieu_chi_so.get("total_loc"),
        "total_issues" in du_lieu_chi_so,
        du_lieu_chi_so.get("total_issues"),
        "maintainability_index" in du_lieu_chi_so,
        du_lieu_chi_so.get("maintainability_index"),
        "cyclomatic_complexity" in du_lieu_chi_so,
        du_lieu_chi_so.get("cyclomatic_complexity"),
        "pylint_score" in du_lieu_chi_so,
        du_lieu_chi_so.get("pylint_score"),
        "security_issues_count" in du_lieu_chi_so,
        du_lieu_chi_so.get("security_issues_count"),
        "summary" in du_lieu_chi_so,
        du_lieu_chi_so.get("summary"),
        status,
        session_id,
    )
    return thuc_thi_cap_nhat(query, tham_so) > 0


def lay_lich_su_phien_theo_du_an(project_id: int, limit: int = 50) -> list[dict[str, Any]]:
    """Truy vấn lịch sử các phiên quét của một dự án theo thứ tự mới nhất."""
    query = """
        SELECT id, project_id, status, total_files, total_loc, total_issues,
               maintainability_index, cyclomatic_complexity, pylint_score,
               security_issues_count, total_score, grade, summary,
               started_at, completed_at
        FROM analysis_sessions
        WHERE project_id = %s
        ORDER BY started_at DESC, id DESC
        LIMIT %s
    """
    return truy_van_nhieu_dong(query, (project_id, limit))


def xoa_phien_quet(session_id: int) -> bool:
    """Xóa một phiên quét theo ID."""
    return thuc_thi_cap_nhat("DELETE FROM analysis_sessions WHERE id = %s", (session_id,)) > 0
