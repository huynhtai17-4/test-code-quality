"""Hàm tạo prompt chuẩn và đánh giá tổng hợp dự phòng khi dịch vụ AI ngoại tuyến."""

from __future__ import annotations

import json
from typing import Any

from backend.services.ai_suggestions import goi_y_sua_loi_du_phong


_CHUAN_HOA_TEN_CONG_CU: dict[str, str] = {
    "pip_audit": "pip-audit",
    "npm_audit": "npm-audit",
    "multi-lang": "multi_lang",
}
_CONG_CU_BAO_MAT = frozenset({
    "bandit",
    "malware_ast",
    "pip-audit",
    "pip_audit",
    "npm-audit",
    "npm_audit",
})


def _la_loi_bao_mat_multi_lang(su_co: dict[str, Any]) -> bool:
    """Kiểm tra một issue multi_lang có thuộc nhóm lỗ hổng bảo mật hay không."""
    danh_muc = str(su_co.get("category") or "").strip().lower()
    ma_loi = str(su_co.get("rule_code") or su_co.get("test_id") or "").strip().upper()
    return danh_muc == "security" or ma_loi.startswith("ML_SEC_")


def _thong_ke_cong_cu_phien(issues: list[dict[str, Any]]) -> tuple[dict[str, int], int, int]:
    """Đếm số lỗi theo công cụ và tách riêng số cảnh báo Radon CC/MI."""
    dem_theo_cong_cu: dict[str, int] = {}
    dem_radon_cc = 0
    dem_radon_mi = 0

    for su_co in issues:
        cong_cu_tho = str(su_co.get("tool") or "").strip().lower()
        cong_cu = _CHUAN_HOA_TEN_CONG_CU.get(cong_cu_tho, cong_cu_tho)
        dem_theo_cong_cu[cong_cu] = dem_theo_cong_cu.get(cong_cu, 0) + 1
        if cong_cu == "radon":
            ma_loi = str(su_co.get("rule_code") or su_co.get("test_id") or "").strip().upper()
            if ma_loi.startswith("RADON_CC"):
                dem_radon_cc += 1
            elif ma_loi.startswith("RADON_MI"):
                dem_radon_mi += 1
    return dem_theo_cong_cu, dem_radon_cc, dem_radon_mi


def _tao_hanh_dong_uu_tien(issues: list[dict[str, Any]]) -> list[str]:
    """Sinh danh sách hành động ưu tiên dựa trên thực tế các công cụ và lỗi phát hiện trong phiên."""
    dem_cong_cu, dem_radon_cc, dem_radon_mi = _thong_ke_cong_cu_phien(issues)
    hanh_dong: list[str] = []

    mau_hanh_dong = [
        (
            "malware_ast",
            "Rà soát và gỡ bỏ ngay các hành vi thực thi động, shell hoặc tệp nghi vấn mã độc "
            "({n} cảnh báo Malware AST).",
        ),
        (
            "bandit",
            "Khắc phục {n} lỗ hổng bảo mật tĩnh được Bandit phát hiện (ưu tiên các mã mức High/Medium).",
        ),
        (
            "pip-audit",
            "Cập nhật các gói thư viện Python phụ thuộc chứa lỗ hổng CVE/PYSEC đã công bố "
            "({n} cảnh báo từ pip-audit).",
        ),
        (
            "npm-audit",
            "Cập nhật các gói phụ thuộc Node.js/npm chứa lỗ hổng bảo mật đã công bố "
            "({n} cảnh báo từ npm-audit).",
        ),
    ]
    for khoa, mau in mau_hanh_dong:
        so_luong = dem_cong_cu.get(khoa, 0)
        if so_luong > 0:
            hanh_dong.append(mau.format(n=so_luong))

    so_loi_ml = dem_cong_cu.get("multi_lang", 0)
    if so_loi_ml > 0:
        so_ml_bao_mat = sum(
            1
            for su_co in issues
            if _CHUAN_HOA_TEN_CONG_CU.get(
                str(su_co.get("tool") or "").strip().lower(),
                str(su_co.get("tool") or "").strip().lower(),
            )
            == "multi_lang"
            and _la_loi_bao_mat_multi_lang(su_co)
        )
        so_ml_chat_luong = so_loi_ml - so_ml_bao_mat
        if so_ml_bao_mat > 0:
            hanh_dong.append(
                f"Khắc phục {so_ml_bao_mat} cảnh báo bảo mật đa ngôn ngữ (XSS, SQLi, Command Injection, "
                "Secret...) từ bộ quét multi_lang."
            )
        if so_ml_chat_luong > 0:
            hanh_dong.append(
                f"Chuẩn hóa quy chuẩn và giảm độ phức tạp tại các tệp mã nguồn đa ngôn ngữ "
                f"({so_ml_chat_luong} cảnh báo multi_lang)."
            )

    if dem_radon_cc > 0:
        hanh_dong.append(
            f"Tái cấu trúc các hàm/lớp có độ phức tạp Cyclomatic Complexity cao ({dem_radon_cc} cảnh báo Radon CC)."
        )
    elif dem_radon_mi > 0 or dem_cong_cu.get("radon", 0) > 0:
        hanh_dong.append(
            f"Cải thiện chỉ số bảo trì mã nguồn bằng cách chia nhỏ các tệp dài ({dem_cong_cu['radon']} cảnh báo Radon)."
        )

    tong_lint = dem_cong_cu.get("pylint", 0) + dem_cong_cu.get("flake8", 0)
    if tong_lint > 0:
        hanh_dong.append(
            f"Chuẩn hóa mã nguồn theo PEP 8 và xử lý {tong_lint} cảnh báo chất lượng tĩnh từ Pylint/Flake8."
        )
    if dem_cong_cu.get("project_health", 0) > 0:
        hanh_dong.append(
            f"Bổ sung các thành phần chuẩn mực còn thiếu của dự án như README.md, LICENSE hoặc tests/ "
            f"({dem_cong_cu['project_health']} mục)."
        )

    if not hanh_dong:
        return [
            "Duy trì chạy kiểm thử tự động và quét bảo mật định kỳ trước khi phát hành.",
            "Theo dõi cập nhật phụ thuộc và giữ độ phức tạp mã nguồn ở mức thấp.",
        ]
    return hanh_dong[:5]


def tao_prompt_tong_hop_phien(
    session_summary: dict[str, Any],
    issues: list[dict[str, Any]],
) -> str:
    """Đóng gói dữ liệu phân tích 2 lớp (Critical/High đầy đủ + Medium/Low tóm tắt)."""
    danh_sach_lop_1: list[dict[str, Any]] = []
    danh_sach_lop_2: list[dict[str, Any]] = []

    for chi_so, su_co in enumerate(issues):
        muc_do = str(su_co.get("severity", "medium")).lower()
        so_dong = su_co.get("line_number")
        if so_dong is None:
            so_dong = su_co.get("line")
        if so_dong is None:
            so_dong = 0

        muc_co_ban: dict[str, Any] = {
            "index": chi_so,
            "tool": su_co.get("tool", ""),
            "severity": muc_do,
            "rule_code": su_co.get("rule_code") or su_co.get("test_id") or "",
            "file": su_co.get("file_path") or su_co.get("file") or "",
            "line": so_dong,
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
        "Bạn là chuyên gia thẩm định chất lượng mã nguồn đa ngôn ngữ "
        "(Python, JavaScript/TypeScript, HTML/CSS, PHP, Java, C/C++, C#...) và an toàn phần mềm.\n"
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
    duong_dan_tep = issue.get("file_path") or issue.get("file") or "N/A"
    so_dong = issue.get("line_number")
    if so_dong is None:
        so_dong = issue.get("line")
    if so_dong is None:
        so_dong = "N/A"

    return (
        "Phân tích chuyên sâu lỗi mã nguồn đa ngôn ngữ "
        "(Python, JavaScript/TypeScript, HTML/CSS, PHP, Java, C/C++, C#...) dưới đây "
        "và trả về DUY NHẤT một chuỗi JSON hợp lệ:\n"
        "{\n"
        '  "analysis": "Giải thích chi tiết nguyên nhân và nguy cơ an ninh (tiếng Việt)",\n'
        '  "triage": "confirmed_risk" hoặc "likely_false_positive",\n'
        '  "fixed_code": "Mã nguồn đã sửa chữa an toàn"\n'
        "}\n\n"
        f"Công cụ: {issue.get('tool', 'N/A')}\n"
        f"Mã lỗi: {issue.get('rule_code') or issue.get('test_id') or 'N/A'}\n"
        f"Mức độ: {issue.get('severity', 'N/A')}\n"
        f"Tệp: {duong_dan_tep}:{so_dong}\n"
        f"Thông điệp: {issue.get('message', '')}\n"
        f"Đoạn mã:\n{issue.get('code_snippet', '')}"
    )


def _dinh_dang_ngon_ngu_phat_hien(languages: Any) -> str:
    """Định dạng ngắn gọn danh sách ngôn ngữ lập trình phát hiện được trong phiên."""
    if isinstance(languages, dict):
        cac_muc = [f"{ten} ({so})" for ten, so in languages.items() if so]
        return ", ".join(cac_muc)
    if isinstance(languages, (list, tuple, set)):
        cac_muc = [str(muc).strip() for muc in languages if str(muc).strip()]
        return ", ".join(cac_muc)
    return ""


def _la_su_co_bao_mat_nghiem_trong(su_co: dict[str, Any]) -> bool:
    """Xác định issue có phải cảnh báo bảo mật hoặc phụ thuộc mức Critical/High hay không."""
    muc_do = str(su_co.get("severity", "")).strip().lower()
    if muc_do not in ("critical", "high"):
        return False
    cong_cu_tho = str(su_co.get("tool", "")).strip().lower()
    cong_cu = _CHUAN_HOA_TEN_CONG_CU.get(cong_cu_tho, cong_cu_tho)
    if cong_cu in _CONG_CU_BAO_MAT:
        return True
    if cong_cu == "multi_lang":
        return _la_loi_bao_mat_multi_lang(su_co)
    return False


def danh_gia_du_phong_khi_tat_ai(
    session_summary: dict[str, Any],
    issues: list[dict[str, Any]],
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Cung cấp nhận định tổng thể và bản vá dự phòng khi máy chủ AI ngoại tuyến."""
    diem_tong = float(session_summary.get("total_score") or 0.0)
    xep_hang = str(session_summary.get("grade") or "C")
    diem_chat_luong = float(session_summary.get("quality_score") or diem_tong)
    diem_bao_mat = float(session_summary.get("security_score") or diem_tong)

    co_loi_bao_mat_nghiem_trong = any(_la_su_co_bao_mat_nghiem_trong(su_co) for su_co in issues)
    co_loi_nghiem_trong = any(
        str(su_co.get("severity", "")).lower() in ("critical", "high") for su_co in issues
    )

    if co_loi_bao_mat_nghiem_trong:
        ket_luan_bao_mat = (
            "Phát hiện cảnh báo an ninh hoặc lỗ hổng phụ thuộc mức độ Critical/High; "
            "cần ưu tiên xử lý trước khi triển khai."
        )
    elif co_loi_nghiem_trong:
        ket_luan_bao_mat = (
            "Không có lỗ hổng bảo mật nghiêm trọng cao, nhưng tồn tại cảnh báo chất lượng/"
            "độ phức tạp mức Critical hoặc High cần tái cấu trúc."
        )
    else:
        ket_luan_bao_mat = (
            "Dự án không có lỗ hổng bảo mật nghiêm trọng cao, trạng thái mã nguồn tương đối an toàn."
        )

    mo_ta_tong_quan = (
        f"Dự án đạt {diem_tong:.1f}/100 điểm tổng thể (Xếp loại {xep_hang}). "
        f"Điểm chất lượng mã nguồn: {diem_chat_luong:.1f}/100; "
        f"Điểm an toàn bảo mật: {diem_bao_mat:.1f}/100."
    )
    chuoi_ngon_ngu = _dinh_dang_ngon_ngu_phat_hien(session_summary.get("languages"))
    if chuoi_ngon_ngu:
        mo_ta_tong_quan += f" Ngôn ngữ phát hiện: {chuoi_ngon_ngu}."
    elif (
        session_summary.get("total_files") == 0
        and session_summary.get("total_loc") == 0
    ):
        mo_ta_tong_quan += " Không tìm thấy tệp mã nguồn được nhận diện trong dự án."

    nhan_dinh_phien = {
        "overview": mo_ta_tong_quan,
        "security_verdict": ket_luan_bao_mat,
        "priority_actions": _tao_hanh_dong_uu_tien(issues),
    }

    for su_co in issues:
        muc_do = str(su_co.get("severity", "")).lower()
        if muc_do in ("critical", "high") and not su_co.get("ai_analysis"):
            du_lieu_sua_loi = goi_y_sua_loi_du_phong(su_co)
            su_co["ai_analysis"] = du_lieu_sua_loi["analysis"]
            su_co["ai_triage"] = du_lieu_sua_loi["triage"]
            su_co["ai_patch"] = du_lieu_sua_loi["fixed_code"]

    return nhan_dinh_phien, issues


__all__ = [
    "danh_gia_du_phong_khi_tat_ai",
    "goi_y_sua_loi_du_phong",
    "tao_prompt_mot_loi",
    "tao_prompt_tong_hop_phien",
]
