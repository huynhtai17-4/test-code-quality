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
    "npm-audit": "dependency",
    "npm_audit": "dependency",
    "project_health": "health",
    "radon": "complexity",
    "pylint": "code_style",
    "flake8": "code_style",
    "multi_lang": "code_style",
    "malware_ast": "security",
}

_MUC_DO_HOP_LE = frozenset({"info", "low", "medium", "high", "critical"})


def nap_trong_so_tu_csdl() -> dict[str, float]:
    """Nạp bảng trọng số từ cơ sở dữ liệu và ánh xạ cả khóa chuẩn lẫn khóa cũ."""
    bang_trong_so: dict[str, float] = {}
    try:
        danh_sach_cau_hinh = config_repository.lay_tat_ca_cau_hinh(active_only=True)
        for muc in danh_sach_cau_hinh:
            khoa_tho = str(muc.get("metric_key", "")).strip().lower()
            khoa_chuan = WEIGHT_KEY_MAPPING.get(khoa_tho, khoa_tho)
            gia_tri_trong_so = float(muc.get("weight", 0.0))
            bang_trong_so[khoa_chuan] = bang_trong_so.get(khoa_chuan, 0.0) + gia_tri_trong_so
    except Exception as loi:  # pylint: disable=broad-exception-caught
        logger.warning("Không thể nạp trọng số từ CSDL (%s), dùng mặc định.", loi)
    return bang_trong_so


def chuyen_doi_loi_sang_csdl(raw_issues: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Chuyển đổi danh sách lỗi sang cấu trúc bảng issues (bao gồm code_snippet, remediation)."""
    danh_sach_loi_csdl: list[dict[str, Any]] = []

    for muc in raw_issues:
        muc_do_tho = str(muc.get("severity", "medium")).strip().lower()
        muc_do = muc_do_tho if muc_do_tho in _MUC_DO_HOP_LE else "medium"

        cong_cu = str(muc.get("tool") or "unknown").strip()
        duong_dan_tep = str(muc.get("file_path") or muc.get("file") or ".").replace("\\", "/")
        ma_quy_tac = muc.get("rule_code") or muc.get("test_id") or ""
        so_dong = muc.get("line_number")
        if so_dong is None and "line" in muc:
            so_dong = muc["line"]

        danh_muc = muc.get("category") or TOOL_CATEGORY_MAP.get(cong_cu, "quality")
        doan_ma = muc.get("code_snippet")
        huong_dan_sua = muc.get("remediation") or muc.get("recommendation")

        danh_sach_loi_csdl.append({
            "tool": cong_cu,
            "rule_code": ma_quy_tac,
            "severity": muc_do,
            "category": danh_muc,
            "file_path": duong_dan_tep,
            "line_number": so_dong,
            "column_number": muc.get("column_number"),
            "message": str(muc.get("message", "")),
            "code_snippet": str(doan_ma) if doan_ma else None,
            "remediation": str(huong_dan_sua) if huong_dan_sua else None,
            "status": muc.get("status", "open"),
            "note": muc.get("note"),
            "ai_analysis": muc.get("ai_analysis"),
            "ai_triage": muc.get("ai_triage"),
            "ai_patch": muc.get("ai_patch"),
        })
    return danh_sach_loi_csdl


def luu_ket_qua_phan_tich(
    project_id: int,
    aggregated: dict[str, Any],
    score_res: dict[str, Any],
    pylint_data: dict[str, Any],
) -> int:
    """Lưu trữ kết quả phiên quét và toàn bộ lỗi phát hiện được vào CSDL."""
    diem_tong = float(score_res["total_score"])
    xep_hang = str(score_res["grade"])
    diem_tieu_chi = score_res["criteria_scores"]
    phan_bo_muc_do = aggregated.get("severity_distribution", {})
    tong_so_tep = aggregated.get("total_files", len(aggregated.get("file_summary", [])))

    du_lieu_tom_tat = {
        "total_score": diem_tong,
        "quality_score": float(score_res.get("quality_score", diem_tong)),
        "security_score": float(score_res.get("security_score", diem_tong)),
        "grade": xep_hang,
        "criteria_scores": diem_tieu_chi,
        "severity_distribution": phan_bo_muc_do,
        "top_risk_files": aggregated.get("top_risk_files", []),
        "file_summary": aggregated.get("file_summary", []),
        "weights_used": score_res.get("weights_used", {}),
        "total_files": tong_so_tep,
        "total_loc": int(aggregated.get("total_loc", 0)),
        "total_issues": int(aggregated.get("total_issues_count", 0)),
        "languages": aggregated.get("languages", {}),
        "session_review": aggregated.get("session_review", {}),
    }
    chuoi_tom_tat_json = json.dumps(du_lieu_tom_tat, ensure_ascii=False)

    ma_phien = session_repository.tao_phien_quet(
        project_id=project_id,
        total_score=diem_tong,
        grade=xep_hang,
        summary=chuoi_tom_tat_json,
        status="completed",
    )

    chi_so_cap_nhat = {
        "total_files": tong_so_tep,
        "total_loc": int(aggregated.get("total_loc", 0)),
        "total_issues": int(aggregated.get("total_issues_count", 0)),
        "maintainability_index": diem_tieu_chi.get("complexity"),
        "pylint_score": (
            pylint_data.get("score")
            if pylint_data.get("score") is not None
            else pylint_data.get("pylint_score")
        ),
        "security_issues_count": (
            phan_bo_muc_do.get("Critical", 0) + phan_bo_muc_do.get("High", 0)
        ),
        "summary": chuoi_tom_tat_json,
    }
    chi_so_hop_le = {khoa: gia_tri for khoa, gia_tri in chi_so_cap_nhat.items() if gia_tri is not None}
    session_repository.cap_nhat_ket_qua_phien(
        session_id=ma_phien,
        total_score=diem_tong,
        grade=xep_hang,
        status="completed",
        metrics=chi_so_hop_le,
    )

    danh_sach_loi_csdl = chuyen_doi_loi_sang_csdl(aggregated.get("all_issues", []))
    if danh_sach_loi_csdl:
        issue_repository.them_nhieu_loi(ma_phien, danh_sach_loi_csdl)

    return ma_phien
