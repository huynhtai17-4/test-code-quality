"""Module kiểm tra lỗ hổng bảo mật CVE trong thư viện phụ thuộc bằng pip-audit."""

import json
import os
import shutil
import subprocess  # nosec B404
from pathlib import Path
from typing import Any

_TU_KHOA_NGHIEM_TRONG = frozenset({
    "critical",
    "remote code execution",
    "rce",
    "arbitrary code",
    "arbitrary command",
    "command injection",
    "sql injection",
})

_TU_KHOA_LOI_MANG = (
    "connection",
    "network",
    "timeout",
    "temporary failure",
    "getaddrinfo",
    "failed to establish",
    "proxy",
    "socket",
    "unreachable",
)


def _xac_dinh_muc_do_cve(mo_ta: str, ma_lo_hong: str) -> str:
    """Xác định mức độ nghiêm trọng (Critical hoặc High) dựa trên mã và mô tả lỗi."""
    van_ban_kiem_tra = f"{ma_lo_hong} {mo_ta}".lower()
    if any(tu_khoa in van_ban_kiem_tra for tu_khoa in _TU_KHOA_NGHIEM_TRONG):
        return "Critical"
    return "High"


def _dinh_dang_lo_hong_thu_vien(
    goi_thu_vien: str,
    phien_ban_cai_dat: str,
    lo_hong: dict[str, Any],
    tep_tuong_doi: str,
) -> dict[str, Any]:
    """Chuẩn hóa một lỗ hổng CVE từ pip-audit sang định dạng issue chuẩn của hệ thống."""
    ma_lo_hong = lo_hong.get("id", "")
    cac_phien_ban_va = lo_hong.get("fix_versions") or []
    mo_ta = lo_hong.get("description", "")

    muc_do = _xac_dinh_muc_do_cve(mo_ta, ma_lo_hong)
    chuoi_ban_va = ", ".join(cac_phien_ban_va) if cac_phien_ban_va else "Chưa có bản vá chính thức"
    thong_bao = (
        f"Thư viện {goi_thu_vien}=={phien_ban_cai_dat} dính lỗ hổng {ma_lo_hong}. "
        f"Bản vá khuyến nghị: {chuoi_ban_va}."
    )

    return {
        "tool": "pip-audit",
        "file": tep_tuong_doi,
        "line": 0,
        "test_id": ma_lo_hong,
        "severity": muc_do,
        "package": goi_thu_vien,
        "installed_version": phien_ban_cai_dat,
        "vuln_id": ma_lo_hong,
        "fix_versions": cac_phien_ban_va,
        "description": mo_ta,
        "message": thong_bao,
    }


def _tim_tep_requirements(duong_dan_muc_tieu: str | Path) -> tuple[Path, Path]:
    """Tìm kiếm file requirements.txt và thư mục gốc của target."""
    muc_tieu = Path(duong_dan_muc_tieu).resolve()
    if muc_tieu.is_file() and muc_tieu.name == "requirements.txt":
        return muc_tieu, muc_tieu.parent
    if muc_tieu.is_dir():
        return muc_tieu / "requirements.txt", muc_tieu
    return muc_tieu / "requirements.txt", muc_tieu.parent


def _phan_tich_ket_qua_pip_audit(
    noi_dung_stdout: str,
    tep_requirements: Path,
    thu_muc_goc: Path,
) -> list[dict[str, Any]]:
    """Giải mã JSON từ pip-audit và trả về danh sách các lỗi đã chuẩn hóa."""
    if not noi_dung_stdout:
        return []

    du_lieu = json.loads(noi_dung_stdout)
    try:
        tep_tuong_doi = str(tep_requirements.relative_to(thu_muc_goc)).replace("\\", "/")
    except ValueError:
        tep_tuong_doi = os.path.relpath(str(tep_requirements), str(thu_muc_goc)).replace("\\", "/")

    danh_sach_loi: list[dict[str, Any]] = []
    for phu_thuoc in du_lieu.get("dependencies", []):
        ten_goi = phu_thuoc.get("name", "")
        phien_ban = phu_thuoc.get("version", "")
        for lo_hong in phu_thuoc.get("vulns") or []:
            danh_sach_loi.append(
                _dinh_dang_lo_hong_thu_vien(ten_goi, phien_ban, lo_hong, tep_tuong_doi)
            )
    return danh_sach_loi


def _tao_ket_qua_khi_loi_audit(noi_dung_stderr: str) -> dict[str, Any]:
    """Tạo response khi tiến trình pip-audit gặp sự cố mạng hoặc lỗi runtime."""
    loi_chu_thuong = noi_dung_stderr.lower()
    if any(tu_khoa in loi_chu_thuong for tu_khoa in _TU_KHOA_LOI_MANG):
        thong_bao = (
            "Không thể kết nối cơ sở dữ liệu PyPA/CVE (lỗi mạng hoặc máy chủ không phản hồi): "
            f"{noi_dung_stderr}"
        )
    else:
        thong_bao = f"pip-audit kết thúc với cảnh báo: {noi_dung_stderr}"

    return {
        "status": "warning",
        "message": thong_bao,
        "total_issues": 0,
        "issues": [],
    }


def kiem_tra_lo_hong_thu_vien(
    target_path: str | Path,
    timeout_seconds: int = 60,
) -> dict[str, Any]:
    """
    Kiểm tra lỗ hổng bảo mật CVE trong file requirements.txt của dự án.

    Args:
        target_path: Thư mục dự án hoặc đường dẫn trực tiếp tới file requirements.txt.
        timeout_seconds: Thời gian chờ tối đa kết nối và truy vấn (mặc định 60s).

    Returns:
        dict kết quả quét theo định dạng chuẩn:
        {
            "status": "ok" | "warning" | "error",
            "total_issues": int,
            "issues": list[dict],
            "message": str (tùy chọn)
        }
    """
    tep_requirements, thu_muc_goc = _tim_tep_requirements(target_path)

    # 1. Nếu không tìm thấy file requirements.txt, bỏ qua an toàn
    if not tep_requirements.exists():
        return {
            "status": "ok",
            "message": "Không tìm thấy requirements.txt, bỏ qua kiểm tra CVE phụ thuộc",
            "total_issues": 0,
            "issues": [],
        }

    # 2. Dò tìm lệnh thực thi pip-audit
    lenh_pip_audit = shutil.which("pip-audit") or "pip-audit"
    cau_lenh = [lenh_pip_audit, "-r", str(tep_requirements), "-f", "json"]

    try:
        # 3. Thực thi an toàn qua subprocess (shell=False)
        tien_trinh = subprocess.run(  # nosec B603
            cau_lenh,
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
            check=False,
            shell=False,
        )

        noi_dung_stdout = (tien_trinh.stdout or "").strip()
        noi_dung_stderr = (tien_trinh.stderr or "").strip()

        # Kiểm tra lỗi mạng hoặc mất kết nối máy chủ CVE
        if tien_trinh.returncode != 0 and not noi_dung_stdout:
            return _tao_ket_qua_khi_loi_audit(noi_dung_stderr)

        danh_sach_loi = _phan_tich_ket_qua_pip_audit(noi_dung_stdout, tep_requirements, thu_muc_goc)
        return {
            "status": "ok",
            "total_issues": len(danh_sach_loi),
            "issues": danh_sach_loi,
        }

    except subprocess.TimeoutExpired:
        return {
            "status": "warning",
            "message": "Quá thời gian kết nối cơ sở dữ liệu PyPA/CVE",
            "total_issues": 0,
            "issues": [],
        }
    except FileNotFoundError as loi:
        return {
            "status": "error",
            "message": f"Không tìm thấy công cụ pip-audit trên hệ thống: {loi}",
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
