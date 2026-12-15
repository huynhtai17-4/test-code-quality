"""Module phân tích lỗ hổng bảo mật mã nguồn Python bằng Bandit."""

import json
import os
import shutil
import subprocess  # nosec B404
from pathlib import Path
from typing import Any

SEVERITY_MAP = {
    "HIGH": "High",
    "MEDIUM": "Medium",
    "LOW": "Low",
}


def _dinh_dang_loi_bandit(muc: dict[str, Any], muc_tieu: Path) -> dict[str, Any]:
    """Bóc tách và chuẩn hóa thông tin một lỗi từ kết quả JSON của Bandit."""
    ten_tep_tho = muc.get("filename", "")
    try:
        duong_dan_tep = Path(ten_tep_tho).resolve()
        if muc_tieu.is_file():
            tep_tuong_doi = duong_dan_tep.name
        else:
            tep_tuong_doi = str(duong_dan_tep.relative_to(muc_tieu)).replace("\\", "/")
    except ValueError:
        tep_tuong_doi = os.path.relpath(ten_tep_tho, str(muc_tieu)).replace("\\", "/")

    muc_do_tho = str(muc.get("issue_severity", "LOW")).upper()
    muc_do_chuan = SEVERITY_MAP.get(muc_do_tho, muc_do_tho.capitalize())
    do_tin_cay_tho = str(muc.get("issue_confidence", "")).capitalize()

    return {
        "tool": "bandit",
        "file": tep_tuong_doi,
        "line": muc.get("line_number"),
        "test_id": muc.get("test_id", ""),
        "severity": muc_do_chuan,
        "confidence": do_tin_cay_tho,
        "message": muc.get("issue_text", ""),
    }


def quet_bao_mat_bandit(
    target_path: str | Path,
    timeout_seconds: int = 60,
) -> dict[str, Any]:
    """
    Quét bảo mật mã nguồn bằng công cụ Bandit.

    Args:
        target_path: Đường dẫn thư mục hoặc file cần quét.
        timeout_seconds: Thời gian chờ tối đa cho tiến trình quét (mặc định 60s).

    Returns:
        dict chứa trạng thái, tổng số lỗi và danh sách lỗi chi tiết:
        {
            "status": "ok" | "error",
            "total_issues": int,
            "issues": list[dict],
            "message": str (chỉ xuất hiện khi status == "error")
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

    lenh_bandit = shutil.which("bandit") or "bandit"
    cau_lenh = [lenh_bandit, "-r", str(muc_tieu), "-f", "json", "-q"]

    try:
        # Thực thi lệnh bandit, bảo đảm an toàn với shell=False
        tien_trinh = subprocess.run(  # nosec B603
            cau_lenh,
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
            check=False,
            shell=False,
        )

        noi_dung_stdout = (tien_trinh.stdout or "").strip()
        if not noi_dung_stdout:
            return {
                "status": "ok",
                "total_issues": 0,
                "issues": [],
            }

        du_lieu_tho = json.loads(noi_dung_stdout)
        danh_sach_loi = [
            _dinh_dang_loi_bandit(muc, muc_tieu) for muc in du_lieu_tho.get("results", [])
        ]

        return {
            "status": "ok",
            "total_issues": len(danh_sach_loi),
            "issues": danh_sach_loi,
        }

    except subprocess.TimeoutExpired:
        return {
            "status": "error",
            "message": f"Quá thời gian quét Bandit ({timeout_seconds} giây)",
            "total_issues": 0,
            "issues": [],
        }
    except FileNotFoundError as loi:
        return {
            "status": "error",
            "message": f"Không tìm thấy công cụ Bandit trên hệ thống: {loi}",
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
