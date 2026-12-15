"""Module kiểm tra sức khỏe dự án (tệp chuẩn mực, cấu trúc và thông tin Git)."""

import shutil
import subprocess  # nosec B404
from pathlib import Path
from typing import Any

_TEN_TEP_README = frozenset({"readme.md", "readme.rst", "readme.txt", "readme"})
_TEN_TEP_LICENSE = frozenset({"license", "license.txt", "license.md", "copying", "license.rst"})
_TEN_THU_MUC_TEST = frozenset({"tests", "test"})


def _kiem_tra_tep_ton_tai(thu_muc_dich: Path) -> dict[str, bool]:
    """Kiểm tra sự tồn tại của README, LICENSE, tests và .gitignore trong thư mục gốc."""
    try:
        cac_muc = list(thu_muc_dich.iterdir())
    except (OSError, PermissionError):
        return {
            "has_readme": False,
            "has_license": False,
            "has_tests": False,
            "has_gitignore": False,
        }

    ds_ten_tep = {muc.name.lower() for muc in cac_muc if muc.is_file()}
    ds_ten_thu_muc = {muc.name.lower() for muc in cac_muc if muc.is_dir()}

    co_readme = any(
        ten in _TEN_TEP_README or ten.startswith("readme.")
        for ten in ds_ten_tep
    )
    co_license = any(
        ten in _TEN_TEP_LICENSE or ten.startswith("license.")
        for ten in ds_ten_tep
    )
    co_tests = any(ten in _TEN_THU_MUC_TEST for ten in ds_ten_thu_muc)
    co_gitignore = ".gitignore" in ds_ten_tep

    return {
        "has_readme": co_readme,
        "has_license": co_license,
        "has_tests": co_tests,
        "has_gitignore": co_gitignore,
    }


def _chay_lenh_git(lenh_git: str, thu_muc_dich: Path, tham_so: list[str], thoi_gian_cho: int) -> str:
    """Thực thi một lệnh git an toàn và trả về stdout nếu thành công."""
    cau_lenh = [lenh_git, "-C", str(thu_muc_dich)] + tham_so
    try:
        ket_qua = subprocess.run(  # nosec B603
            cau_lenh,
            capture_output=True,
            text=True,
            timeout=thoi_gian_cho,
            check=False,
            shell=False,
        )
        if ket_qua.returncode == 0:
            return ket_qua.stdout.strip()
    except (subprocess.TimeoutExpired, FileNotFoundError, OSError):
        pass
    return ""


def _trich_xuat_thong_tin_git(thu_muc_dich: Path, thoi_gian_cho: int) -> dict[str, Any]:
    """Trích xuất thông tin commit, người đóng góp và ngày commit gần nhất từ Git."""
    thong_tin_mac_dinh: dict[str, Any] = {
        "is_git_repo": False,
        "total_commits": 0,
        "contributors_count": 0,
        "last_commit_date": "N/A",
    }

    thu_muc_git = thu_muc_dich / ".git"
    if not thu_muc_git.exists():
        return thong_tin_mac_dinh

    lenh_git = shutil.which("git")
    if not lenh_git:
        return thong_tin_mac_dinh

    thong_tin_mac_dinh["is_git_repo"] = True

    # 1. Tổng số commit
    chuoi_commit = _chay_lenh_git(
        lenh_git,
        thu_muc_dich,
        ["rev-list", "--count", "HEAD"],
        thoi_gian_cho,
    )
    if chuoi_commit.isdigit():
        thong_tin_mac_dinh["total_commits"] = int(chuoi_commit)

    # 2. Số người đóng góp
    chuoi_dong_gop = _chay_lenh_git(lenh_git, thu_muc_dich, ["shortlog", "-sn", "--all"], thoi_gian_cho)
    if chuoi_dong_gop:
        cac_dong = [dong.strip() for dong in chuoi_dong_gop.splitlines() if dong.strip()]
        thong_tin_mac_dinh["contributors_count"] = len(cac_dong)

    # 3. Ngày commit gần nhất
    chuoi_ngay = _chay_lenh_git(
        lenh_git,
        thu_muc_dich,
        ["log", "-1", "--format=%cd", "--date=short"],
        thoi_gian_cho,
    )
    if chuoi_ngay:
        thong_tin_mac_dinh["last_commit_date"] = chuoi_ngay

    return thong_tin_mac_dinh


def _danh_gia_suc_khoe_du_an(ket_qua_kiem_tra: dict[str, bool]) -> tuple[float, list[dict[str, Any]]]:
    """Tính toán điểm sức khỏe và sinh danh sách cảnh báo theo chuẩn issue."""
    diem = 0.0
    danh_sach_loi: list[dict[str, Any]] = []

    if ket_qua_kiem_tra["has_readme"]:
        diem += 30.0
    else:
        danh_sach_loi.append({
            "tool": "project_health",
            "file": "README.md",
            "line": 0,
            "severity": "Medium",
            "message": "Dự án thiếu file README hướng dẫn sử dụng.",
        })

    if ket_qua_kiem_tra["has_license"]:
        diem += 20.0
    else:
        danh_sach_loi.append({
            "tool": "project_health",
            "file": "LICENSE",
            "line": 0,
            "severity": "Low",
            "message": "Dự án chưa khai báo giấy phép mã nguồn (LICENSE).",
        })

    if ket_qua_kiem_tra["has_tests"]:
        diem += 30.0
    else:
        danh_sach_loi.append({
            "tool": "project_health",
            "file": "tests/",
            "line": 0,
            "severity": "Medium",
            "message": "Dự án chưa có thư mục viết test tự động (tests/).",
        })

    if ket_qua_kiem_tra["has_gitignore"]:
        diem += 20.0

    return diem, danh_sach_loi


def phan_tich_suc_khoe_du_an(
    target_path: str | Path,
    timeout_seconds: int = 15,
) -> dict[str, Any]:
    """
    Phân tích sức khỏe dự án: kiểm tra tệp chuẩn mực, điểm số và thông tin Git.

    Args:
        target_path: Đường dẫn tới thư mục dự án.
        timeout_seconds: Thời gian chờ tối đa cho các lệnh git (mặc định 15s).

    Returns:
        dict chứa điểm số sức khỏe, kết quả kiểm tra từng tiêu chí, thông tin Git và issues:
        {
            "status": "ok",
            "health_score": float,
            "checks": {
                "has_readme": bool,
                "has_license": bool,
                "has_tests": bool,
                "has_gitignore": bool
            },
            "git": {
                "is_git_repo": bool,
                "total_commits": int,
                "contributors_count": int,
                "last_commit_date": str
            },
            "total_issues": int,
            "issues": list[dict]
        }
    """
    muc_tieu = Path(target_path).resolve()
    thu_muc_dich = muc_tieu if muc_tieu.is_dir() else muc_tieu.parent

    if not thu_muc_dich.exists():
        return {
            "status": "error",
            "message": f"Thư mục không tồn tại: {target_path}",
            "health_score": 0.0,
            "checks": {
                "has_readme": False,
                "has_license": False,
                "has_tests": False,
                "has_gitignore": False,
            },
            "git": {
                "is_git_repo": False,
                "total_commits": 0,
                "contributors_count": 0,
                "last_commit_date": "N/A",
            },
            "total_issues": 0,
            "issues": [],
        }

    ket_qua_kiem_tra = _kiem_tra_tep_ton_tai(thu_muc_dich)
    thong_tin_git = _trich_xuat_thong_tin_git(thu_muc_dich, timeout_seconds)
    diem, danh_sach_loi = _danh_gia_suc_khoe_du_an(ket_qua_kiem_tra)

    return {
        "status": "ok",
        "health_score": diem,
        "checks": ket_qua_kiem_tra,
        "git": thong_tin_git,
        "total_issues": len(danh_sach_loi),
        "issues": danh_sach_loi,
    }
