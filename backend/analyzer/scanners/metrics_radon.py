"""Module đo lường độ phức tạp (CC) và chỉ số bảo trì (MI) bằng Radon."""

import os
from pathlib import Path
from typing import Any

import radon.complexity as radon_cc
import radon.metrics as radon_mi
import radon.raw as radon_raw

_THU_MUC_BO_QUA = frozenset({
    ".git",
    ".hg",
    ".svn",
    "__pycache__",
    ".venv",
    "venv",
    "env",
    ".env",
    "node_modules",
    ".pytest_cache",
    ".mypy_cache",
})


def _xep_hang_cc_sang_muc_do(xep_hang: str) -> str:
    """Chuyển đổi xếp hạng Radon sang mức độ nghiêm trọng chuẩn."""
    xep_hang_hoa = str(xep_hang).upper()
    if xep_hang_hoa in ("E", "F"):
        return "Critical"
    if xep_hang_hoa == "D":
        return "High"
    if xep_hang_hoa == "C":
        return "Medium"
    return "Low"


def _phan_tich_do_phuc_tap_cc(ma_nguon: str, duong_dan_tuong_doi: str) -> tuple[float, list[dict[str, Any]]]:
    """Đo Cyclomatic Complexity và phát hiện các khối mã có độ phức tạp cao."""
    danh_sach_loi: list[dict[str, Any]] = []
    try:
        cac_khoi_cc = radon_cc.cc_visit(ma_nguon)
    except Exception as loi:  # pylint: disable=broad-exception-caught
        return 1.0, [{
            "tool": "radon",
            "file": duong_dan_tuong_doi,
            "line": 1,
            "severity": "Low",
            "message": f"Lỗi cú pháp khi phân tích CC: {loi}",
            "rule_code": "RADON_PARSE_ERR",
            "test_id": "RADON_PARSE_ERR",
        }]

    cac_do_phuc_tap = [khoi.complexity for khoi in cac_khoi_cc]
    cc_trung_binh = (
        round(float(sum(cac_do_phuc_tap) / len(cac_do_phuc_tap)), 2) if cac_do_phuc_tap else 1.0
    )

    for khoi in cac_khoi_cc:
        xep_hang = getattr(khoi, "rank", radon_cc.cc_rank(khoi.complexity))
        if khoi.complexity >= 11 or xep_hang in ("C", "D", "E", "F"):
            nhan_loai = "Lớp" if getattr(khoi, "letter", "M") == "C" else "Hàm"
            danh_sach_loi.append({
                "tool": "radon",
                "file": duong_dan_tuong_doi,
                "line": getattr(khoi, "lineno", 1),
                "severity": _xep_hang_cc_sang_muc_do(xep_hang),
                "message": (
                    f"{nhan_loai} '{khoi.name}' có độ phức tạp cao "
                    f"(CC = {khoi.complexity}, Hạng {xep_hang})"
                ),
                "rule_code": f"RADON_CC_{xep_hang}",
                "test_id": f"RADON_CC_{xep_hang}",
            })
    return cc_trung_binh, danh_sach_loi


def _phan_tich_chi_so_bao_tri_mi(ma_nguon: str, duong_dan_tuong_doi: str) -> tuple[float, list[dict[str, Any]]]:
    """Đo Maintainability Index (MI) và phát hiện file có chỉ số kém."""
    danh_sach_loi: list[dict[str, Any]] = []
    try:
        diem_tho = float(radon_mi.mi_visit(ma_nguon, multi=True))
        diem_mi = round(max(0.0, min(100.0, diem_tho)), 2)
        xep_hang = radon_mi.mi_rank(diem_mi)
    except Exception:  # pylint: disable=broad-exception-caught
        return 100.0, []

    if xep_hang == "C" or diem_mi < 10.0:
        danh_sach_loi.append({
            "tool": "radon",
            "file": duong_dan_tuong_doi,
            "line": 1,
            "severity": "High",
            "message": f"Chỉ số bảo trì mã nguồn rất kém (MI = {diem_mi}, Hạng {xep_hang})",
            "rule_code": "RADON_MI_POOR",
            "test_id": "RADON_MI_POOR",
        })
    elif xep_hang == "B" or diem_mi < 20.0:
        danh_sach_loi.append({
            "tool": "radon",
            "file": duong_dan_tuong_doi,
            "line": 1,
            "severity": "Medium",
            "message": f"Chỉ số bảo trì mã nguồn trung bình (MI = {diem_mi}, Hạng {xep_hang})",
            "rule_code": "RADON_MI_MED",
            "test_id": "RADON_MI_MED",
        })
    return diem_mi, danh_sach_loi


def _phan_tich_mot_tep(
    duong_dan_tep: Path,
    thu_muc_goc: Path,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Phân tích độ phức tạp và chỉ số bảo trì cho một file Python cụ thể."""
    if duong_dan_tep == thu_muc_goc:
        duong_dan_tuong_doi = duong_dan_tep.name
    else:
        duong_dan_tuong_doi = str(duong_dan_tep.relative_to(thu_muc_goc)).replace("\\", "/")

    try:
        ma_nguon = duong_dan_tep.read_text(encoding="utf-8", errors="replace")
    except Exception as loi:  # pylint: disable=broad-exception-caught
        return {
            "file": duong_dan_tuong_doi,
            "cc": 1.0,
            "complexity": 1.0,
            "mi": 50.0,
            "maintainability_index": 50.0,
            "loc": 0,
        }, [{
            "tool": "radon",
            "file": duong_dan_tuong_doi,
            "line": 1,
            "severity": "Low",
            "message": f"Không thể đọc file: {loi}",
            "rule_code": "RADON_READ_ERR",
            "test_id": "RADON_READ_ERR",
        }]

    cc_trung_binh, loi_cc = _phan_tich_do_phuc_tap_cc(ma_nguon, duong_dan_tuong_doi)
    diem_mi, loi_mi = _phan_tich_chi_so_bao_tri_mi(ma_nguon, duong_dan_tuong_doi)

    try:
        so_dong_ma = radon_raw.analyze(ma_nguon).loc
    except Exception:  # pylint: disable=broad-exception-caught
        so_dong_ma = len(ma_nguon.splitlines())

    thong_tin_tep = {
        "file": duong_dan_tuong_doi,
        "cc": cc_trung_binh,
        "complexity": cc_trung_binh,
        "mi": diem_mi,
        "maintainability_index": diem_mi,
        "loc": so_dong_ma,
    }

    return thong_tin_tep, loi_cc + loi_mi


def _tim_cac_tep_python(muc_tieu: Path) -> list[Path]:
    """Tìm kiếm đệ quy toàn bộ file Python trong đường dẫn mục tiêu."""
    if muc_tieu.is_file():
        return [muc_tieu] if muc_tieu.suffix.lower() == ".py" else []

    cac_tep_py: list[Path] = []
    for thu_muc_goc, cac_thu_muc, cac_tep in os.walk(muc_tieu):
        cac_thu_muc[:] = [thu_muc for thu_muc in cac_thu_muc if thu_muc not in _THU_MUC_BO_QUA]
        for ten_tep in cac_tep:
            if ten_tep.endswith(".py"):
                cac_tep_py.append(Path(thu_muc_goc) / ten_tep)
    return cac_tep_py


def phan_tich_chi_so_thu_muc(target_path: str | Path) -> dict[str, Any]:
    """
    Phân tích toàn diện chỉ số CC và MI cho toàn bộ file Python trong thư mục.

    Args:
        target_path: Đường dẫn thư mục hoặc file cần đo lường.

    Returns:
        dict chứa trạng thái, điểm bảo trì trung bình, thống kê file và danh sách lỗi.
    """
    muc_tieu = Path(target_path).resolve()
    if not muc_tieu.exists():
        return {
            "status": "error",
            "message": f"Đường dẫn không tồn tại: {target_path}",
            "avg_maintainability": 100.0,
            "avg_complexity": 1.0,
            "files": [],
            "issues": [],
        }

    cac_tep_py = _tim_cac_tep_python(muc_tieu)
    if not cac_tep_py:
        return {
            "status": "ok",
            "avg_maintainability": 100.0,
            "avg_complexity": 1.0,
            "total_files": 0,
            "total_loc": 0,
            "files": [],
            "issues": [],
        }

    thu_muc_goc = muc_tieu if muc_tieu.is_dir() else muc_tieu.parent
    ds_thong_tin_tep: list[dict[str, Any]] = []
    tat_ca_loi: list[dict[str, Any]] = []

    for tep_py in cac_tep_py:
        thong_tin, danh_sach_loi = _phan_tich_mot_tep(tep_py, thu_muc_goc)
        ds_thong_tin_tep.append(thong_tin)
        tat_ca_loi.extend(danh_sach_loi)

    mi_trung_binh = round(float(sum(tep["mi"] for tep in ds_thong_tin_tep) / len(ds_thong_tin_tep)), 2)
    cc_trung_binh = round(float(sum(tep["cc"] for tep in ds_thong_tin_tep) / len(ds_thong_tin_tep)), 2)

    return {
        "status": "ok",
        "avg_maintainability": mi_trung_binh,
        "avg_complexity": cc_trung_binh,
        "total_files": len(ds_thong_tin_tep),
        "total_loc": sum(tep["loc"] for tep in ds_thong_tin_tep),
        "files": ds_thong_tin_tep,
        "issues": tat_ca_loi,
    }
