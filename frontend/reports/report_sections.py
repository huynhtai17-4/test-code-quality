"""Các hàm dựng từng phân đoạn HTML cho báo cáo kiểm định mã nguồn."""

from __future__ import annotations

import html
from typing import Any

from frontend.utils.score_utils import xep_loai_theo_diem, lay_mau_theo_diem
from frontend.utils.snippet_utils import chuan_bi_cac_dong_ma

CRITERIA_SPECS = (
    (
        "complexity",
        "Độ phức tạp & bảo trì",
        "Radon CC & MI (Độ phức tạp Cyclomatic & chỉ số bảo trì mã nguồn)",
    ),
    (
        "security",
        "An toàn bảo mật",
        "Bandit SAST (Quét lỗ hổng an toàn, SQLi, hardcoded credentials)",
    ),
    (
        "pylint",
        "Quy chuẩn mã nguồn",
        "Pylint (Quy chuẩn cấu trúc PEP8, chuẩn cú pháp và thiết kế)",
    ),
    (
        "health",
        "Sức khỏe & Git",
        "Git Health (Tần suất commit, hoạt động phát triển và tài liệu)",
    ),
    (
        "dependency",
        "Thư viện & CVE",
        "Pip-audit (Kiểm tra lỗ hổng đã công bố CVE trong các thư viện phụ thuộc)",
    ),
    (
        "malware",
        "Phát hiện mã độc & AST",
        "Malware AST (Phát hiện thực thi động eval/exec, backdoor, entropy cao & shell)",
    ),
)


def tao_bang_6_tieu_chi_html(crit_scores: dict[str, float]) -> str:
    """Tạo các hàng HTML cho bảng 6 tiêu chí kiểm định."""
    cac_hang_bang = []
    for khoa_tieu_chi, ten_tieu_chi, mo_ta in CRITERIA_SPECS:
        diem = float(crit_scores.get(khoa_tieu_chi, 0.0))
        ma_mau = lay_mau_theo_diem(diem)
        xep_loai = xep_loai_theo_diem(diem)
        phan_tram_chieu_rong = min(100.0, max(0.0, diem))
        cac_hang_bang.append(
            f'<tr><td style="font-weight: 600; color: #0F172A;">{html.escape(ten_tieu_chi)}</td>'
            f'<td style="color: #64748B;">{html.escape(mo_ta)}</td>'
            f'<td><div style="font-weight: 700; margin-bottom: 4px;">{diem:.1f} / 100</div>'
            f'<div class="progress-bar-bg">'
            f'<div class="progress-bar-fill" style="width: {phan_tram_chieu_rong:.1f}%; '
            f'background-color: {ma_mau};"></div></div></td>'
            f'<td style="font-weight: 700; color: {ma_mau}; font-size: 14px;">{xep_loai}</td></tr>'
        )
    return "\n".join(cac_hang_bang)


def tao_khoi_bieu_do_html(radar_b64: str, risk_b64: str) -> str:
    """Tạo khối HTML nhúng biểu đồ radar đa giác và top tệp tin rủi ro."""
    if not (radar_b64 or risk_b64):
        return ""
    cac_phan_html = [
        '<div class="section-title">Biểu đồ Phân tích Trực quan</div>',
        '<div class="charts-grid">',
    ]
    if radar_b64:
        cac_phan_html.append(
            '<div class="chart-box"><div style="font-size: 13px; font-weight: 600; '
            'color: #475569; margin-bottom: 8px;">Đa giác Tiêu chí Kiểm định</div>'
            f'<img src="data:image/png;base64,{radar_b64}" alt="Đa giác tiêu chí" /></div>'
        )
    if risk_b64:
        cac_phan_html.append(
            '<div class="chart-box"><div style="font-size: 13px; font-weight: 600; '
            'color: #475569; margin-bottom: 8px;">Top Tệp tin Nguy cơ Cao nhất</div>'
            f'<img src="data:image/png;base64,{risk_b64}" alt="Top tệp tin rủi ro" /></div>'
        )
    cac_phan_html.append("</div>")
    return "".join(cac_phan_html)


def tao_doan_ma_html(snippet_raw: Any, line_val: Any) -> str:
    """Tạo khối HTML cho trích đoạn code snippet với đánh số dòng."""
    if not snippet_raw:
        return ""
    try:
        dong_muc_tieu = int(line_val) if line_val is not None else 0
    except (ValueError, TypeError):
        dong_muc_tieu = 0

    cac_dong_ma = chuan_bi_cac_dong_ma(snippet_raw, dong_muc_tieu)
    cac_dong_html: list[str] = []
    for so_dong, noi_dung_dong in cac_dong_ma:
        noi_dung_an_toan = html.escape(noi_dung_dong)
        if 0 < dong_muc_tieu == so_dong:
            cac_dong_html.append(f'<span class="err-line">{noi_dung_an_toan}</span>')
        else:
            cac_dong_html.append(noi_dung_an_toan)
    doan_ma_noi = "\n".join(cac_dong_html)
    return f'<pre class="code-snippet"><code>{doan_ma_noi}</code></pre>'


def _tao_khung_ai_html(su_co: dict[str, Any]) -> str:
    """Tạo khối HTML hiển thị đề xuất xử lý từ AI cho một sự cố cụ thể."""
    phan_tich_ai = str(su_co.get("ai_analysis") or "").strip()
    phan_loai_ai = str(su_co.get("ai_triage") or "").strip()
    ban_va_ai = str(su_co.get("ai_patch") or "").strip()
    if not (phan_tich_ai or ban_va_ai):
        return ""

    hien_thi_phan_loai = f" · Đánh giá: {html.escape(phan_loai_ai)}" if phan_loai_ai else ""
    hien_thi_ban_va = (
        '<pre class="code-snippet" style="background: #F0FDF4; border: 1px solid #BBF7D0; '
        f'color: #166534;"><code>{html.escape(ban_va_ai)}</code></pre>'
        if ban_va_ai
        else ""
    )
    return (
        '<div style="margin-top: 8px; padding: 10px; background: #F8FAFC; '
        'border: 1px solid #E2E8F0; border-radius: 4px;">'
        '<div style="font-size: 12px; font-weight: 700; color: #0F172A; margin-bottom: 4px;">'
        f'Đề xuất xử lý từ AI{hien_thi_phan_loai}:</div>'
        '<div style="font-size: 12px; color: #334155; line-height: 1.5; margin-bottom: 6px;">'
        f'{html.escape(phan_tich_ai)}</div>'
        f"{hien_thi_ban_va}</div>"
    )


def _tao_the_loi_html(su_co: dict[str, Any]) -> str:
    """Tạo thẻ HTML hoàn chỉnh cho một lỗi mức Critical hoặc High."""
    la_nghiem_trong = str(su_co.get("severity") or "Critical").capitalize() == "Critical"
    lop_muc_do = "" if la_nghiem_trong else "high-sev"
    lop_nhan = "badge-critical" if la_nghiem_trong else "badge-high"
    tieu_de_muc_do = "Nghiêm trọng (Critical)" if la_nghiem_trong else "Mức cao (High)"

    duong_dan_tep = str(su_co.get("file_path") or su_co.get("file") or "—")
    gia_tri_dong = su_co.get("line_number")
    if gia_tri_dong is None:
        gia_tri_dong = su_co.get("line")
    vi_tri_hien_thi = f"{duong_dan_tep}:{gia_tri_dong}" if gia_tri_dong else duong_dan_tep

    ten_cong_cu = str(su_co.get("tool") or "").upper()
    ma_quy_tac = str(su_co.get("rule_code") or su_co.get("test_id") or "").strip()
    chuoi_thong_tin = (
        f"Công cụ: {ten_cong_cu}"
        + (f" · Mã kiểm tra: {ma_quy_tac}" if ma_quy_tac else "")
    )

    huong_khac_phuc = str(su_co.get("remediation") or "").strip()
    khac_phuc_html = (
        f'<div class="remediation-box"><strong>Hướng dẫn khắc phục:</strong> '
        f"{html.escape(huong_khac_phuc)}</div>"
        if huong_khac_phuc
        else ""
    )
    doan_ma_html = tao_doan_ma_html(su_co.get("code_snippet"), gia_tri_dong)
    khung_ai_html = _tao_khung_ai_html(su_co)

    return (
        f'<div class="issue-card {lop_muc_do}">'
        '<div class="issue-header">'
        f'<div><span class="issue-badge {lop_nhan}">{tieu_de_muc_do}</span> '
        f'<span class="issue-location">{html.escape(vi_tri_hien_thi)}</span></div>'
        f'<span style="font-size: 12px; color: #64748B;">{html.escape(chuoi_thong_tin)}</span>'
        "</div>"
        f'<div class="issue-msg">{html.escape(str(su_co.get("message") or ""))}</div>'
        f"{doan_ma_html}{khac_phuc_html}{khung_ai_html}"
        "</div>"
    )


def tao_danh_sach_loi_html(crit_high_issues: list[dict[str, Any]]) -> str:
    """Tạo HTML danh sách sự cố Critical/High kèm code snippet & remediation."""
    if not crit_high_issues:
        return (
            '<div style="padding: 16px 20px; background: #F0FDF4; border: 1px solid #DCFCE7; '
            'border-radius: 6px; color: #166534; font-size: 13px;">'
            "✓ Tuyệt vời! Không ghi nhận lỗ hổng nghiêm trọng (Critical) hoặc mức cao (High) nào."
            "</div>"
        )
    return "\n".join(_tao_the_loi_html(su_co) for su_co in crit_high_issues)


def tao_nhan_xet_ai_html(session_review: dict[str, Any]) -> str:
    """Tạo khối HTML đánh giá tổng hợp và lộ trình khắc phục của DeepSeek AI."""
    if not session_review or not isinstance(session_review, dict):
        return ""
    tong_quan = html.escape(str(session_review.get("overview") or "").strip())
    nhan_dinh = html.escape(str(session_review.get("security_verdict") or "").strip())
    hanh_dong_uu_tien = session_review.get("priority_actions") or []
    if not tong_quan and not nhan_dinh and not hanh_dong_uu_tien:
        return ""

    cac_muc_hanh_dong = "".join(
        f"<li>{html.escape(str(hanh_dong))}</li>" for hanh_dong in hanh_dong_uu_tien
    )
    danh_sach_hanh_dong_html = (
        f'<ul style="margin: 8px 0 0 20px; font-size: 13px; color: #334155;">'
        f"{cac_muc_hanh_dong}</ul>"
        if cac_muc_hanh_dong
        else ""
    )
    nhan_dinh_html = (
        '<div style="font-size: 13px; font-weight: 600; color: #0F172A; margin-top: 8px;">'
        f'Nhận định an ninh: <span style="font-weight: 400; color: #475569;">{nhan_dinh}</span></div>'
        if nhan_dinh
        else ""
    )
    tieu_de_hanh_dong = (
        '<div style="font-size: 13px; font-weight: 600; color: #0F172A; margin-top: 10px;">'
        "Lộ trình ưu tiên khắc phục:</div>"
        if cac_muc_hanh_dong
        else ""
    )

    return (
        '<div class="section-title">Đánh giá Tổng hợp &amp; Lộ trình Khắc phục (AI)</div>'
        '<div style="background: #F8FAFC; border: 1px solid #E2E8F0; border-left: 4px solid #10B981; '
        'border-radius: 6px; padding: 16px; margin-bottom: 24px;">'
        f'<div style="font-size: 13px; color: #1E293B; line-height: 1.6;">{tong_quan}</div>'
        f"{nhan_dinh_html}{tieu_de_hanh_dong}{danh_sach_hanh_dong_html}"
        "</div>"
    )
