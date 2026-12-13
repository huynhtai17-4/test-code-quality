"""Hàm hỗ trợ phân tích dữ liệu phiên quét và lắp ráp báo cáo HTML cho AnalysisView."""

from __future__ import annotations

import json
from typing import Any

from frontend.reports.report_generator import tao_noi_dung_bao_cao_html
from frontend.utils.score_utils import tinh_hai_diem_thanh_phan, xep_loai_theo_diem


def phan_tich_chuoi_tom_tat(raw_summary: Any) -> dict[str, Any]:
    """Chuyển đổi trường summary (chuỗi JSON hoặc dict) thành từ điển an toàn."""
    if isinstance(raw_summary, str):
        try:
            parsed = json.loads(raw_summary)
            return parsed if isinstance(parsed, dict) else {}
        except (json.JSONDecodeError, TypeError):
            return {}
    return raw_summary if isinstance(raw_summary, dict) else {}


def _extract_criteria_scores(
    data: dict[str, Any],
    summary: dict[str, Any],
) -> dict[str, float]:
    """Trích xuất điểm 6 tiêu chí kiểm định với giá trị dự phòng cho dữ liệu cũ."""
    crit_scores = summary.get("criteria_scores") or data.get("criteria_scores")
    if isinstance(crit_scores, dict) and crit_scores:
        return {str(k): float(v or 0.0) for k, v in crit_scores.items()}

    sec_cnt = float(data.get("security_issues_count") or 0.0)
    return {
        "complexity": float(data.get("maintainability_index") or 0.0),
        "security": max(0.0, 100.0 - sec_cnt * 10) if sec_cnt else 100.0,
        "pylint": float(data.get("pylint_score") or 0.0) * 10.0,
        "health": 80.0,
        "dependency": 90.0,
        "malware": 100.0,
    }


def trich_xuat_chi_so_phien(data: dict[str, Any]) -> dict[str, Any]:
    """Chuẩn hóa toàn bộ chỉ số của một phiên phân tích để hiển thị lên giao diện."""
    summary = phan_tich_chuoi_tom_tat(data.get("summary"))
    total_score = float(data.get("total_score") or data.get("score") or 0.0)
    grade = str(data.get("grade") or xep_loai_theo_diem(total_score))
    crit_scores = _extract_criteria_scores(data, summary)

    quality_score, security_score = tinh_hai_diem_thanh_phan(
        crit_scores,
        summary.get("quality_score") or data.get("quality_score"),
        summary.get("security_score") or data.get("security_score"),
        total_score,
    )

    sev_dist = summary.get("severity_distribution") or data.get("severity_distribution") or {}
    all_files = (
        summary.get("file_summary")
        or summary.get("file_metrics")
        or data.get("file_summary")
        or data.get("file_metrics")
        or data.get("files")
        or []
    )
    total_files = (
        summary.get("total_files")
        or data.get("total_files")
        or data.get("files_count")
        or len(all_files)
    )
    total_loc = summary.get("total_loc") or data.get("total_loc") or data.get("loc")
    total_issues = (
        data.get("total_issues")
        or summary.get("total_issues")
        or data.get("total_issues_count")
        or (sum(int(v) for v in sev_dist.values()) if isinstance(sev_dist, dict) else 0)
    )
    top_files = summary.get("top_risk_files") or data.get("top_risk_files") or all_files[:5]
    session_review = summary.get("session_review") or data.get("session_review") or {}

    return {
        "session_id": data.get("id") or data.get("session_id"),
        "total_score": total_score,
        "grade": grade,
        "crit_scores": crit_scores,
        "quality_score": quality_score,
        "security_score": security_score,
        "sev_dist": sev_dist if isinstance(sev_dist, dict) else {},
        "total_files": total_files,
        "total_loc": total_loc,
        "total_issues": total_issues,
        "all_files": all_files if isinstance(all_files, list) else [],
        "top_files": top_files if isinstance(top_files, list) else [],
        "session_review": session_review if isinstance(session_review, dict) else {},
    }


def ghep_noi_bao_cao_html(  # pylint: disable=too-many-arguments,too-many-positional-arguments
    project_name: str,
    session_id: int | None,
    data: dict[str, Any],
    radar_b64: str,
    risk_b64: str,
    crit_high_issues: list[dict[str, Any]],
    display_stats: tuple[str, str, str],
) -> str:
    """Lắp ráp siêu dữ liệu phiên phân tích và sinh mã HTML báo cáo hoàn chỉnh."""
    summary = phan_tich_chuoi_tom_tat(data.get("summary"))
    metrics = trich_xuat_chi_so_phien(data)
    crit_scores = summary.get("criteria_scores") or metrics["crit_scores"]
    files_str, loc_str, issues_str = display_stats

    report_meta = {
        "project_name": project_name,
        "session_id": session_id,
        "total_score": metrics["total_score"],
        "grade": metrics["grade"],
        "quality_score": metrics["quality_score"],
        "security_score": metrics["security_score"],
        "sev_dist": metrics["sev_dist"],
        "files_text": files_str,
        "loc_text": loc_str,
        "issues_text": issues_str,
        "session_review": metrics["session_review"],
    }
    return tao_noi_dung_bao_cao_html(
        report_meta=report_meta,
        crit_scores=crit_scores,
        radar_b64=radar_b64,
        risk_b64=risk_b64,
        crit_high_issues=crit_high_issues,
    )
