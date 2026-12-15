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
            du_lieu_phan_tich = json.loads(raw_summary)
            return du_lieu_phan_tich if isinstance(du_lieu_phan_tich, dict) else {}
        except (json.JSONDecodeError, TypeError):
            return {}
    return raw_summary if isinstance(raw_summary, dict) else {}


def _lay_gia_tri_khong_none(*cac_gia_tri: Any) -> Any:
    """Trả về giá trị đầu tiên khác None để bảo toàn số 0 hợp lệ."""
    for gia_tri in cac_gia_tri:
        if gia_tri is not None:
            return gia_tri
    return None


def _trich_xuat_diem_tieu_chi(
    du_lieu: dict[str, Any],
    tom_tat: dict[str, Any],
) -> dict[str, float]:
    """Trích xuất điểm 6 tiêu chí kiểm định với giá trị dự phòng cho dữ liệu cũ."""
    diem_tieu_chi = tom_tat.get("criteria_scores") or du_lieu.get("criteria_scores")
    if isinstance(diem_tieu_chi, dict) and diem_tieu_chi:
        return {str(khoa): float(gia_tri or 0.0) for khoa, gia_tri in diem_tieu_chi.items()}

    so_loi_bao_mat = float(du_lieu.get("security_issues_count") or 0.0)
    return {
        "complexity": float(du_lieu.get("maintainability_index") or 0.0),
        "security": max(0.0, 100.0 - so_loi_bao_mat * 10) if so_loi_bao_mat else 100.0,
        "pylint": float(du_lieu.get("pylint_score") or 0.0) * 10.0,
        "health": 80.0,
        "dependency": 90.0,
        "malware": 100.0,
    }


def trich_xuat_chi_so_phien(data: dict[str, Any]) -> dict[str, Any]:
    """Chuẩn hóa toàn bộ chỉ số của một phiên phân tích để hiển thị lên giao diện."""
    tom_tat = phan_tich_chuoi_tom_tat(data.get("summary"))
    tong_diem = float(data.get("total_score") or data.get("score") or 0.0)
    xep_loai = str(data.get("grade") or xep_loai_theo_diem(tong_diem))
    diem_tieu_chi = _trich_xuat_diem_tieu_chi(data, tom_tat)

    diem_chat_luong, diem_bao_mat = tinh_hai_diem_thanh_phan(
        diem_tieu_chi,
        tom_tat.get("quality_score") or data.get("quality_score"),
        tom_tat.get("security_score") or data.get("security_score"),
        tong_diem,
    )

    phan_bo_muc_do = (
        tom_tat.get("severity_distribution") or data.get("severity_distribution") or {}
    )
    tat_ca_tep = (
        tom_tat.get("file_summary")
        or tom_tat.get("file_metrics")
        or data.get("file_summary")
        or data.get("file_metrics")
        or data.get("files")
        or []
    )
    tong_so_tep = _lay_gia_tri_khong_none(
        tom_tat.get("total_files"),
        data.get("total_files"),
        data.get("files_count"),
        len(tat_ca_tep),
    )
    tong_so_dong = _lay_gia_tri_khong_none(
        tom_tat.get("total_loc"),
        data.get("total_loc"),
        data.get("loc"),
    )
    tong_so_loi = _lay_gia_tri_khong_none(
        data.get("total_issues"),
        tom_tat.get("total_issues"),
        data.get("total_issues_count"),
        sum(int(gia_tri) for gia_tri in phan_bo_muc_do.values()) if isinstance(phan_bo_muc_do, dict) else 0,
    )
    top_tep = tom_tat.get("top_risk_files") or data.get("top_risk_files") or tat_ca_tep[:5]
    nhan_xet_phien = tom_tat.get("session_review") or data.get("session_review") or {}

    return {
        "session_id": data.get("id") or data.get("session_id"),
        "total_score": tong_diem,
        "grade": xep_loai,
        "crit_scores": diem_tieu_chi,
        "quality_score": diem_chat_luong,
        "security_score": diem_bao_mat,
        "sev_dist": phan_bo_muc_do if isinstance(phan_bo_muc_do, dict) else {},
        "total_files": tong_so_tep,
        "total_loc": tong_so_dong,
        "total_issues": tong_so_loi,
        "all_files": tat_ca_tep if isinstance(tat_ca_tep, list) else [],
        "top_files": top_tep if isinstance(top_tep, list) else [],
        "session_review": nhan_xet_phien if isinstance(nhan_xet_phien, dict) else {},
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
    tom_tat = phan_tich_chuoi_tom_tat(data.get("summary"))
    chi_so = trich_xuat_chi_so_phien(data)
    diem_tieu_chi = tom_tat.get("criteria_scores") or chi_so["crit_scores"]
    chuoi_tep, chuoi_dong, chuoi_loi = display_stats

    sieu_du_lieu_bao_cao = {
        "project_name": project_name,
        "session_id": session_id,
        "total_score": chi_so["total_score"],
        "grade": chi_so["grade"],
        "quality_score": chi_so["quality_score"],
        "security_score": chi_so["security_score"],
        "sev_dist": chi_so["sev_dist"],
        "files_text": chuoi_tep,
        "loc_text": chuoi_dong,
        "issues_text": chuoi_loi,
        "session_review": chi_so["session_review"],
    }
    return tao_noi_dung_bao_cao_html(
        report_meta=sieu_du_lieu_bao_cao,
        crit_scores=diem_tieu_chi,
        radar_b64=radar_b64,
        risk_b64=risk_b64,
        crit_high_issues=crit_high_issues,
    )
