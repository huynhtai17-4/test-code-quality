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
        ma_phien = doc_so_nguyen_duong(data.get("session_id"), "session_id")
        trang_thai = data.get("status")
        muc_do = data.get("severity")
        cong_cu = data.get("tool")

        if trang_thai and str(trang_thai).lower() not in VALID_STATUSES:
            return phan_hoi_loi(f"Trạng thái lọc không hợp lệ: {trang_thai}")
        if muc_do and str(muc_do).lower() not in VALID_SEVERITIES:
            return phan_hoi_loi(f"Mức độ lỗi lọc không hợp lệ: {muc_do}")

        trang_thai_anh_xa = (
            "ignored" if trang_thai and str(trang_thai).lower() == "false_positive" else trang_thai
        )

        danh_sach_loi = issue_repository.lay_danh_sach_loi_theo_phien(
            session_id=ma_phien,
            status=trang_thai_anh_xa,
            severity=muc_do,
            tool=cong_cu,
        )
        return phan_hoi_thanh_cong(danh_sach_loi)
    except Exception as loi:  # pylint: disable=broad-exception-caught
        return phan_hoi_loi(f"Lỗi khi lấy danh sách lỗi: {loi}")


def xu_ly_cap_nhat_trang_thai_loi(data: dict[str, Any]) -> dict[str, Any]:
    """Cập nhật trạng thái xử lý lỗi (open, in_progress, fixed, false_positive, ignored) và ghi chú."""
    try:
        ma_loi = doc_so_nguyen_duong(data.get("issue_id"), "issue_id")

        trang_thai_moi = str(data.get("status", "")).strip().lower()
        if not trang_thai_moi:
            return phan_hoi_loi("Thiếu trường bắt buộc: 'status'")
        if trang_thai_moi not in VALID_STATUSES:
            danh_sach_hop_le = ", ".join(sorted(VALID_STATUSES))
            return phan_hoi_loi(f"Trạng thái không hợp lệ. Phải thuộc: {danh_sach_hop_le}")

        ghi_chu = data.get("note")
        da_cap_nhat = issue_repository.cap_nhat_trang_thai_loi(
            issue_id=ma_loi,
            status=trang_thai_moi,
            note=ghi_chu,
        )
        return phan_hoi_thanh_cong({"updated": da_cap_nhat})
    except Exception as loi:  # pylint: disable=broad-exception-caught
        return phan_hoi_loi(f"Lỗi khi cập nhật trạng thái lỗi: {loi}")


def xu_ly_xoa_loi(data: dict[str, Any]) -> dict[str, Any]:
    """Xóa một lỗi theo issue_id."""
    try:
        ma_loi = doc_so_nguyen_duong(data.get("issue_id"), "issue_id")
        da_xoa = issue_repository.xoa_loi(ma_loi)
        return phan_hoi_thanh_cong({"deleted": da_xoa})
    except Exception as loi:  # pylint: disable=broad-exception-caught
        return phan_hoi_loi(f"Lỗi khi xóa lỗi: {loi}")


def xu_ly_them_loi(data: dict[str, Any]) -> dict[str, Any]:
    """Thêm lỗi thủ công từ người dùng vào phiên quét.

    Yêu cầu: session_id, file (hoặc file_path), message.
    Tùy chọn: line, severity (mặc định 'medium'), note, category, code_snippet, remediation.
    """
    try:
        ma_phien = doc_so_nguyen_duong(data.get("session_id"), "session_id")

        duong_dan_tep = str(data.get("file_path") or data.get("file") or "").strip()
        if not duong_dan_tep:
            return phan_hoi_loi("Đường dẫn file (file / file_path) không được để trống")

        thong_bao = str(data.get("message", "")).strip()
        if not thong_bao:
            return phan_hoi_loi("Nội dung thông báo (message) không được để trống")

        muc_do = str(data.get("severity") or "medium").strip().lower()
        if muc_do not in VALID_SEVERITIES:
            danh_sach_muc_do = ", ".join(sorted(VALID_SEVERITIES))
            return phan_hoi_loi(f"Mức độ lỗi không hợp lệ. Phải thuộc: {danh_sach_muc_do}")

        so_dong_tho = data.get("line_number")
        if so_dong_tho is None:
            so_dong_tho = data.get("line")
        try:
            so_dong = int(so_dong_tho) if so_dong_tho is not None else None
        except (ValueError, TypeError):
            so_dong = None

        ma_loi_moi = issue_repository.tao_loi_moi(
            session_id=ma_phien,
            file_path=duong_dan_tep,
            message=thong_bao,
            severity=muc_do,
            tool="manual",
            category=str(data.get("category") or "quality").strip(),
            line_number=so_dong,
            note=data.get("note"),
            code_snippet=data.get("code_snippet"),
            remediation=data.get("remediation"),
        )
        return phan_hoi_thanh_cong({"issue_id": ma_loi_moi})
    except Exception as loi:  # pylint: disable=broad-exception-caught
        return phan_hoi_loi(f"Lỗi khi tạo lỗi thủ công: {loi}")


def xu_ly_giai_thich_loi_ai(data: dict[str, Any]) -> dict[str, Any]:
    """Phân tích giải thích và đề xuất sửa lỗi bằng AI cho một issue cụ thể."""
    try:
        ma_loi = doc_so_nguyen_duong(data.get("issue_id"), "issue_id")
        su_co = issue_repository.lay_loi_theo_id(ma_loi)
        if not su_co:
            return phan_hoi_loi(f"Không tìm thấy lỗi với ID #{ma_loi}")

        ket_qua_ai = giai_thich_mot_loi_bang_ai(su_co)
        phan_tich_ai = ket_qua_ai.get("ai_analysis", "")
        phan_loai_ai = ket_qua_ai.get("ai_triage", "confirmed_risk")
        ban_va_ai = ket_qua_ai.get("ai_patch", "")

        issue_repository.cap_nhat_ket_qua_ai_cho_loi(ma_loi, phan_tich_ai, phan_loai_ai, ban_va_ai)
        su_co["ai_analysis"] = phan_tich_ai
        su_co["ai_triage"] = phan_loai_ai
        su_co["ai_patch"] = ban_va_ai

        return phan_hoi_thanh_cong(su_co)
    except Exception as loi:  # pylint: disable=broad-exception-caught
        return phan_hoi_loi(f"Lỗi khi giải thích lỗi bằng AI: {loi}")


def xu_ly_kiem_tra_ai(data: dict[str, Any]) -> dict[str, Any]:
    """Kiểm tra tình trạng hoạt động của máy chủ DeepSeek AI Proxy."""
    try:
        dia_chi_ai = data.get("endpoint")
        ket_qua = kiem_tra_trang_thai_ai(dia_chi_ai)
        return phan_hoi_thanh_cong(ket_qua)
    except Exception as loi:  # pylint: disable=broad-exception-caught
        return phan_hoi_loi(f"Lỗi kiểm tra máy chủ AI: {loi}")
