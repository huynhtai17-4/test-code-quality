"""Module điều phối quy trình phân tích mã nguồn và tổng hợp kết quả phân tích."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from backend.analyzer import aggregator, scoring, source_loader
from backend.analyzer.scanners import (
    analyze_bandit,
    analyze_malware,
    analyze_project_health,
    audit_dependencies,
    lint_flake8,
    lint_pylint,
    metrics_radon,
)
from backend.data.repository import project_repository
from backend.services import ai_service
from backend.services.analysis_persistence import (
    load_weights_from_db,
    persist_results,
)

logger = logging.getLogger(__name__)


def _detect_source_type(source_path: str) -> str:
    """Tự động suy đoán loại nguồn dựa trên đường dẫn hoặc liên kết."""
    clean_path = str(source_path).strip().lower()
    if clean_path.endswith(".zip"):
        return "zip"
    if clean_path.startswith(("http://", "https://", "git@")):
        return "github"
    return "local_dir"


def _run_analyzers(
    working_dir: Path,
) -> tuple[
    dict[str, Any],
    dict[str, Any],
    dict[str, Any],
    dict[str, Any],
    dict[str, Any],
    dict[str, Any],
    dict[str, Any],
]:
    """Thực thi 7 bộ quét mã nguồn tĩnh trên thư mục làm việc."""
    radon_data = metrics_radon.analyze_directory_metrics(working_dir)
    pylint_data = lint_pylint.analyze_pylint(working_dir)
    bandit_data = analyze_bandit(working_dir)
    audit_data = audit_dependencies(working_dir)
    health_data = analyze_project_health(working_dir)
    flake8_data = lint_flake8.analyze_flake8(working_dir)
    malware_data = analyze_malware(working_dir)
    return radon_data, pylint_data, bandit_data, audit_data, health_data, flake8_data, malware_data


def _perform_scan_and_aggregation(  # pylint: disable=too-many-locals
    working_dir: Path,
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    """Chạy quét các bộ công cụ, tổng hợp kết quả, tính điểm 6 tiêu chí và làm giàu AI."""
    (
        radon_data,
        pylint_data,
        bandit_data,
        audit_data,
        health_data,
        flake8_data,
        malware_data,
    ) = _run_analyzers(working_dir)

    aggregated = aggregator.aggregate_analysis_results(
        radon_data=radon_data,
        pylint_data=pylint_data,
        bandit_data=bandit_data,
        audit_data=audit_data,
        health_data=health_data,
        flake8_data=flake8_data,
        malware_data=malware_data,
        working_dir=working_dir,
    )

    weights = load_weights_from_db()
    criteria_scores = scoring.build_criteria_scores(
        radon_data=radon_data,
        bandit_data=bandit_data,
        pylint_data=pylint_data,
        health_data=health_data,
        audit_data=audit_data,
        malware_data=malware_data,
    )
    score_res = scoring.calculate_final_score(criteria_scores, weights)

    total_files = len(aggregated.get("file_summary", [])) or int(radon_data.get("total_files", 0))
    total_loc = int(radon_data.get("total_loc", 0))
    aggregated["total_files"] = total_files
    aggregated["total_loc"] = total_loc

    session_summary = {
        "total_score": float(score_res["total_score"]),
        "quality_score": float(score_res.get("quality_score", score_res["total_score"])),
        "security_score": float(score_res.get("security_score", score_res["total_score"])),
        "grade": str(score_res["grade"]),
        "criteria_scores": score_res["criteria_scores"],
        "severity_distribution": aggregated.get("severity_distribution", {}),
        "total_files": total_files,
        "total_loc": total_loc,
        "total_issues": int(aggregated.get("total_issues_count", 0)),
    }
    session_review, enriched_issues = ai_service.enrich_session_single_batch(
        session_summary=session_summary,
        issues=aggregated.get("all_issues", []),
    )
    aggregated["all_issues"] = enriched_issues
    aggregated["session_review"] = session_review

    return aggregated, score_res, pylint_data


def run_project_analysis(
    project_id: int,
    workspace_root: str | Path | None = None,
) -> dict[str, Any]:
    """Điều phối toàn bộ quy trình phân tích mã nguồn và lưu kết quả vào CSDL."""
    try:
        project = project_repository.get_project_by_id(project_id)
        if not project:
            return {"status": "error", "message": "Dự án không tồn tại"}

        source_path = project.get("source_path") or project.get("path") or ""
        source_type = project.get("source_type") or _detect_source_type(source_path)

        prep_res = source_loader.prepare_source(source_type, source_path, workspace_root)
        if prep_res.get("status") != "ok":
            return {
                "status": "error",
                "message": prep_res.get("message", "Lỗi chuẩn bị mã nguồn"),
            }

        working_dir = Path(prep_res["working_dir"]).resolve()
        cleanup_needed = bool(prep_res.get("cleanup_needed", False))

        try:
            aggregated, score_res, pylint_data = _perform_scan_and_aggregation(working_dir)
            session_id = persist_results(project_id, aggregated, score_res, pylint_data)

            return {
                "status": "ok",
                "session_id": session_id,
                "project_id": project_id,
                "total_score": float(score_res["total_score"]),
                "quality_score": float(score_res.get("quality_score", score_res["total_score"])),
                "security_score": float(score_res.get("security_score", score_res["total_score"])),
                "grade": str(score_res["grade"]),
                "criteria_scores": score_res["criteria_scores"],
                "severity_distribution": aggregated.get("severity_distribution", {}),
                "top_risk_files": aggregated.get("top_risk_files", []),
                "file_summary": aggregated.get("file_summary", []),
                "total_issues": int(aggregated.get("total_issues_count", 0)),
                "total_files": aggregated.get("total_files", len(aggregated.get("file_summary", []))),
                "total_loc": int(aggregated.get("total_loc", 0)),
                "session_review": aggregated.get("session_review", {}),
            }
        finally:
            if cleanup_needed and working_dir.exists():
                source_loader.cleanup_workspace(working_dir)
    except Exception as exc:  # pylint: disable=broad-exception-caught
        logger.exception("Lỗi trong quá trình phân tích dự án %s", project_id)
        return {"status": "error", "message": str(exc)}
