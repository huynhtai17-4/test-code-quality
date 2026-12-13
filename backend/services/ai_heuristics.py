"""Bộ quy tắc dự phòng (heuristics) và hàm tạo prompt chuẩn cho dịch vụ AI."""

from __future__ import annotations

import json
from typing import Any


def tao_prompt_tong_hop_phien(
    session_summary: dict[str, Any],
    issues: list[dict[str, Any]],
) -> str:
    """Đóng gói dữ liệu phân tích 2 lớp (Critical/High đầy đủ + Medium/Low tóm tắt)."""
    layer1_items: list[dict[str, Any]] = []
    layer2_items: list[dict[str, Any]] = []

    for idx, iss in enumerate(issues):
        sev = str(iss.get("severity", "medium")).lower()
        base_item: dict[str, Any] = {
            "index": idx,
            "tool": iss.get("tool", ""),
            "severity": sev,
            "rule_code": iss.get("rule_code") or iss.get("test_id") or "",
            "file": iss.get("file_path") or iss.get("file") or "",
            "line": iss.get("line_number") or iss.get("line") or 0,
            "message": iss.get("message", ""),
        }
        if sev in ("critical", "high"):
            base_item["code_snippet"] = iss.get("code_snippet") or ""
            layer1_items.append(base_item)
        else:
            layer2_items.append(base_item)

    prompt_data = {
        "summary": session_summary,
        "critical_and_high_issues": layer1_items,
        "medium_and_low_summary": layer2_items,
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
        f"DỮ LIỆU ĐẦU VÀO:\n{json.dumps(prompt_data, ensure_ascii=False, indent=2)}"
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
    msg = str(issue.get("message", "")).lower()
    tool = str(issue.get("tool", "")).lower()
    rule = str(issue.get("rule_code") or "").lower()

    if any(k in msg or k in rule for k in ("eval", "exec", "ast.literal_eval")):
        analysis = (
            "Phát hiện hành vi gọi hàm thực thi mã động (eval/exec). "
            "Đây là lỗ hổng nghiêm trọng có thể dẫn đến thực thi mã từ xa (RCE)."
        )
        patch = (
            "# Khuyến nghị: Thay thế hàm thực thi động bằng ast.literal_eval an toàn\n"
            "import ast\n"
            "safe_result = ast.literal_eval(user_input_string)"
        )
    elif any(k in msg or k in rule for k in ("shell=true", "os.system", "subprocess", "popen")):
        analysis = (
            "Lệnh hệ điều hành được gọi kèm shell=True hoặc qua chuỗi nối thô, "
            "tiềm ẩn nguy cơ chèn lệnh hệ thống (Command Injection)."
        )
        patch = (
            "# Khuyến nghị: Sử dụng subprocess.run với danh sách tham số và shell=False\n"
            "import subprocess\n"
            "subprocess.run(['command', 'arg1', 'arg2'], check=True, shell=False)"
        )
    elif any(k in msg or k in rule for k in ("password", "secret", "token", "key", "entropy")):
        analysis = (
            "Phát hiện chuỗi bí mật, token hoặc hằng số có độ hỗn loạn Shannon Entropy cao. "
            "Cần tránh hardcode thông tin nhạy cảm vào mã nguồn."
        )
        patch = (
            "# Khuyến nghị: Đọc khóa bí mật từ biến môi trường thông qua tệp .env\n"
            "import os\n"
            "api_key = os.getenv('APP_SECRET_KEY', 'default_dev_key')"
        )
    elif any(k in msg or k in rule for k in ("sql", "select", "insert", "update", "delete")):
        analysis = (
            "Truy vấn cơ sở dữ liệu có dấu hiệu định dạng chuỗi trực tiếp, "
            "tiềm ẩn nguy cơ SQL Injection nghiêm trọng."
        )
        patch = (
            "# Khuyến nghị: Sử dụng câu lệnh SQL tham số hóa (Parameterized Query)\n"
            "cursor.execute('SELECT * FROM users WHERE username = %s;', (username,))"
        )
    else:
        analysis = (
            f"Cảnh báo vi phạm từ công cụ {tool.upper()} (Mã kiểm thử: {rule or 'N/A'}). "
            "Khuyến nghị rà soát kiểm tra tính toàn vẹn và quy chuẩn lập trình."
        )
        patch = (
            "# Khuyến nghị xử lý: Tuân thủ quy chuẩn PEP8 và bọc khối try/except phù hợp\n"
            "try:\n"
            "    # Thực thi an toàn\n"
            "    pass\n"
            "except Exception as exc:\n"
            "    logger.error('Xử lý ngoại lệ an toàn: %s', exc)"
        )

    return {"analysis": analysis, "triage": "confirmed_risk", "fixed_code": patch}


def danh_gia_du_phong_khi_tat_ai(
    session_summary: dict[str, Any],
    issues: list[dict[str, Any]],
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Cung cấp nhận định tổng thể và bản vá dự phòng khi máy chủ AI ngoại tuyến."""
    total_score = float(session_summary.get("total_score") or 0.0)
    grade = str(session_summary.get("grade") or "C")
    quality_score = float(session_summary.get("quality_score") or total_score)
    security_score = float(session_summary.get("security_score") or total_score)

    has_crit = any(
        str(iss.get("severity", "")).lower() in ("critical", "high") for iss in issues
    )
    verdict = (
        "Cần ưu tiên xử lý các cảnh báo an ninh mức độ Critical và High trước khi triển khai."
        if has_crit
        else "Dự án không có lỗ hổng bảo mật nghiêm trọng cao, trạng thái mã nguồn tương đối an toàn."
    )

    session_review = {
        "overview": (
            f"Dự án đạt {total_score:.1f}/100 điểm tổng thể (Xếp loại {grade}). "
            f"Điểm chất lượng mã nguồn: {quality_score:.1f}/100; "
            f"Điểm an toàn bảo mật: {security_score:.1f}/100."
        ),
        "security_verdict": verdict,
        "priority_actions": [
            "Xử lý dứt điểm các đoạn mã thực thi động và gọi lệnh shell hệ thống.",
            "Cập nhật các gói thư viện phụ thuộc có lỗ hổng CVE công bố.",
            "Tái cấu trúc các hàm có chỉ số độ phức tạp Cyclomatic Complexity cao.",
        ],
    }

    for iss in issues:
        sev = str(iss.get("severity", "")).lower()
        if sev in ("critical", "high") and not iss.get("ai_analysis"):
            fix_data = goi_y_sua_loi_du_phong(iss)
            iss["ai_analysis"] = fix_data["analysis"]
            iss["ai_triage"] = fix_data["triage"]
            iss["ai_patch"] = fix_data["fixed_code"]

    return session_review, issues
