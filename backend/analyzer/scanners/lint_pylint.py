"""Module phân tích chất lượng cú pháp và chấm điểm mã nguồn bằng Pylint."""

import json
import os
import shutil
import subprocess  # nosec B404
import sys
from pathlib import Path
from typing import Any

SEVERITY_TYPE_MAP = {
    "fatal": "Critical",
    "error": "High",
    "warning": "Medium",
    "refactor": "Low",
    "convention": "Low",
    "info": "Low",
}


def _dinh_dang_loi_pylint(muc: dict[str, Any], muc_tieu: Path) -> dict[str, Any]:
    """Chuẩn hóa một lỗi từ đầu ra của Pylint sang schema thống nhất."""
    duong_dan_tho = muc.get("path", "")
    try:
        duong_dan_tep = Path(duong_dan_tho).resolve()
        if muc_tieu.is_file():
            tep_tuong_doi = duong_dan_tep.name
        else:
            tep_tuong_doi = str(duong_dan_tep.relative_to(muc_tieu)).replace("\\", "/")
    except ValueError:
        tep_tuong_doi = os.path.relpath(duong_dan_tho, str(muc_tieu)).replace("\\", "/")

    loai_tho = str(muc.get("type", "convention")).lower()
    muc_do = SEVERITY_TYPE_MAP.get(loai_tho, "Low")
    ma_thong_bao = muc.get("message-id") or muc.get("symbol") or ""

    return {
        "tool": "pylint",
        "file": tep_tuong_doi,
        "line": muc.get("line"),
        "column_number": muc.get("column"),
        "severity": muc_do,
        "message": f"{muc.get('message', '')} ({ma_thong_bao})" if ma_thong_bao else muc.get("message", ""),
        "rule_code": ma_thong_bao,
        "test_id": ma_thong_bao,
        "category": "code_style",
    }


def _uoc_luong_diem_pylint(danh_sach_loi_tho: list[dict[str, Any]]) -> float:
    """Ước lượng điểm Pylint theo công thức trừ lùi khi thiếu thống kê score."""
    tong_diem_phat = 0.0
    for loi in danh_sach_loi_tho:
        loai_loi = str(loi.get("type", "")).lower()
        if loai_loi == "fatal":
            tong_diem_phat += 10.0
        elif loai_loi == "error":
            tong_diem_phat += 5.0
        elif loai_loi == "warning":
            tong_diem_phat += 1.0
        else:
            tong_diem_phat += 0.5
    return max(0.0, 10.0 - min(10.0, tong_diem_phat * 0.5))


def _chay_pylint_tien_trinh_con(
    muc_tieu: Path,
    thoi_gian_cho: int = 120,
) -> tuple[float, list[dict[str, Any]]]:
    """Thực thi Pylint qua tiến trình con độc lập để đảm bảo an toàn đa luồng."""
    lenh_pylint = shutil.which("pylint")
    if lenh_pylint:
        cau_lenh = [lenh_pylint, str(muc_tieu), "-f", "json2", "--exit-zero"]
    else:
        cau_lenh = [sys.executable, "-m", "pylint", str(muc_tieu), "-f", "json2", "--exit-zero"]

    tien_trinh = subprocess.run(  # nosec B603
        cau_lenh,
        capture_output=True,
        text=True,
        timeout=thoi_gian_cho,
        check=False,
    )
    van_ban_tho = (tien_trinh.stdout or "").strip()
    if not van_ban_tho:
        return 10.0, []

    du_lieu_phan_tich = json.loads(van_ban_tho)
    if isinstance(du_lieu_phan_tich, dict):
        danh_sach_loi_tho: list[dict[str, Any]] = du_lieu_phan_tich.get("messages") or []
        diem_tho = (du_lieu_phan_tich.get("statistics") or {}).get("score")
        diem = float(diem_tho) if diem_tho is not None else _uoc_luong_diem_pylint(danh_sach_loi_tho)
        return diem, danh_sach_loi_tho

    danh_sach_loi_tho = list(du_lieu_phan_tich)
    return _uoc_luong_diem_pylint(danh_sach_loi_tho), danh_sach_loi_tho


def kiem_tra_chuan_pylint(
    target_path: str | Path,
    timeout_seconds: int = 120,
) -> dict[str, Any]:
    """
    Quét mã nguồn và tính điểm chất lượng tĩnh bằng Pylint.

    Args:
        target_path: Đường dẫn thư mục hoặc file cần quét.
        timeout_seconds: Thời gian chờ tối đa cho phân tích.

    Returns:
        dict: Kết quả chuẩn gồm trạng thái, điểm số Pylint (0-10) và danh sách lỗi:
        {
            "status": "ok" | "error",
            "score": float,
            "pylint_score": float,
            "total_issues": int,
            "issues": list[dict],
        }
    """
    muc_tieu = Path(target_path).resolve()
    if not muc_tieu.exists():
        return {
            "status": "error",
            "message": f"Đường dẫn không tồn tại: {target_path}",
            "score": 10.0,
            "pylint_score": 10.0,
            "total_issues": 0,
            "issues": [],
        }

    try:
        diem, danh_sach_loi_tho = _chay_pylint_tien_trinh_con(muc_tieu, thoi_gian_cho=timeout_seconds)

        diem = round(max(0.0, min(10.0, float(diem))), 2)
        danh_sach_loi_chuan = [_dinh_dang_loi_pylint(muc, muc_tieu) for muc in danh_sach_loi_tho]

        return {
            "status": "ok",
            "score": diem,
            "pylint_score": diem,
            "total_issues": len(danh_sach_loi_chuan),
            "issues": danh_sach_loi_chuan,
        }

    except subprocess.TimeoutExpired:
        return {
            "status": "error",
            "message": f"Quá thời gian quét Pylint ({timeout_seconds} giây)",
            "score": 0.0,
            "pylint_score": 0.0,
            "total_issues": 0,
            "issues": [],
        }
    except Exception as loi:  # pylint: disable=broad-exception-caught
        return {
            "status": "error",
            "message": str(loi),
            "score": 0.0,
            "pylint_score": 0.0,
            "total_issues": 0,
            "issues": [],
        }
