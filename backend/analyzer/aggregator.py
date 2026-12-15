"""Module hợp nhất và phân tích tổng hợp kết quả chất lượng mã nguồn bằng Pandas."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from backend.analyzer.scanners.malware_ast import trich_xuat_doan_ma

_MUC_DO_HOP_LE = ("Critical", "High", "Medium", "Low")
_BANG_ANH_XA_MUC_DO = {
    "CRITICAL": "Critical",
    "HIGH": "High",
    "MEDIUM": "Medium",
    "LOW": "Low",
    "INFO": "Low",
}


def _chuan_hoa_danh_sach_loi(
    *cac_danh_sach_loi: list[dict[str, Any]],
    thu_muc_lam_viec: Path | str | None = None,
) -> pd.DataFrame:
    """Gom toàn bộ issues vào một danh sách phẳng và nạp vào pandas.DataFrame."""
    danh_sach_dong: list[dict[str, Any]] = []

    for ds_loi in cac_danh_sach_loi:
        for muc in ds_loi:
            if not isinstance(muc, dict):
                continue
            muc_do_tho = str(muc.get("severity", "Low")).strip().upper()
            muc_do_chuan = _BANG_ANH_XA_MUC_DO.get(muc_do_tho, "Low")

            tep_tho = str(muc.get("file", "")).replace("\\", "/")
            dong_tho = muc.get("line")
            try:
                so_dong = int(dong_tho) if dong_tho is not None else 0
            except (ValueError, TypeError):
                so_dong = 0

            huong_dan_sua = str(muc.get("remediation") or muc.get("recommendation") or "")
            doan_ma = str(muc.get("code_snippet") or "")
            if not doan_ma and so_dong > 0 and thu_muc_lam_viec:
                duong_dan_tep = Path(thu_muc_lam_viec) / tep_tho
                doan_ma = trich_xuat_doan_ma(duong_dan_tep, so_dong)

            danh_sach_dong.append({
                "file": tep_tho,
                "line": so_dong,
                "tool": str(muc.get("tool", "unknown")),
                "severity": muc_do_chuan,
                "message": str(muc.get("message", "")),
                "test_id": str(muc.get("test_id") or muc.get("rule_code") or ""),
                "category": str(muc.get("category") or ""),
                "remediation": huong_dan_sua,
                "code_snippet": doan_ma,
            })

    cac_cot = [
        "file",
        "line",
        "tool",
        "severity",
        "message",
        "test_id",
        "category",
        "remediation",
        "code_snippet",
    ]
    if not danh_sach_dong:
        return pd.DataFrame(columns=cac_cot)
    return pd.DataFrame(danh_sach_dong, columns=cac_cot)


def _thong_ke_phan_bo_muc_do(bang_loi: pd.DataFrame) -> dict[str, int]:
    """Sử dụng Pandas tính phân bố số lượng lỗi theo 4 mức độ nghiêm trọng."""
    bo_dem: dict[str, int] = {muc_do: 0 for muc_do in _MUC_DO_HOP_LE}
    if not bang_loi.empty and "severity" in bang_loi.columns:
        chuoi_thong_ke = bang_loi["severity"].value_counts()
        for muc_do in _MUC_DO_HOP_LE:
            bo_dem[muc_do] = int(chuoi_thong_ke.get(muc_do, 0))
    return bo_dem


def _trich_xuat_dong_chi_so_tep(
    du_lieu_tep: dict[str, Any] | None,
    tep_da_co: set[str],
) -> list[dict[str, Any]]:
    """Trích xuất danh sách bản ghi cc/mi từ trường files của một scanner và chống trùng lặp."""
    if not du_lieu_tep or not isinstance(du_lieu_tep, dict):
        return []

    cac_dong: list[dict[str, Any]] = []
    thong_tin_tep = du_lieu_tep.get("files")

    if isinstance(thong_tin_tep, list):
        for muc in thong_tin_tep:
            if not isinstance(muc, dict) or "file" not in muc:
                continue
            ten_tep = str(muc["file"]).replace("\\", "/")
            if not ten_tep or ten_tep in tep_da_co:
                continue
            tep_da_co.add(ten_tep)
            cc_val = muc.get("cc") if muc.get("cc") is not None else muc.get("complexity")
            mi_val = muc.get("mi") if muc.get("mi") is not None else muc.get("maintainability_index")
            cac_dong.append({"file": ten_tep, "cc": cc_val, "mi": mi_val})
    elif isinstance(thong_tin_tep, dict):
        for ten_tep_tho, chi_so in thong_tin_tep.items():
            if not isinstance(chi_so, dict):
                continue
            ten_tep = str(ten_tep_tho).replace("\\", "/")
            if not ten_tep or ten_tep in tep_da_co:
                continue
            tep_da_co.add(ten_tep)
            cc_val = chi_so.get("cc") if chi_so.get("cc") is not None else chi_so.get("complexity")
            mi_val = chi_so.get("mi") if chi_so.get("mi") is not None else chi_so.get("maintainability_index")
            cac_dong.append({"file": ten_tep, "cc": cc_val, "mi": mi_val})

    return cac_dong


def _trich_xuat_bang_chi_so_radon(
    du_lieu_radon: dict[str, Any],
    du_lieu_da_ngon_ngu: dict[str, Any] | None = None,
) -> pd.DataFrame:
    """Trích xuất và gộp chỉ số cc và mi từ Radon và bộ quét đa ngôn ngữ thành DataFrame."""
    tep_da_co: set[str] = set()
    cac_dong = _trich_xuat_dong_chi_so_tep(du_lieu_radon, tep_da_co)
    cac_dong.extend(_trich_xuat_dong_chi_so_tep(du_lieu_da_ngon_ngu, tep_da_co))

    if not cac_dong:
        return pd.DataFrame(columns=["file", "cc", "mi"])
    return pd.DataFrame(cac_dong)


def _lam_sach_ban_ghi_pandas(bang_du_lieu: pd.DataFrame) -> list[dict[str, Any]]:
    """Chuyển đổi DataFrame sang list[dict], thay thế các giá trị NaN bằng None."""
    return [
        {khoa: (None if pd.isna(gia_tri) else gia_tri) for khoa, gia_tri in dong.items()}
        for dong in bang_du_lieu.to_dict(orient="records")
    ]


def _tong_hop_loi_theo_tep(
    bang_loi: pd.DataFrame,
    bang_radon: pd.DataFrame,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Nhóm theo file, ghép nối chỉ số Radon và trích xuất danh sách Top rủi ro."""
    cac_cot_dem = ["total_issues", "critical_count", "high_count", "medium_count", "low_count"]

    if bang_loi.empty:
        if bang_radon.empty:
            return [], []
        bang_goc = bang_radon.copy()
        for cot in cac_cot_dem:
            bang_goc[cot] = 0
    else:
        tong_theo_tep = bang_loi.groupby("file").size().reset_index(name="total_issues")
        bang_cheo = (
            pd.crosstab(bang_loi["file"], bang_loi["severity"])
            .reindex(columns=list(_MUC_DO_HOP_LE), fill_value=0)
            .reset_index()
            .rename(columns={
                "Critical": "critical_count",
                "High": "high_count",
                "Medium": "medium_count",
                "Low": "low_count",
            })
        )
        thong_ke = pd.merge(tong_theo_tep, bang_cheo, on="file", how="left")
        if not bang_radon.empty:
            bang_goc = pd.merge(thong_ke, bang_radon, on="file", how="outer")
        else:
            bang_goc = thong_ke.copy()
            bang_goc["cc"] = None
            bang_goc["mi"] = None

    for cot in cac_cot_dem:
        if cot in bang_goc.columns:
            bang_goc[cot] = bang_goc[cot].fillna(0).astype(int)
        else:
            bang_goc[cot] = 0

    bang_sap_xep = bang_goc.sort_values(
        by=["critical_count", "high_count", "total_issues"],
        ascending=[False, False, False],
    )
    top_5_rui_ro = bang_sap_xep.head(5).copy()

    return _lam_sach_ban_ghi_pandas(bang_sap_xep), _lam_sach_ban_ghi_pandas(top_5_rui_ro)


def tong_hop_ket_qua_phan_tich(  # pylint: disable=too-many-arguments,too-many-positional-arguments
    radon_data: dict[str, Any],
    pylint_data: dict[str, Any],
    bandit_data: dict[str, Any],
    audit_data: dict[str, Any],
    health_data: dict[str, Any],
    flake8_data: dict[str, Any] | None = None,
    malware_data: dict[str, Any] | None = None,
    working_dir: Path | str | None = None,
    multi_lang_data: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Hợp nhất và phân tích kết quả từ các module phân tích bằng Pandas.

    Args:
        radon_data: Kết quả đo độ phức tạp và chỉ số bảo trì từ Radon.
        pylint_data: Kết quả phân tích tĩnh và linting từ Pylint.
        bandit_data: Kết quả quét lỗ hổng bảo mật từ Bandit.
        audit_data: Kết quả kiểm tra CVE phụ thuộc từ Pip-audit.
        health_data: Kết quả kiểm tra sức khỏe và cấu trúc dự án.
        flake8_data: Kết quả phân tích phong cách PEP 8 từ Flake8 (tùy chọn).
        malware_data: Kết quả quét mã độc AST tĩnh (tùy chọn).
        working_dir: Thư mục nguồn để trích xuất code snippet (tùy chọn).
        multi_lang_data: Kết quả quét mã nguồn đa ngôn ngữ (tùy chọn).

    Returns:
        dict tổng hợp thống kê mức độ nghiêm trọng, file summary và top rủi ro.
    """
    cac_danh_sach_loi = [
        nguon.get("issues", [])
        for nguon in (
            pylint_data,
            bandit_data,
            audit_data,
            health_data,
            radon_data,
            flake8_data,
            malware_data,
            multi_lang_data,
        )
        if isinstance(nguon, dict)
    ]

    bang_loi = _chuan_hoa_danh_sach_loi(*cac_danh_sach_loi, thu_muc_lam_viec=working_dir)
    bang_radon = _trich_xuat_bang_chi_so_radon(radon_data, multi_lang_data)
    tong_hop_tep, tep_rui_ro_cao = _tong_hop_loi_theo_tep(bang_loi, bang_radon)
    tat_ca_loi = bang_loi.to_dict(orient="records") if not bang_loi.empty else []

    return {
        "status": "ok",
        "total_issues_count": len(tat_ca_loi),
        "all_issues": tat_ca_loi,
        "severity_distribution": _thong_ke_phan_bo_muc_do(bang_loi),
        "file_summary": tong_hop_tep,
        "top_risk_files": tep_rui_ro_cao,
    }
