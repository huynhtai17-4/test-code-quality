"""Bộ sinh báo cáo kiểm định chất lượng mã nguồn dạng tài liệu HTML/PDF độc lập."""

from __future__ import annotations

import datetime
import html
from pathlib import Path
from string import Template
from typing import Any

from frontend.reports.report_sections import (
    tao_nhan_xet_ai_html,
    tao_khoi_bieu_do_html,
    tao_bang_6_tieu_chi_html,
    tao_danh_sach_loi_html,
)
from frontend.utils.score_utils import lay_mau_theo_diem

_DUONG_DAN_MAU_HTML = Path(__file__).resolve().parent / "report_template.html"


def _nap_mau_bao_cao_html() -> Template:
    """Đọc tệp mẫu HTML báo cáo chuẩn."""
    noi_dung_mau = _DUONG_DAN_MAU_HTML.read_text(encoding="utf-8")
    return Template(noi_dung_mau)


def tao_noi_dung_bao_cao_html(
    report_meta: dict[str, Any],
    crit_scores: dict[str, float],
    radar_b64: str,
    risk_b64: str,
    crit_high_issues: list[dict[str, Any]],
) -> str:
    """Tạo tài liệu HTML báo cáo hoàn chỉnh độc lập hỗ trợ Ctrl+P xuất PDF."""
    thoi_gian_hien_tai = datetime.datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    ten_du_an_an_toan = html.escape(str(report_meta.get("project_name", "Dự án")))
    ma_phien = report_meta.get("session_id")
    chuoi_phien = f"#{ma_phien}" if ma_phien else "Chưa lưu"

    diem_tong = float(report_meta.get("total_score", 0.0))
    xep_loai = html.escape(str(report_meta.get("grade", "A")))
    diem_chat_luong = float(report_meta.get("quality_score", 0.0))
    diem_bao_mat = float(report_meta.get("security_score", 0.0))

    phan_bo_muc_do = report_meta.get("sev_dist", {})
    if not isinstance(phan_bo_muc_do, dict):
        phan_bo_muc_do = {}

    ngu_canh_bao_cao = {
        "proj_esc": ten_du_an_an_toan,
        "session_str": chuoi_phien,
        "now_str": thoi_gian_hien_tai,
        "tot_color": lay_mau_theo_diem(diem_tong),
        "grade": xep_loai,
        "total_score_str": f"{diem_tong:.1f}",
        "qual_color": lay_mau_theo_diem(diem_chat_luong),
        "quality_score_str": f"{diem_chat_luong:.1f}",
        "sec_color": lay_mau_theo_diem(diem_bao_mat),
        "security_score_str": f"{diem_bao_mat:.1f}",
        "files_text": html.escape(str(report_meta.get("files_text", "—"))),
        "loc_text": html.escape(str(report_meta.get("loc_text", "—"))),
        "issues_text": html.escape(str(report_meta.get("issues_text", "0"))),
        "crit_cnt": phan_bo_muc_do.get("Critical", 0),
        "high_cnt": phan_bo_muc_do.get("High", 0),
        "med_cnt": phan_bo_muc_do.get("Medium", 0),
        "low_cnt": phan_bo_muc_do.get("Low", 0),
        "crit_table_html": tao_bang_6_tieu_chi_html(crit_scores),
        "ai_section_html": tao_nhan_xet_ai_html(report_meta.get("session_review", {})),
        "charts_section": tao_khoi_bieu_do_html(radar_b64, risk_b64),
        "issues_section_content": tao_danh_sach_loi_html(crit_high_issues),
    }
    return _nap_mau_bao_cao_html().safe_substitute(ngu_canh_bao_cao)
