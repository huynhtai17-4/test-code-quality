"""Các hàm dựng từng phân đoạn HTML cho báo cáo kiểm định mã nguồn."""

from __future__ import annotations

import html
from typing import Any

from frontend.utils.score_utils import get_grade_for_score, get_score_color
from frontend.utils.snippet_utils import prepare_snippet_lines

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


def render_criteria_table(crit_scores: dict[str, float]) -> str:
    """Tạo các hàng HTML cho bảng 6 tiêu chí kiểm định."""
    crit_rows = []
    for key, name, desc in CRITERIA_SPECS:
        val = float(crit_scores.get(key, 0.0))
        clr = get_score_color(val)
        grd = get_grade_for_score(val)
        width_pct = min(100.0, max(0.0, val))
        crit_rows.append(
            f'<tr><td style="font-weight: 600; color: #0F172A;">{html.escape(name)}</td>'
            f'<td style="color: #64748B;">{html.escape(desc)}</td>'
            f'<td><div style="font-weight: 700; margin-bottom: 4px;">{val:.1f} / 100</div>'
            f'<div class="progress-bar-bg">'
            f'<div class="progress-bar-fill" style="width: {width_pct:.1f}%; '
            f'background-color: {clr};"></div></div></td>'
            f'<td style="font-weight: 700; color: {clr}; font-size: 14px;">{grd}</td></tr>'
        )
    return "\n".join(crit_rows)


def render_charts_section(radar_b64: str, risk_b64: str) -> str:
    """Tạo khối HTML nhúng biểu đồ radar đa giác và top tệp tin rủi ro."""
    if not (radar_b64 or risk_b64):
        return ""
    parts = [
        '<div class="section-title">Biểu đồ Phân tích Trực quan</div>',
        '<div class="charts-grid">',
    ]
    if radar_b64:
        parts.append(
            '<div class="chart-box"><div style="font-size: 13px; font-weight: 600; '
            'color: #475569; margin-bottom: 8px;">Đa giác Tiêu chí Kiểm định</div>'
            f'<img src="data:image/png;base64,{radar_b64}" alt="Đa giác tiêu chí" /></div>'
        )
    if risk_b64:
        parts.append(
            '<div class="chart-box"><div style="font-size: 13px; font-weight: 600; '
            'color: #475569; margin-bottom: 8px;">Top Tệp tin Nguy cơ Cao nhất</div>'
            f'<img src="data:image/png;base64,{risk_b64}" alt="Top tệp tin rủi ro" /></div>'
        )
    parts.append("</div>")
    return "".join(parts)


def render_snippet_html(snippet_raw: Any, line_val: Any) -> str:
    """Tạo khối HTML cho trích đoạn code snippet với đánh số dòng."""
    if not snippet_raw:
        return ""
    try:
        target_line = int(line_val) if line_val is not None else 0
    except (ValueError, TypeError):
        target_line = 0

    lines = prepare_snippet_lines(snippet_raw, target_line)
    rendered: list[str] = []
    for line_no, line_text in lines:
        escaped = html.escape(line_text)
        if 0 < target_line == line_no:
            rendered.append(f'<span class="err-line">{escaped}</span>')
        else:
            rendered.append(escaped)
    joined = "\n".join(rendered)
    return f'<pre class="code-snippet"><code>{joined}</code></pre>'


def _render_issue_ai_box(issue: dict[str, Any]) -> str:
    """Tạo khối HTML hiển thị đề xuất xử lý từ AI cho một sự cố cụ thể."""
    ai_analysis = str(issue.get("ai_analysis") or "").strip()
    ai_triage = str(issue.get("ai_triage") or "").strip()
    ai_patch = str(issue.get("ai_patch") or "").strip()
    if not (ai_analysis or ai_patch):
        return ""

    triage_disp = f" · Đánh giá: {html.escape(ai_triage)}" if ai_triage else ""
    patch_disp = (
        '<pre class="code-snippet" style="background: #F0FDF4; border: 1px solid #BBF7D0; '
        f'color: #166534;"><code>{html.escape(ai_patch)}</code></pre>'
        if ai_patch
        else ""
    )
    return (
        '<div style="margin-top: 8px; padding: 10px; background: #F8FAFC; '
        'border: 1px solid #E2E8F0; border-radius: 4px;">'
        '<div style="font-size: 12px; font-weight: 700; color: #0F172A; margin-bottom: 4px;">'
        f'Đề xuất xử lý từ AI{triage_disp}:</div>'
        '<div style="font-size: 12px; color: #334155; line-height: 1.5; margin-bottom: 6px;">'
        f'{html.escape(ai_analysis)}</div>'
        f"{patch_disp}</div>"
    )


def _render_single_issue_card(issue: dict[str, Any]) -> str:
    """Tạo thẻ HTML hoàn chỉnh cho một lỗi mức Critical hoặc High."""
    is_crit = str(issue.get("severity") or "Critical").capitalize() == "Critical"
    sev_class = "" if is_crit else "high-sev"
    badge_class = "badge-critical" if is_crit else "badge-high"
    sev_title = "Nghiêm trọng (Critical)" if is_crit else "Mức cao (High)"

    fpath = str(issue.get("file_path") or issue.get("file") or "—")
    line_val = issue.get("line_number")
    if line_val is None:
        line_val = issue.get("line")
    loc_disp = f"{fpath}:{line_val}" if line_val else fpath

    tool_disp = str(issue.get("tool") or "").upper()
    rule_disp = str(issue.get("rule_code") or issue.get("test_id") or "").strip()
    meta_str = f"Công cụ: {tool_disp}" + (f" · Mã kiểm tra: {rule_disp}" if rule_disp else "")

    remed = str(issue.get("remediation") or "").strip()
    remediation_html = (
        f'<div class="remediation-box"><strong>Hướng dẫn khắc phục:</strong> '
        f"{html.escape(remed)}</div>"
        if remed
        else ""
    )
    snippet_html = render_snippet_html(issue.get("code_snippet"), line_val)
    ai_box_html = _render_issue_ai_box(issue)

    return (
        f'<div class="issue-card {sev_class}">'
        '<div class="issue-header">'
        f'<div><span class="issue-badge {badge_class}">{sev_title}</span> '
        f'<span class="issue-location">{html.escape(loc_disp)}</span></div>'
        f'<span style="font-size: 12px; color: #64748B;">{html.escape(meta_str)}</span>'
        "</div>"
        f'<div class="issue-msg">{html.escape(str(issue.get("message") or ""))}</div>'
        f"{snippet_html}{remediation_html}{ai_box_html}"
        "</div>"
    )


def render_issues_section(crit_high_issues: list[dict[str, Any]]) -> str:
    """Tạo HTML danh sách sự cố Critical/High kèm code snippet & remediation."""
    if not crit_high_issues:
        return (
            '<div style="padding: 16px 20px; background: #F0FDF4; border: 1px solid #DCFCE7; '
            'border-radius: 6px; color: #166534; font-size: 13px;">'
            "✓ Tuyệt vời! Không ghi nhận lỗ hổng nghiêm trọng (Critical) hoặc mức cao (High) nào."
            "</div>"
        )
    return "\n".join(_render_single_issue_card(issue) for issue in crit_high_issues)


def render_ai_review_section(session_review: dict[str, Any]) -> str:
    """Tạo khối HTML đánh giá tổng hợp và lộ trình khắc phục của DeepSeek AI."""
    if not session_review or not isinstance(session_review, dict):
        return ""
    overview = html.escape(str(session_review.get("overview") or "").strip())
    verdict = html.escape(str(session_review.get("security_verdict") or "").strip())
    actions = session_review.get("priority_actions") or []
    if not overview and not verdict and not actions:
        return ""

    actions_items = "".join(f"<li>{html.escape(str(act))}</li>" for act in actions)
    actions_html = (
        f'<ul style="margin: 8px 0 0 20px; font-size: 13px; color: #334155;">{actions_items}</ul>'
        if actions_items
        else ""
    )
    verdict_html = (
        '<div style="font-size: 13px; font-weight: 600; color: #0F172A; margin-top: 8px;">'
        f'Nhận định an ninh: <span style="font-weight: 400; color: #475569;">{verdict}</span></div>'
        if verdict
        else ""
    )
    actions_header = (
        '<div style="font-size: 13px; font-weight: 600; color: #0F172A; margin-top: 10px;">'
        "Lộ trình ưu tiên khắc phục:</div>"
        if actions_items
        else ""
    )

    return (
        '<div class="section-title">Đánh giá Tổng hợp &amp; Lộ trình Khắc phục (AI)</div>'
        '<div style="background: #F8FAFC; border: 1px solid #E2E8F0; border-left: 4px solid #10B981; '
        'border-radius: 6px; padding: 16px; margin-bottom: 24px;">'
        f'<div style="font-size: 13px; color: #1E293B; line-height: 1.6;">{overview}</div>'
        f"{verdict_html}{actions_header}{actions_html}"
        "</div>"
    )
