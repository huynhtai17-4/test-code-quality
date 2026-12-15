"""Module điều phối quy trình phân tích mã nguồn và tổng hợp kết quả phân tích."""

from __future__ import annotations

import concurrent.futures
import logging
from pathlib import Path
from typing import Any

from backend.analyzer import aggregator, scoring, source_loader
from backend.analyzer.scanners import (
    quet_bao_mat_bandit,
    phan_tich_da_ngon_ngu,
    phan_tich_ma_doc,
    phan_tich_suc_khoe_du_an,
    kiem_tra_lo_hong_thu_vien,
    lint_flake8,
    lint_pylint,
    metrics_radon,
)
from backend.data.repository import project_repository
from backend.services import ai_service
from backend.services.analysis_persistence import (
    nap_trong_so_tu_csdl,
    luu_ket_qua_phan_tich,
)

logger = logging.getLogger(__name__)


def _nhan_dien_loai_nguon(duong_dan_nguon: str) -> str:
    """Tự động suy đoán loại nguồn dựa trên đường dẫn hoặc liên kết."""
    duong_dan_chuan = str(duong_dan_nguon).strip().lower()
    if duong_dan_chuan.endswith(".zip"):
        return "zip"
    if duong_dan_chuan.startswith(("http://", "https://", "git@")):
        return "github"
    return "local_dir"


def _chay_8_bo_quet(
    thu_muc_lam_viec: Path,
) -> tuple[
    dict[str, Any],
    dict[str, Any],
    dict[str, Any],
    dict[str, Any],
    dict[str, Any],
    dict[str, Any],
    dict[str, Any],
    dict[str, Any],
]:
    """Thực thi song song 8 bộ quét mã nguồn tĩnh trên thư mục làm việc."""
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as bo_thuc_thi:
        danh_sach_tac_vu = [
            bo_thuc_thi.submit(bo_quet, thu_muc_lam_viec)
            for bo_quet in (
                metrics_radon.phan_tich_chi_so_thu_muc,
                lint_pylint.kiem_tra_chuan_pylint,
                quet_bao_mat_bandit,
                kiem_tra_lo_hong_thu_vien,
                phan_tich_suc_khoe_du_an,
                lint_flake8.kiem_tra_chuan_flake8,
                phan_tich_ma_doc,
                phan_tich_da_ngon_ngu,
            )
        ]
        return (
            danh_sach_tac_vu[0].result(),
            danh_sach_tac_vu[1].result(),
            danh_sach_tac_vu[2].result(),
            danh_sach_tac_vu[3].result(),
            danh_sach_tac_vu[4].result(),
            danh_sach_tac_vu[5].result(),
            danh_sach_tac_vu[6].result(),
            danh_sach_tac_vu[7].result(),
        )


def _tong_hop_ngon_ngu(
    so_tep_python: int,
    du_lieu_da_ngon_ngu: dict[str, Any],
) -> dict[str, int]:
    """Tổng hợp số lượng tệp theo ngôn ngữ từ Radon (Python) và bộ quét đa ngôn ngữ."""
    phan_bo: dict[str, int] = {}
    if so_tep_python > 0:
        phan_bo["Python"] = so_tep_python
    for ngon_ngu, so_luong in (du_lieu_da_ngon_ngu.get("languages") or {}).items():
        try:
            so_luong_int = int(so_luong)
        except (ValueError, TypeError):
            continue
        if so_luong_int > 0:
            ten_ngon_ngu = str(ngon_ngu)
            phan_bo[ten_ngon_ngu] = phan_bo.get(ten_ngon_ngu, 0) + so_luong_int
    return phan_bo


def _thuc_hien_quet_va_tong_hop(  # pylint: disable=too-many-locals
    thu_muc_lam_viec: Path,
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    """Chạy quét các bộ công cụ, tổng hợp kết quả, tính điểm 6 tiêu chí và làm giàu AI."""
    # Bước 1: Chạy song song 8 bộ quét tĩnh (Radon, Pylint, Bandit, Pip-audit, Health, Flake8, Malware AST, Multi-lang)
    (
        du_lieu_radon,
        du_lieu_pylint,
        du_lieu_bandit,
        du_lieu_kiem_tra_goi,
        du_lieu_suc_khoe,
        du_lieu_flake8,
        du_lieu_ma_doc,
        du_lieu_da_ngon_ngu,
    ) = _chay_8_bo_quet(thu_muc_lam_viec)

    # Bước 2: Gom nhóm dữ liệu theo từng tệp tin và thống kê phân bổ lỗi bằng Pandas
    ket_qua_tong_hop = aggregator.tong_hop_ket_qua_phan_tich(
        radon_data=du_lieu_radon,
        pylint_data=du_lieu_pylint,
        bandit_data=du_lieu_bandit,
        audit_data=du_lieu_kiem_tra_goi,
        health_data=du_lieu_suc_khoe,
        flake8_data=du_lieu_flake8,
        malware_data=du_lieu_ma_doc,
        working_dir=thu_muc_lam_viec,
        multi_lang_data=du_lieu_da_ngon_ngu,
    )

    # Bước 3: Nạp trọng số từ CSDL và tính điểm 6 tiêu chí + điểm tổng kết bằng NumPy
    bang_trong_so = nap_trong_so_tu_csdl()
    diem_6_tieu_chi = scoring.xay_dung_diem_6_tieu_chi(
        radon_data=du_lieu_radon,
        bandit_data=du_lieu_bandit,
        pylint_data=du_lieu_pylint,
        health_data=du_lieu_suc_khoe,
        audit_data=du_lieu_kiem_tra_goi,
        malware_data=du_lieu_ma_doc,
        multi_lang_data=du_lieu_da_ngon_ngu,
    )
    ket_qua_diem = scoring.tinh_diem_tong_ket(diem_6_tieu_chi, bang_trong_so)

    so_tep_python = int(du_lieu_radon.get("total_files", 0) or 0)
    so_tep_da_ngon_ngu = int(du_lieu_da_ngon_ngu.get("total_files", 0) or 0)
    tong_so_tep = so_tep_python + so_tep_da_ngon_ngu
    if tong_so_tep == 0:
        cac_tep_thuc = {
            str(loi.get("file", "")).strip()
            for loi in ket_qua_tong_hop.get("all_issues", [])
            if isinstance(loi, dict)
            and str(loi.get("tool", "")).strip().lower() != "project_health"
            and str(loi.get("file", "")).strip() not in ("", ".")
        }
        tong_so_tep = len(cac_tep_thuc)

    tong_so_dong_ma = (
        int(du_lieu_radon.get("total_loc", 0) or 0)
        + int(du_lieu_da_ngon_ngu.get("total_loc", 0) or 0)
    )
    phan_bo_ngon_ngu = _tong_hop_ngon_ngu(so_tep_python, du_lieu_da_ngon_ngu)

    ket_qua_tong_hop["total_files"] = tong_so_tep
    ket_qua_tong_hop["total_loc"] = tong_so_dong_ma
    ket_qua_tong_hop["languages"] = phan_bo_ngon_ngu

    tom_tat_phien = {
        "total_score": float(ket_qua_diem["total_score"]),
        "quality_score": float(ket_qua_diem.get("quality_score", ket_qua_diem["total_score"])),
        "security_score": float(ket_qua_diem.get("security_score", ket_qua_diem["total_score"])),
        "grade": str(ket_qua_diem["grade"]),
        "criteria_scores": ket_qua_diem["criteria_scores"],
        "severity_distribution": ket_qua_tong_hop.get("severity_distribution", {}),
        "total_files": tong_so_tep,
        "total_loc": tong_so_dong_ma,
        "total_issues": int(ket_qua_tong_hop.get("total_issues_count", 0)),
        "languages": phan_bo_ngon_ngu,
    }
    # Bước 4: Gửi tóm tắt phiên sang DeepSeek AI (1 batch) hoặc fallback heuristic nếu AI tắt
    nhan_dinh_phien, danh_sach_loi_da_bo_sung = ai_service.danh_gia_ai_toan_phien(
        session_summary=tom_tat_phien,
        issues=ket_qua_tong_hop.get("all_issues", []),
    )
    ket_qua_tong_hop["all_issues"] = danh_sach_loi_da_bo_sung
    ket_qua_tong_hop["session_review"] = nhan_dinh_phien

    return ket_qua_tong_hop, ket_qua_diem, du_lieu_pylint


def chay_phan_tich_du_an(
    project_id: int,
    workspace_root: str | Path | None = None,
) -> dict[str, Any]:
    """Điều phối toàn bộ quy trình phân tích mã nguồn và lưu kết quả vào CSDL."""
    try:
        du_an = project_repository.lay_du_an_theo_id(project_id)
        if not du_an:
            return {"status": "error", "message": "Dự án không tồn tại"}

        duong_dan_nguon = du_an.get("source_path") or du_an.get("path") or ""
        loai_nguon = du_an.get("source_type") or _nhan_dien_loai_nguon(duong_dan_nguon)

        ket_qua_chuan_bi = source_loader.chuan_bi_ma_nguon(loai_nguon, duong_dan_nguon, workspace_root)
        if ket_qua_chuan_bi.get("status") != "ok":
            return {
                "status": "error",
                "message": ket_qua_chuan_bi.get("message", "Lỗi chuẩn bị mã nguồn"),
            }

        thu_muc_lam_viec = Path(ket_qua_chuan_bi["working_dir"]).resolve()
        can_don_dep = bool(ket_qua_chuan_bi.get("cleanup_needed", False))

        try:
            # Quét mã nguồn và lưu kết quả phiên + toàn bộ lỗi vào MySQL
            ket_qua_tong_hop, ket_qua_diem, du_lieu_pylint = _thuc_hien_quet_va_tong_hop(thu_muc_lam_viec)
            ma_phien = luu_ket_qua_phan_tich(project_id, ket_qua_tong_hop, ket_qua_diem, du_lieu_pylint)

            return {
                "status": "ok",
                "session_id": ma_phien,
                "project_id": project_id,
                "total_score": float(ket_qua_diem["total_score"]),
                "quality_score": float(ket_qua_diem.get("quality_score", ket_qua_diem["total_score"])),
                "security_score": float(ket_qua_diem.get("security_score", ket_qua_diem["total_score"])),
                "grade": str(ket_qua_diem["grade"]),
                "criteria_scores": ket_qua_diem["criteria_scores"],
                "severity_distribution": ket_qua_tong_hop.get("severity_distribution", {}),
                "top_risk_files": ket_qua_tong_hop.get("top_risk_files", []),
                "file_summary": ket_qua_tong_hop.get("file_summary", []),
                "total_issues": int(ket_qua_tong_hop.get("total_issues_count", 0)),
                "total_files": ket_qua_tong_hop.get(
                    "total_files",
                    len(ket_qua_tong_hop.get("file_summary", [])),
                ),
                "total_loc": int(ket_qua_tong_hop.get("total_loc", 0)),
                "languages": ket_qua_tong_hop.get("languages", {}),
                "session_review": ket_qua_tong_hop.get("session_review", {}),
            }
        finally:
            if can_don_dep and thu_muc_lam_viec.exists():
                source_loader.don_dep_thu_muc_tam(thu_muc_lam_viec)
    except Exception as loi:  # pylint: disable=broad-exception-caught
        logger.exception("Lỗi trong quá trình phân tích dự án %s", project_id)
        return {"status": "error", "message": str(loi)}
