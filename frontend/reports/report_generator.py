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

_TEMPLATE_PATH = Path(__file__).resolve().parent / "report_template.html"


def _nap_mau_bao_cao_html() -> Template:
    """Đọc tệp mẫu HTML báo cáo chuẩn."""
    content = _TEMPLATE_PATH.read_text(encoding="utf-8")
    return Template(content)


def tao_noi_dung_bao_cao_html(
    report_meta: dict[str, Any],
    crit_scores: dict[str, float],
    radar_b64: str,
    risk_b64: str,
    crit_high_issues: list[dict[str, Any]],
) -> str:
    """Tạo tài liệu HTML báo cáo hoàn chỉnh độc lập hỗ trợ Ctrl+P xuất PDF."""
    now_str = datetime.datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    proj_esc = html.escape(str(report_meta.get("project_name", "Dự án")))
    session_id = report_meta.get("session_id")
    session_str = f"#{session_id}" if session_id else "Chưa lưu"

    total_score = float(report_meta.get("total_score", 0.0))
    grade = html.escape(str(report_meta.get("grade", "A")))
    quality_score = float(report_meta.get("quality_score", 0.0))
    security_score = float(report_meta.get("security_score", 0.0))

    sev_dist = report_meta.get("sev_dist", {})
    if not isinstance(sev_dist, dict):
        sev_dist = {}

    context = {
        "proj_esc": proj_esc,
        "session_str": session_str,
        "now_str": now_str,
        "tot_color": lay_mau_theo_diem(total_score),
        "grade": grade,
        "total_score_str": f"{total_score:.1f}",
        "qual_color": lay_mau_theo_diem(quality_score),
        "quality_score_str": f"{quality_score:.1f}",
        "sec_color": lay_mau_theo_diem(security_score),
        "security_score_str": f"{security_score:.1f}",
        "files_text": html.escape(str(report_meta.get("files_text", "—"))),
        "loc_text": html.escape(str(report_meta.get("loc_text", "—"))),
        "issues_text": html.escape(str(report_meta.get("issues_text", "0"))),
        "crit_cnt": sev_dist.get("Critical", 0),
        "high_cnt": sev_dist.get("High", 0),
        "med_cnt": sev_dist.get("Medium", 0),
        "low_cnt": sev_dist.get("Low", 0),
        "crit_table_html": tao_bang_6_tieu_chi_html(crit_scores),
        "ai_section_html": tao_nhan_xet_ai_html(report_meta.get("session_review", {})),
        "charts_section": tao_khoi_bieu_do_html(radar_b64, risk_b64),
        "issues_section_content": tao_danh_sach_loi_html(crit_high_issues),
    }
    return _nap_mau_bao_cao_html().safe_substitute(context)
