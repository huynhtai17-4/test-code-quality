"""Handler xử lý các yêu cầu CRUD cho danh sách lỗi (issues) và hỗ trợ AI."""

from typing import Any

from backend.data.repository import issue_repository
from backend.handlers._base import phan_hoi_loi, doc_so_nguyen_duong, phan_hoi_thanh_cong
from backend.services.ai_service import kiem_tra_trang_thai_ai, giai_thich_mot_loi_bang_ai

VALID_STATUSES = frozenset({"open", "in_progress", "fixed", "false_positive", "ignored"})
VALID_SEVERITIES = frozenset({"info", "low", "medium", "high", "critical"})


def xu_ly_danh_sach_loi(data: dict[str, Any]) -> dict[str, Any]:
    """Lấy danh sách lỗi thuộc một phiên quét cụ thể.

    Hỗ trợ lọc tùy chọn theo: status, severity, tool.
    """
    try:
        session_id = doc_so_nguyen_duong(data.get("session_id"), "session_id")
        status = data.get("status")
        severity = data.get("severity")
        tool = data.get("tool")

        if status and str(status).lower() not in VALID_STATUSES:
            return phan_hoi_loi(f"Trạng thái lọc không hợp lệ: {status}")
        if severity and str(severity).lower() not in VALID_SEVERITIES:
            return phan_hoi_loi(f"Mức độ lỗi lọc không hợp lệ: {severity}")

        mapped_status = "ignored" if status and str(status).lower() == "false_positive" else status

        issues = issue_repository.lay_danh_sach_loi_theo_phien(
            session_id=session_id,
            status=mapped_status,
            severity=severity,
            tool=tool,
        )
        return phan_hoi_thanh_cong(issues)
    except Exception as exc:  # pylint: disable=broad-exception-caught
        return phan_hoi_loi(f"Lỗi khi lấy danh sách lỗi: {exc}")


def xu_ly_cap_nhat_trang_thai_loi(data: dict[str, Any]) -> dict[str, Any]:
    """Cập nhật trạng thái xử lý lỗi (open, in_progress, fixed, false_positive, ignored) và ghi chú."""
    try:
        issue_id = doc_so_nguyen_duong(data.get("issue_id"), "issue_id")

        raw_status = str(data.get("status", "")).strip().lower()
        if not raw_status:
            return phan_hoi_loi("Thiếu trường bắt buộc: 'status'")
        if raw_status not in VALID_STATUSES:
            valid_list = ", ".join(sorted(VALID_STATUSES))
            return phan_hoi_loi(f"Trạng thái không hợp lệ. Phải thuộc: {valid_list}")

        note = data.get("note")
        updated = issue_repository.cap_nhat_trang_thai_loi(
            issue_id=issue_id,
            status=raw_status,
            note=note,
        )
        return phan_hoi_thanh_cong({"updated": updated})
    except Exception as exc:  # pylint: disable=broad-exception-caught
        return phan_hoi_loi(f"Lỗi khi cập nhật trạng thái lỗi: {exc}")


def xu_ly_xoa_loi(data: dict[str, Any]) -> dict[str, Any]:
    """Xóa một lỗi theo issue_id."""
    try:
        issue_id = doc_so_nguyen_duong(data.get("issue_id"), "issue_id")
        deleted = issue_repository.xoa_loi(issue_id)
        return phan_hoi_thanh_cong({"deleted": deleted})
    except Exception as exc:  # pylint: disable=broad-exception-caught
        return phan_hoi_loi(f"Lỗi khi xóa lỗi: {exc}")


def xu_ly_them_loi(data: dict[str, Any]) -> dict[str, Any]:
    """Thêm lỗi thủ công từ người dùng vào phiên quét.

    Yêu cầu: session_id, file (hoặc file_path), message.
    Tùy chọn: line, severity (mặc định 'medium'), note, category, code_snippet, remediation.
    """
    try:
        session_id = doc_so_nguyen_duong(data.get("session_id"), "session_id")

        file_path = str(data.get("file_path") or data.get("file") or "").strip()
        if not file_path:
            return phan_hoi_loi("Đường dẫn file (file / file_path) không được để trống")

        message = str(data.get("message", "")).strip()
        if not message:
            return phan_hoi_loi("Nội dung thông báo (message) không được để trống")

        raw_severity = str(data.get("severity") or "medium").strip().lower()
        if raw_severity not in VALID_SEVERITIES:
            valid_sevs = ", ".join(sorted(VALID_SEVERITIES))
            return phan_hoi_loi(f"Mức độ lỗi không hợp lệ. Phải thuộc: {valid_sevs}")

        raw_line = data.get("line_number")
        if raw_line is None:
            raw_line = data.get("line")
        try:
            line_no = int(raw_line) if raw_line is not None else None
        except (ValueError, TypeError):
            line_no = None

        new_issue_id = issue_repository.tao_loi_moi(
            session_id=session_id,
            file_path=file_path,
            message=message,
            severity=raw_severity,
            tool="manual",
            category=str(data.get("category") or "quality").strip(),
            line_number=line_no,
            note=data.get("note"),
            code_snippet=data.get("code_snippet"),
            remediation=data.get("remediation"),
        )
        return phan_hoi_thanh_cong({"issue_id": new_issue_id})
    except Exception as exc:  # pylint: disable=broad-exception-caught
        return phan_hoi_loi(f"Lỗi khi tạo lỗi thủ công: {exc}")


def xu_ly_giai_thich_loi_ai(data: dict[str, Any]) -> dict[str, Any]:
    """Phân tích giải thích và đề xuất sửa lỗi bằng AI cho một issue cụ thể."""
    try:
        issue_id = doc_so_nguyen_duong(data.get("issue_id"), "issue_id")
        issue = issue_repository.lay_loi_theo_id(issue_id)
        if not issue:
            return phan_hoi_loi(f"Không tìm thấy lỗi với ID #{issue_id}")

        ai_result = giai_thich_mot_loi_bang_ai(issue)
        ai_analysis = ai_result.get("ai_analysis", "")
        ai_triage = ai_result.get("ai_triage", "confirmed_risk")
        ai_patch = ai_result.get("ai_patch", "")

        issue_repository.cap_nhat_ket_qua_ai_cho_loi(issue_id, ai_analysis, ai_triage, ai_patch)
        issue["ai_analysis"] = ai_analysis
        issue["ai_triage"] = ai_triage
        issue["ai_patch"] = ai_patch

        return phan_hoi_thanh_cong(issue)
    except Exception as exc:  # pylint: disable=broad-exception-caught
        return phan_hoi_loi(f"Lỗi khi giải thích lỗi bằng AI: {exc}")


def xu_ly_kiem_tra_ai(data: dict[str, Any]) -> dict[str, Any]:
    """Kiểm tra tình trạng hoạt động của máy chủ DeepSeek AI Proxy."""
    try:
        endpoint = data.get("endpoint")
        res = kiem_tra_trang_thai_ai(endpoint)
        return phan_hoi_thanh_cong(res)
    except Exception as exc:  # pylint: disable=broad-exception-caught
        return phan_hoi_loi(f"Lỗi kiểm tra máy chủ AI: {exc}")
