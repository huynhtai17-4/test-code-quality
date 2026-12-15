"""Module phân tích quy chuẩn phong cách mã nguồn PEP 8 bằng Flake8."""

import os
import shutil
import subprocess  # nosec B404
import sys
from pathlib import Path
from typing import Any


def _anh_xa_muc_do_flake8(ma_loi: str) -> str:
    """Ánh xạ mã lỗi Flake8 sang mức độ nghiêm trọng chuẩn (High, Medium, Low)."""
    ma_chu_hoa = str(ma_loi).upper()
    if ma_chu_hoa.startswith(("E9", "F82", "F7")):
        return "High"
    if ma_chu_hoa.startswith(("F", "C")):
        return "Medium"
    if ma_chu_hoa.startswith(("E", "W")):
        return "Low"
    return "Low"


def _dinh_dang_loi_flake8(dong_van_ban: str, muc_tieu: Path) -> dict[str, Any] | None:
    """Phân tách một dòng định dạng path:::row:::col:::code:::text."""
    cac_phan = dong_van_ban.strip().split(":::")
    if len(cac_phan) < 5:
        return None

    duong_dan_tho, dong_tho, cot_tho, ma_loi, noi_dung = (
        cac_phan[0], cac_phan[1], cac_phan[2], cac_phan[3], cac_phan[4]
    )

    try:
        duong_dan_tep = Path(duong_dan_tho).resolve()
        if muc_tieu.is_file():
            tep_tuong_doi = duong_dan_tep.name
        else:
            tep_tuong_doi = str(duong_dan_tep.relative_to(muc_tieu)).replace("\\", "/")
    except ValueError:
        tep_tuong_doi = os.path.relpath(duong_dan_tho, str(muc_tieu)).replace("\\", "/")

    try:
        so_dong = int(dong_tho)
    except ValueError:
        so_dong = 1

    try:
        so_cot = int(cot_tho)
    except ValueError:
        so_cot = 1

    muc_do = _anh_xa_muc_do_flake8(ma_loi)

    return {
        "tool": "flake8",
        "file": tep_tuong_doi,
        "line": so_dong,
        "column_number": so_cot,
        "severity": muc_do,
        "message": f"{ma_loi}: {noi_dung}",
        "rule_code": ma_loi,
        "test_id": ma_loi,
        "category": "code_style",
    }


def kiem_tra_chuan_flake8(
    target_path: str | Path,
    timeout_seconds: int = 60,
) -> dict[str, Any]:
    """
    Quét quy chuẩn mã nguồn bằng công cụ Flake8.

    Args:
        target_path: Thư mục hoặc file cần kiểm tra.
        timeout_seconds: Thời gian chờ tối đa.

    Returns:
        dict chứa trạng thái, tổng số lỗi và danh sách chi tiết:
        {
            "status": "ok" | "error",
            "total_issues": int,
            "issues": list[dict],
            "message": str (chỉ có khi lỗi hoặc flake8 chưa cài đặt)
        }
    """
    muc_tieu = Path(target_path).resolve()
    if not muc_tieu.exists():
        return {
            "status": "error",
            "message": f"Đường dẫn không tồn tại: {target_path}",
            "total_issues": 0,
            "issues": [],
        }

    dinh_dang = "--format=%(path)s:::%(row)d:::%(col)d:::%(code)s:::%(text)s"
    lenh_flake8 = shutil.which("flake8")
    if lenh_flake8:
        cau_lenh = [lenh_flake8, str(muc_tieu), dinh_dang]
    else:
        cau_lenh = [sys.executable, "-m", "flake8", str(muc_tieu), dinh_dang]

    try:
        tien_trinh = subprocess.run(  # nosec B603
            cau_lenh,
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
            check=False,
        )

        noi_dung_stdout = (tien_trinh.stdout or "").strip()
        danh_sach_loi: list[dict[str, Any]] = []

        if noi_dung_stdout:
            for dong in noi_dung_stdout.splitlines():
                loi_da_phan_tich = _dinh_dang_loi_flake8(dong, muc_tieu)
                if loi_da_phan_tich:
                    danh_sach_loi.append(loi_da_phan_tich)

        return {
            "status": "ok",
            "total_issues": len(danh_sach_loi),
            "issues": danh_sach_loi,
        }

    except FileNotFoundError:
        return {
            "status": "ok",
            "total_issues": 0,
            "issues": [],
            "message": "Flake8 chưa được cài đặt trong môi trường hiện tại.",
        }
    except subprocess.TimeoutExpired:
        return {
            "status": "error",
            "message": f"Quá thời gian quét Flake8 ({timeout_seconds} giây)",
            "total_issues": 0,
            "issues": [],
        }
    except Exception as loi:  # pylint: disable=broad-exception-caught
        return {
            "status": "error",
            "message": str(loi),
            "total_issues": 0,
            "issues": [],
        }
