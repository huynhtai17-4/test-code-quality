"""Module tính điểm chất lượng mã nguồn và xếp loại sử dụng NumPy."""

from __future__ import annotations

from typing import Any

import numpy as np

CRITERIA_KEYS = ("complexity", "security", "pylint", "health", "dependency", "malware")
QUALITY_KEYS = ("complexity", "pylint", "health")
SECURITY_KEYS = ("security", "dependency", "malware")

DEFAULT_WEIGHTS: dict[str, float] = {
    "complexity": 0.20,
    "security": 0.20,
    "pylint": 0.15,
    "health": 0.15,
    "dependency": 0.15,
    "malware": 0.15,
}

PENALTY_COEFFICIENTS = np.array([10.0, 5.0, 2.0, 0.5], dtype=float)
SEVERITY_ORDER = ("Critical", "High", "Medium", "Low")


def tinh_diem_bao_mat(severity_counts: dict[str, int]) -> float:
    """Tính điểm bảo mật (0.0 - 100.0) dựa trên vector nhân vô hướng hệ số phạt của NumPy.

    Công thức: max(0.0, 100.0 - (10*Critical + 5*High + 2*Medium + 0.5*Low))
    """
    bo_dem = np.array(
        [max(0, int(severity_counts.get(muc_do, 0))) for muc_do in SEVERITY_ORDER],
        dtype=float,
    )
    diem_phat = float(np.dot(bo_dem, PENALTY_COEFFICIENTS))
    return float(np.clip(100.0 - diem_phat, 0.0, 100.0))


def tinh_diem_thu_vien(dependency_counts: dict[str, int]) -> float:
    """Tính điểm phụ thuộc (0.0 - 100.0) dựa trên trừ lùi các lỗ hổng CVE."""
    return tinh_diem_bao_mat(dependency_counts)


def tinh_diem_ma_doc(malware_counts: dict[str, int]) -> float:
    """Tính điểm phát hiện mã độc AST (0.0 - 100.0) dựa trên trừ lùi hệ số phạt NumPy."""
    return tinh_diem_bao_mat(malware_counts)


def xep_loai_diem(score: float) -> str:
    """Xếp loại chất lượng mã nguồn dựa trên thang điểm tổng kết (A, B, C, D, F).

    A >= 90.0, B >= 75.0, C >= 60.0, D >= 40.0, còn lại F.
    """
    diem_gioi_han = float(np.clip(score, 0.0, 100.0))
    if diem_gioi_han >= 90.0:
        return "A"
    if diem_gioi_han >= 75.0:
        return "B"
    if diem_gioi_han >= 60.0:
        return "C"
    if diem_gioi_han >= 40.0:
        return "D"
    return "F"


def _dem_loi_theo_muc_do(danh_sach_loi: list[dict[str, Any]]) -> dict[str, int]:
    """Đếm số lượng lỗi theo từng mức độ nghiêm trọng từ danh sách issue."""
    bo_dem = {muc_do: 0 for muc_do in SEVERITY_ORDER}
    for muc in danh_sach_loi:
        if not isinstance(muc, dict):
            continue
        muc_do_tho = str(muc.get("severity", "Low")).strip().capitalize()
        if muc_do_tho in bo_dem:
            bo_dem[muc_do_tho] += 1
        elif muc_do_tho.upper() == "CRITICAL":
            bo_dem["Critical"] += 1
        elif muc_do_tho.upper() == "HIGH":
            bo_dem["High"] += 1
        elif muc_do_tho.upper() == "MEDIUM":
            bo_dem["Medium"] += 1
        else:
            bo_dem["Low"] += 1
    return bo_dem


def _trich_xuat_diem_do_phuc_tap(du_lieu_radon: dict[str, Any]) -> float:
    """Trích xuất và chuẩn hóa điểm độ phức tạp / bảo trì từ kết quả Radon (0 - 100)."""
    chi_so_mi_tho = du_lieu_radon.get("avg_maintainability")
    if chi_so_mi_tho is not None:
        diem = float(chi_so_mi_tho)
    else:
        danh_sach_tep = du_lieu_radon.get("files") or []
        cac_gia_tri_mi = [
            float(tep["mi"]) for tep in danh_sach_tep
            if isinstance(tep, dict) and tep.get("mi") is not None
        ]
        diem = float(np.mean(cac_gia_tri_mi)) if cac_gia_tri_mi else 100.0
    return float(np.clip(diem, 0.0, 100.0))


def xay_dung_diem_6_tieu_chi(
    radon_data: dict[str, Any],
    bandit_data: dict[str, Any],
    pylint_data: dict[str, Any],
    health_data: dict[str, Any],
    audit_data: dict[str, Any],
    malware_data: dict[str, Any] | None = None,
) -> dict[str, float]:
    """Chuẩn hóa và tính toán điểm cho 6 tiêu chí thành phần về thang 0 - 100.

    - complexity: Lấy từ avg_maintainability của Radon (MI vốn từ 0-100).
    - security: Trừ lùi từ lỗi Bandit qua calculate_security_score.
    - pylint: Điểm Pylint thang 10 nhân 10.
    - health: Điểm health_score từ module project_health (0-100).
    - dependency: Trừ lùi từ lỗi Pip-audit qua calculate_dependency_score.
    - malware: Trừ lùi từ lỗi mã độc AST qua calculate_malware_score.
    """
    diem_pylint = float(pylint_data.get("score", pylint_data.get("pylint_score", 10.0)))
    diem_suc_khoe = float(health_data.get("health_score", 100.0))
    diem_ma_doc = (
        tinh_diem_ma_doc(_dem_loi_theo_muc_do(malware_data.get("issues", [])))
        if malware_data and isinstance(malware_data, dict)
        else 100.0
    )

    return {
        "complexity": round(_trich_xuat_diem_do_phuc_tap(radon_data), 2),
        "security": round(tinh_diem_bao_mat(_dem_loi_theo_muc_do(bandit_data.get("issues", []))), 2),
        "pylint": round(float(np.clip(diem_pylint * 10.0, 0.0, 100.0)), 2),
        "health": round(float(np.clip(diem_suc_khoe, 0.0, 100.0)), 2),
        "dependency": round(tinh_diem_thu_vien(_dem_loi_theo_muc_do(audit_data.get("issues", []))), 2),
        "malware": round(diem_ma_doc, 2),
    }


def _chuan_bi_vector_trong_so(
    diem_tieu_chi: dict[str, float],
    bang_trong_so: dict[str, float],
) -> tuple[np.ndarray, np.ndarray]:
    """Tạo các vector scores và weights tương ứng theo thứ tự chuẩn CRITERIA_KEYS."""
    ds_diem: list[float] = []
    ds_trong_so: list[float] = []

    for khoa in CRITERIA_KEYS:
        diem_mac_dinh = 100.0 if khoa == "malware" else 0.0
        gia_tri_diem = float(diem_tieu_chi.get(khoa, diem_mac_dinh))
        gia_tri_trong_so = float(bang_trong_so.get(khoa, DEFAULT_WEIGHTS.get(khoa, 0.15)))
        ds_diem.append(gia_tri_diem)
        ds_trong_so.append(max(0.0, gia_tri_trong_so))

    vector_diem = np.array(ds_diem, dtype=float)
    vector_trong_so = np.array(ds_trong_so, dtype=float)

    tong_trong_so = float(np.sum(vector_trong_so))
    if tong_trong_so > 0:
        trong_so_chuan_hoa = vector_trong_so / tong_trong_so
    else:
        trong_so_chuan_hoa = np.ones(len(CRITERIA_KEYS), dtype=float) / len(CRITERIA_KEYS)

    return vector_diem, trong_so_chuan_hoa


def tinh_diem_chat_luong_code(
    criteria_scores: dict[str, float],
    weights_dict: dict[str, float] | None = None,
) -> float:
    """Tính điểm chất lượng mã nguồn tổng hợp từ complexity, pylint và health (thang 0-100)."""
    trong_so = weights_dict if weights_dict else DEFAULT_WEIGHTS
    vector_diem = np.array([float(criteria_scores.get(khoa, 100.0)) for khoa in QUALITY_KEYS], dtype=float)
    trong_so_tho = np.array(
        [max(0.0, float(trong_so.get(khoa, DEFAULT_WEIGHTS.get(khoa, 0.15)))) for khoa in QUALITY_KEYS],
        dtype=float,
    )
    tong_trong_so = float(np.sum(trong_so_tho))
    trong_so_chuan = (
        trong_so_tho / tong_trong_so
        if tong_trong_so > 0
        else np.ones(len(QUALITY_KEYS), dtype=float) / len(QUALITY_KEYS)
    )
    return float(np.clip(np.dot(vector_diem, trong_so_chuan), 0.0, 100.0))


def tinh_diem_nhom_an_toan(
    criteria_scores: dict[str, float],
    weights_dict: dict[str, float] | None = None,
) -> float:
    """Tính điểm an toàn bảo mật tổng hợp từ security (Bandit), dependency và malware (thang 0-100)."""
    trong_so = weights_dict if weights_dict else DEFAULT_WEIGHTS
    vector_diem = np.array([float(criteria_scores.get(khoa, 100.0)) for khoa in SECURITY_KEYS], dtype=float)
    trong_so_tho = np.array(
        [max(0.0, float(trong_so.get(khoa, DEFAULT_WEIGHTS.get(khoa, 0.15)))) for khoa in SECURITY_KEYS],
        dtype=float,
    )
    tong_trong_so = float(np.sum(trong_so_tho))
    trong_so_chuan = (
        trong_so_tho / tong_trong_so
        if tong_trong_so > 0
        else np.ones(len(SECURITY_KEYS), dtype=float) / len(SECURITY_KEYS)
    )
    return float(np.clip(np.dot(vector_diem, trong_so_chuan), 0.0, 100.0))


def tinh_diem_tong_ket(
    criteria_scores: dict[str, float],
    weights_config: dict[str, float] | None = None,
) -> dict[str, Any]:
    """Tính điểm chất lượng tổng hợp cốt lõi và 2 hệ điểm Quality / Security bằng vector NumPy.

    Args:
        criteria_scores: Điểm của 6 tiêu chí (complexity, security, pylint, health, dependency, malware).
        weights_config: Bảng trọng số tùy chỉnh (fallback về DEFAULT_WEIGHTS nếu rỗng).

    Returns:
        dict chứa điểm tổng kết, chất lượng, bảo mật, xếp loại, điểm thành phần và trọng số đã dùng.
    """
    # Chuẩn bị vector điểm 6 tiêu chí và vector trọng số (đã chuẩn hóa tổng = 1.0)
    trong_so_tho = weights_config if weights_config else DEFAULT_WEIGHTS
    vector_diem, trong_so_chuan_hoa = _chuan_bi_vector_trong_so(criteria_scores, trong_so_tho)

    # Nhân vô hướng bằng NumPy để ra điểm tổng kết trong khoảng [0.0, 100.0]
    diem_tong_ket = float(np.clip(np.dot(vector_diem, trong_so_chuan_hoa), 0.0, 100.0))
    tong_ket_lam_tron = round(diem_tong_ket, 2)
    xep_loai = xep_loai_diem(tong_ket_lam_tron)

    # Tính tách bạch 2 hệ điểm: Chất lượng Code và An toàn Bảo mật
    diem_chat_luong = tinh_diem_chat_luong_code(criteria_scores, trong_so_tho)
    diem_an_toan = tinh_diem_nhom_an_toan(criteria_scores, trong_so_tho)

    trong_so_da_dung = {
        khoa: round(float(trong_so_chuan_hoa[chi_so]), 4)
        for chi_so, khoa in enumerate(CRITERIA_KEYS)
    }

    tieu_chi_chuan_hoa = {
        khoa: round(float(vector_diem[chi_so]), 2)
        for chi_so, khoa in enumerate(CRITERIA_KEYS)
    }

    return {
        "total_score": tong_ket_lam_tron,
        "quality_score": round(diem_chat_luong, 2),
        "security_score": round(diem_an_toan, 2),
        "grade": xep_loai,
        "criteria_scores": tieu_chi_chuan_hoa,
        "weights_used": trong_so_da_dung,
    }
