"""Bộ quy tắc dự phòng (heuristics) và hàm tạo prompt chuẩn cho dịch vụ AI."""

from __future__ import annotations

import json
from typing import Any


def tao_prompt_tong_hop_phien(
    session_summary: dict[str, Any],
    issues: list[dict[str, Any]],
) -> str:
    """Đóng gói dữ liệu phân tích 2 lớp (Critical/High đầy đủ + Medium/Low tóm tắt)."""
    danh_sach_lop_1: list[dict[str, Any]] = []
    danh_sach_lop_2: list[dict[str, Any]] = []

    for chi_so, su_co in enumerate(issues):
        muc_do = str(su_co.get("severity", "medium")).lower()
        muc_co_ban: dict[str, Any] = {
            "index": chi_so,
            "tool": su_co.get("tool", ""),
            "severity": muc_do,
            "rule_code": su_co.get("rule_code") or su_co.get("test_id") or "",
            "file": su_co.get("file_path") or su_co.get("file") or "",
            "line": su_co.get("line_number") or su_co.get("line") or 0,
            "message": su_co.get("message", ""),
        }
        if muc_do in ("critical", "high"):
            muc_co_ban["code_snippet"] = su_co.get("code_snippet") or ""
            danh_sach_lop_1.append(muc_co_ban)
        else:
            danh_sach_lop_2.append(muc_co_ban)

    du_lieu_prompt = {
        "summary": session_summary,
        "critical_and_high_issues": danh_sach_lop_1,
        "medium_and_low_summary": danh_sach_lop_2,
    }
    return (
        "Bạn là chuyên gia thẩm định chất lượng mã nguồn và an toàn phần mềm Python.\n"
        "Hãy phân tích kết quả quét dưới đây và trả về DUY NHẤT một chuỗi JSON hợp lệ:\n"
        "{\n"
        '  "session_review": {\n'
        '    "overview": "Tóm tắt ngắn gọn chất lượng code và an ninh (tiếng Việt)",\n'
        '    "security_verdict": "Nhận định mức độ an toàn bảo mật (tiếng Việt)",\n'
        '    "priority_actions": ["Hành động 1", "Hành động 2", "Hành động 3"]\n'
        "  },\n"
        '  "issue_fixes": [\n'
        "    {\n"
        '      "index": 0,\n'
        '      "analysis": "Phân tích nguyên nhân và rủi ro thực tế (tiếng Việt)",\n'
        '      "triage": "confirmed_risk" hoặc "likely_false_positive",\n'
        '      "fixed_code": "Đoạn mã code sửa an toàn đề xuất"\n'
        "    }\n"
        "  ]\n"
        "}\n\n"
        f"DỮ LIỆU ĐẦU VÀO:\n{json.dumps(du_lieu_prompt, ensure_ascii=False, indent=2)}"
    )


def tao_prompt_mot_loi(issue: dict[str, Any]) -> str:
    """Tạo prompt chuyên sâu để AI giải thích và đề xuất bản vá cho một lỗi đơn lẻ."""
    return (
        "Phân tích chuyên sâu lỗi mã nguồn Python dưới đây và trả về DUY NHẤT một chuỗi JSON hợp lệ:\n"
        "{\n"
        '  "analysis": "Giải thích chi tiết nguyên nhân và nguy cơ an ninh (tiếng Việt)",\n'
        '  "triage": "confirmed_risk" hoặc "likely_false_positive",\n'
        '  "fixed_code": "Mã nguồn đã sửa chữa an toàn"\n'
        "}\n\n"
        f"Công cụ: {issue.get('tool', 'N/A')}\n"
        f"Mã lỗi: {issue.get('rule_code') or issue.get('test_id') or 'N/A'}\n"
        f"Mức độ: {issue.get('severity', 'N/A')}\n"
        f"Tệp: {issue.get('file_path', 'N/A')}:{issue.get('line_number', 'N/A')}\n"
        f"Thông điệp: {issue.get('message', '')}\n"
        f"Đoạn mã:\n{issue.get('code_snippet', '')}"
    )


def goi_y_sua_loi_du_phong(issue: dict[str, Any]) -> dict[str, str]:
    """Tạo phân tích và gợi ý bản vá heuristic nội bộ cho lỗi cụ thể."""
    thong_bao = str(issue.get("message", "")).lower()
    cong_cu = str(issue.get("tool", "")).lower()
    ma_quy_tac = str(issue.get("rule_code") or "").lower()

    if any(tu_khoa in thong_bao or tu_khoa in ma_quy_tac for tu_khoa in ("eval", "exec", "ast.literal_eval")):
        phan_tich = (
            "Phát hiện hành vi gọi hàm thực thi mã động (eval/exec). "
            "Đây là lỗ hổng nghiêm trọng có thể dẫn đến thực thi mã từ xa (RCE)."
        )
        ban_va = (
            "# Khuyến nghị: Thay thế hàm thực thi động bằng ast.literal_eval an toàn\n"
            "import ast\n"
            "safe_result = ast.literal_eval(user_input_string)"
        )
    elif any(
        tu_khoa in thong_bao or tu_khoa in ma_quy_tac
        for tu_khoa in ("shell=true", "os.system", "subprocess", "popen")
    ):
        phan_tich = (
            "Lệnh hệ điều hành được gọi kèm shell=True hoặc qua chuỗi nối thô, "
            "tiềm ẩn nguy cơ chèn lệnh hệ thống (Command Injection)."
        )
        ban_va = (
            "# Khuyến nghị: Sử dụng subprocess.run với danh sách tham số và shell=False\n"
            "import subprocess\n"
            "subprocess.run(['command', 'arg1', 'arg2'], check=True, shell=False)"
        )
    elif any(
        tu_khoa in thong_bao or tu_khoa in ma_quy_tac
        for tu_khoa in ("password", "secret", "token", "key", "entropy")
    ):
        phan_tich = (
            "Phát hiện chuỗi bí mật, token hoặc hằng số có độ hỗn loạn Shannon Entropy cao. "
            "Cần tránh hardcode thông tin nhạy cảm vào mã nguồn."
        )
        ban_va = (
            "# Khuyến nghị: Đọc khóa bí mật từ biến môi trường thông qua tệp .env\n"
            "import os\n"
            "api_key = os.getenv('APP_SECRET_KEY', 'default_dev_key')"
        )
    elif any(
        tu_khoa in thong_bao or tu_khoa in ma_quy_tac
        for tu_khoa in ("sql", "select", "insert", "update", "delete")
    ):
        phan_tich = (
            "Truy vấn cơ sở dữ liệu có dấu hiệu định dạng chuỗi trực tiếp, "
            "tiềm ẩn nguy cơ SQL Injection nghiêm trọng."
        )
        ban_va = (
            "# Khuyến nghị: Sử dụng câu lệnh SQL tham số hóa (Parameterized Query)\n"
            "cursor.execute('SELECT * FROM users WHERE username = %s;', (username,))"
        )
    else:
        phan_tich = (
            f"Cảnh báo vi phạm từ công cụ {cong_cu.upper()} (Mã kiểm thử: {ma_quy_tac or 'N/A'}). "
            "Khuyến nghị rà soát kiểm tra tính toàn vẹn và quy chuẩn lập trình."
        )
        ban_va = (
            "# Khuyến nghị xử lý: Tuân thủ quy chuẩn PEP8 và bọc khối try/except phù hợp\n"
            "try:\n"
            "    # Thực thi an toàn\n"
            "    pass\n"
            "except Exception as exc:\n"
            "    logger.error('Xử lý ngoại lệ an toàn: %s', exc)"
        )

    return {"analysis": phan_tich, "triage": "confirmed_risk", "fixed_code": ban_va}


def danh_gia_du_phong_khi_tat_ai(
    session_summary: dict[str, Any],
    issues: list[dict[str, Any]],
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Cung cấp nhận định tổng thể và bản vá dự phòng khi máy chủ AI ngoại tuyến."""
    diem_tong = float(session_summary.get("total_score") or 0.0)
    xep_hang = str(session_summary.get("grade") or "C")
    diem_chat_luong = float(session_summary.get("quality_score") or diem_tong)
    diem_bao_mat = float(session_summary.get("security_score") or diem_tong)

    co_loi_nghiem_trong = any(
        str(su_co.get("severity", "")).lower() in ("critical", "high") for su_co in issues
    )
    ket_luan_bao_mat = (
        "Cần ưu tiên xử lý các cảnh báo an ninh mức độ Critical và High trước khi triển khai."
        if co_loi_nghiem_trong
        else "Dự án không có lỗ hổng bảo mật nghiêm trọng cao, trạng thái mã nguồn tương đối an toàn."
    )

    nhan_dinh_phien = {
        "overview": (
            f"Dự án đạt {diem_tong:.1f}/100 điểm tổng thể (Xếp loại {xep_hang}). "
            f"Điểm chất lượng mã nguồn: {diem_chat_luong:.1f}/100; "
            f"Điểm an toàn bảo mật: {diem_bao_mat:.1f}/100."
        ),
        "security_verdict": ket_luan_bao_mat,
        "priority_actions": [
            "Xử lý dứt điểm các đoạn mã thực thi động và gọi lệnh shell hệ thống.",
            "Cập nhật các gói thư viện phụ thuộc có lỗ hổng CVE công bố.",
            "Tái cấu trúc các hàm có chỉ số độ phức tạp Cyclomatic Complexity cao.",
        ],
    }

    for su_co in issues:
        muc_do = str(su_co.get("severity", "")).lower()
        if muc_do in ("critical", "high") and not su_co.get("ai_analysis"):
            du_lieu_sua_loi = goi_y_sua_loi_du_phong(su_co)
            su_co["ai_analysis"] = du_lieu_sua_loi["analysis"]
            su_co["ai_triage"] = du_lieu_sua_loi["triage"]
            su_co["ai_patch"] = du_lieu_sua_loi["fixed_code"]

    return nhan_dinh_phien, issues
