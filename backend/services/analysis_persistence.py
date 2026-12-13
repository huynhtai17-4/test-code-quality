"""Module phụ trách nạp trọng số, chuẩn hóa bản ghi lỗi và lưu kết quả phân tích vào CSDL."""

from __future__ import annotations

import json
import logging
from typing import Any

from backend.data.repository import (
    config_repository,
    issue_repository,
    session_repository,
)

logger = logging.getLogger(__name__)

WEIGHT_KEY_MAPPING: dict[str, str] = {
    "complexity": "complexity",
    "maintainability": "complexity",
    "radon_mi": "complexity",
    "radon_cc": "complexity",
    "security": "security",
    "bandit": "security",
    "pylint": "pylint",
    "code_style": "pylint",
    "health": "health",
    "project_health": "health",
    "dependency": "dependency",
    "pip_audit": "dependency",
    "pip-audit": "dependency",
    "malware": "malware",
    "malware_ast": "malware",
}

TOOL_CATEGORY_MAP: dict[str, str] = {
    "bandit": "security",
    "pip-audit": "dependency",
    "project_health": "health",
    "radon": "complexity",
    "pylint": "code_style",
    "flake8": "code_style",
    "malware_ast": "security",
}

_VALID_SEVERITIES = frozenset({"info", "low", "medium", "high", "critical"})


def nap_trong_so_tu_csdl() -> dict[str, float]:
    """Nạp bảng trọng số từ cơ sở dữ liệu và ánh xạ cả khóa chuẩn lẫn khóa cũ."""
    weights: dict[str, float] = {}
    try:
        configs = config_repository.lay_tat_ca_cau_hinh(active_only=True)
        for item in configs:
            raw_key = str(item.get("metric_key", "")).strip().lower()
            target_key = WEIGHT_KEY_MAPPING.get(raw_key, raw_key)
            weight_val = float(item.get("weight", 0.0))
            weights[target_key] = weights.get(target_key, 0.0) + weight_val
    except Exception as exc:  # pylint: disable=broad-exception-caught
        logger.warning("Không thể nạp trọng số từ CSDL (%s), dùng mặc định.", exc)
    return weights


def chuyen_doi_loi_sang_csdl(raw_issues: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Chuyển đổi danh sách lỗi sang cấu trúc bảng issues (bao gồm code_snippet, remediation)."""
    db_issues: list[dict[str, Any]] = []

    for item in raw_issues:
        raw_sev = str(item.get("severity", "medium")).strip().lower()
        severity = raw_sev if raw_sev in _VALID_SEVERITIES else "medium"

        tool = str(item.get("tool") or "unknown").strip()
        file_path = str(item.get("file_path") or item.get("file") or ".").replace("\\", "/")
        rule_code = item.get("rule_code") or item.get("test_id") or ""
        line_no = item.get("line_number")
        if line_no is None and "line" in item:
            line_no = item["line"]

        category = item.get("category") or TOOL_CATEGORY_MAP.get(tool, "quality")
        snippet = item.get("code_snippet")
        remediation = item.get("remediation") or item.get("recommendation")

        db_issues.append({
            "tool": tool,
            "rule_code": rule_code,
            "severity": severity,
            "category": category,
            "file_path": file_path,
            "line_number": line_no,
            "column_number": item.get("column_number"),
            "message": str(item.get("message", "")),
            "code_snippet": str(snippet) if snippet else None,
            "remediation": str(remediation) if remediation else None,
            "status": item.get("status", "open"),
            "note": item.get("note"),
            "ai_analysis": item.get("ai_analysis"),
            "ai_triage": item.get("ai_triage"),
            "ai_patch": item.get("ai_patch"),
        })
    return db_issues


def luu_ket_qua_phan_tich(
    project_id: int,
    aggregated: dict[str, Any],
    score_res: dict[str, Any],
    pylint_data: dict[str, Any],
) -> int:
    """Lưu trữ kết quả phiên quét và toàn bộ lỗi phát hiện được vào CSDL."""
    total_score = float(score_res["total_score"])
    grade = str(score_res["grade"])
    criteria = score_res["criteria_scores"]
    severity_dist = aggregated.get("severity_distribution", {})
    total_files = aggregated.get("total_files", len(aggregated.get("file_summary", [])))

    summary_payload = {
        "total_score": total_score,
        "quality_score": float(score_res.get("quality_score", total_score)),
        "security_score": float(score_res.get("security_score", total_score)),
        "grade": grade,
        "criteria_scores": criteria,
        "severity_distribution": severity_dist,
        "top_risk_files": aggregated.get("top_risk_files", []),
        "file_summary": aggregated.get("file_summary", []),
        "weights_used": score_res.get("weights_used", {}),
        "total_files": total_files,
        "total_loc": int(aggregated.get("total_loc", 0)),
        "total_issues": int(aggregated.get("total_issues_count", 0)),
        "session_review": aggregated.get("session_review", {}),
    }
    summary_json = json.dumps(summary_payload, ensure_ascii=False)

    session_id = session_repository.tao_phien_quet(
        project_id=project_id,
        total_score=total_score,
        grade=grade,
        summary=summary_json,
        status="completed",
    )

    metric_update = {
        "total_files": total_files,
        "total_loc": int(aggregated.get("total_loc", 0)),
        "total_issues": int(aggregated.get("total_issues_count", 0)),
        "maintainability_index": criteria.get("complexity"),
        "pylint_score": pylint_data.get("score") or pylint_data.get("pylint_score"),
        "security_issues_count": (
            severity_dist.get("Critical", 0) + severity_dist.get("High", 0)
        ),
        "summary": summary_json,
    }
    valid_metrics = {k: v for k, v in metric_update.items() if v is not None}
    session_repository.cap_nhat_ket_qua_phien(
        session_id=session_id,
        total_score=total_score,
        grade=grade,
        status="completed",
        metrics=valid_metrics,
    )

    db_issues = chuyen_doi_loi_sang_csdl(aggregated.get("all_issues", []))
    if db_issues:
        issue_repository.bulk_create_issues(session_id, db_issues)

    return session_id
