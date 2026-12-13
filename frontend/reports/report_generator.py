"""Bộ sinh báo cáo kiểm định chất lượng mã nguồn dạng tài liệu HTML/PDF độc lập."""

from __future__ import annotations

import datetime
import html
from pathlib import Path
from string import Template
from typing import Any

from frontend.reports.report_sections import (
    render_ai_review_section,
    render_charts_section,
    render_criteria_table,
    render_issues_section,
)
from frontend.utils.score_utils import get_score_color

_TEMPLATE_PATH = Path(__file__).resolve().parent / "report_template.html"


def _load_report_template() -> Template:
    """Đọc tệp mẫu HTML báo cáo chuẩn."""
    content = _TEMPLATE_PATH.read_text(encoding="utf-8")
    return Template(content)


def build_html_report_content(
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
        "tot_color": get_score_color(total_score),
        "grade": grade,
        "total_score_str": f"{total_score:.1f}",
        "qual_color": get_score_color(quality_score),
        "quality_score_str": f"{quality_score:.1f}",
        "sec_color": get_score_color(security_score),
        "security_score_str": f"{security_score:.1f}",
        "files_text": html.escape(str(report_meta.get("files_text", "—"))),
        "loc_text": html.escape(str(report_meta.get("loc_text", "—"))),
        "issues_text": html.escape(str(report_meta.get("issues_text", "0"))),
        "crit_cnt": sev_dist.get("Critical", 0),
        "high_cnt": sev_dist.get("High", 0),
        "med_cnt": sev_dist.get("Medium", 0),
        "low_cnt": sev_dist.get("Low", 0),
        "crit_table_html": render_criteria_table(crit_scores),
        "ai_section_html": render_ai_review_section(report_meta.get("session_review", {})),
        "charts_section": render_charts_section(radar_b64, risk_b64),
        "issues_section_content": render_issues_section(crit_high_issues),
    }
    return _load_report_template().safe_substitute(context)
