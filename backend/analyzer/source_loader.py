"""Module quản lý nạp và chuẩn bị mã nguồn vào workspace an toàn."""

import os
import shutil
import stat
import subprocess  # nosec B404
import uuid
import zipfile
from pathlib import Path
from typing import Any

DEFAULT_WORKSPACE_ROOT = Path(__file__).resolve().parents[1] / "workspace"


def giai_nen_zip_an_toan(zip_path: str | Path, extract_to: str | Path) -> Path:
    """
    Giải nén file zip vào thư mục đích với cơ chế chống tấn công Zip Slip.

    Args:
        zip_path: Đường dẫn tới file zip cần giải nén.
        extract_to: Thư mục đích sẽ chứa mã nguồn sau khi giải nén.

    Returns:
        Path: Đường dẫn tuyệt đối tới thư mục đã giải nén.

    Raises:
        ValueError: Nếu phát hiện tệp con có đường dẫn thoát ra ngoài extract_to.
        FileNotFoundError: Nếu file zip không tồn tại.
    """
    duong_dan_zip = Path(zip_path).resolve()
    if not duong_dan_zip.exists():
        raise FileNotFoundError(f"Không tìm thấy file zip: {zip_path}")

    thu_muc_dich = Path(extract_to).resolve()
    thu_muc_dich.mkdir(parents=True, exist_ok=True)

    with zipfile.ZipFile(duong_dan_zip, "r") as kho_luu_tru:
        for thanh_phan in kho_luu_tru.infolist():
            # Kiểm tra đường dẫn tuyệt đối của từng file con
            tep_dich = (thu_muc_dich / thanh_phan.filename).resolve()
            if not tep_dich.is_relative_to(thu_muc_dich):
                raise ValueError(
                    f"Phát hiện nguy cơ tấn công Zip Slip! File '{thanh_phan.filename}' "
                    f"nằm ngoài thư mục đích: {thu_muc_dich}"
                )
        kho_luu_tru.extractall(thu_muc_dich)

    return thu_muc_dich


def tai_kho_git(
    repo_url: str,
    target_dir: str | Path,
    timeout_seconds: int = 120,
) -> Path:
    """
    Clone nông một Git repository (--depth 1) vào thư mục đích.

    Args:
        repo_url: Địa chỉ URL của Git repository.
        target_dir: Thư mục đích nhận mã nguồn clone về.
        timeout_seconds: Thời gian chờ tối đa cho lệnh git clone (mặc định 120s).

    Returns:
        Path: Đường dẫn thư mục đã clone thành công.
    """
    duong_dan_dich = Path(target_dir).resolve()
    duong_dan_dich.mkdir(parents=True, exist_ok=True)

    lenh_git = shutil.which("git")
    if not lenh_git:
        raise FileNotFoundError("Không tìm thấy lệnh git trên hệ thống (vui lòng cài đặt Git).")

    url_sach = str(repo_url).strip()
    cau_lenh = [lenh_git, "clone", "--depth", "1", url_sach, str(duong_dan_dich)]

    try:
        tien_trinh = subprocess.run(  # nosec B603
            cau_lenh,
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
            check=False,
            shell=False,
        )
        if tien_trinh.returncode != 0:
            thong_bao_loi = (tien_trinh.stderr or tien_trinh.stdout or "").strip()
            raise RuntimeError(f"Lỗi khi clone Git repository ({url_sach}): {thong_bao_loi}")
    except subprocess.TimeoutExpired as loi:
        raise TimeoutError(
            f"Quá thời gian ({timeout_seconds}s) khi clone Git repository: {url_sach}"
        ) from loi

    return duong_dan_dich


def don_dep_thu_muc_tam(target_dir: str | Path) -> None:
    """
    Xóa thư mục làm việc tạm thời sau khi phân tích xong.

    Tự động gỡ bỏ thuộc tính read-only để tránh lỗi xung đột trên Windows (đặc biệt thư mục .git).
    """
    duong_dan = Path(target_dir).resolve()
    if not duong_dan.exists():
        return

    # Gỡ thuộc tính read-only trên Windows
    for thu_muc_goc, cac_thu_muc, cac_tep in os.walk(duong_dan):
        for ten_tep in cac_tep:
            tep_day_du = os.path.join(thu_muc_goc, ten_tep)
            try:
                os.chmod(tep_day_du, stat.S_IWRITE)
            except OSError:
                pass
        for ten_thu_muc in cac_thu_muc:
            thu_muc_day_du = os.path.join(thu_muc_goc, ten_thu_muc)
            try:
                os.chmod(thu_muc_day_du, stat.S_IWRITE)
            except OSError:
                pass

    try:
        shutil.rmtree(duong_dan, ignore_errors=True)
    except OSError:
        pass


def _chuan_bi_thu_muc_cuc_bo(duong_dan_nguon: str) -> dict[str, Any]:
    """Xử lý nạp mã nguồn từ thư mục cục bộ có sẵn."""
    duong_dan_cuc_bo = Path(duong_dan_nguon).resolve()
    if not duong_dan_cuc_bo.exists():
        return {
            "status": "error",
            "message": f"Thư mục cục bộ không tồn tại: {duong_dan_nguon}",
        }
    if not duong_dan_cuc_bo.is_dir():
        return {
            "status": "error",
            "message": f"Đường dẫn không phải là thư mục: {duong_dan_nguon}",
        }
    return {
        "status": "ok",
        "working_dir": str(duong_dan_cuc_bo),
        "cleanup_needed": False,
    }


def _chuan_bi_ma_nguon_zip(duong_dan_zip: str, goc_lam_viec: Path) -> dict[str, Any]:
    """Xử lý giải nén file zip vào workspace tạm."""
    tep_zip = Path(duong_dan_zip).resolve()
    if not tep_zip.exists():
        return {"status": "error", "message": f"File zip không tồn tại: {duong_dan_zip}"}
    if not tep_zip.is_file():
        return {"status": "error", "message": f"Đường dẫn không phải là file zip: {duong_dan_zip}"}

    thu_muc_tam = goc_lam_viec / f"zip_{uuid.uuid4().hex[:10]}"
    try:
        thu_muc_giai_nen = giai_nen_zip_an_toan(tep_zip, thu_muc_tam)
        return {
            "status": "ok",
            "working_dir": str(thu_muc_giai_nen),
            "cleanup_needed": True,
        }
    except Exception as loi:  # pylint: disable=broad-exception-caught
        don_dep_thu_muc_tam(thu_muc_tam)
        return {"status": "error", "message": f"Lỗi giải nén file zip: {loi}"}


def _chuan_bi_ma_nguon_github(url_kho: str, goc_lam_viec: Path) -> dict[str, Any]:
    """Xử lý clone repository GitHub vào workspace tạm."""
    thu_muc_tam = goc_lam_viec / f"git_{uuid.uuid4().hex[:10]}"
    try:
        thu_muc_clone = tai_kho_git(url_kho, thu_muc_tam)
        return {
            "status": "ok",
            "working_dir": str(thu_muc_clone),
            "cleanup_needed": True,
        }
    except Exception as loi:  # pylint: disable=broad-exception-caught
        don_dep_thu_muc_tam(thu_muc_tam)
        return {"status": "error", "message": f"Lỗi clone Git repository: {loi}"}


def chuan_bi_ma_nguon(
    source_type: str,
    source_path: str,
    workspace_root: str | Path | None = None,
) -> dict[str, Any]:
    """
    Điều phối nạp mã nguồn vào workspace làm việc an toàn.

    Args:
        source_type: Nhận "local_dir", "zip", hoặc "github".
        source_path: Đường dẫn thư mục, đường dẫn file zip hoặc URL Git repository.
        workspace_root: Thư mục chứa workspace tạm (mặc định backend/workspace).

    Returns:
        dict: {"status": "ok", "working_dir": str, "cleanup_needed": bool}
        hoặc: {"status": "error", "message": str}
    """
    goc_lam_viec = Path(workspace_root).resolve() if workspace_root else DEFAULT_WORKSPACE_ROOT
    goc_lam_viec.mkdir(parents=True, exist_ok=True)

    loai_nguon_chuan = str(source_type).strip().lower()
    if loai_nguon_chuan == "local_dir":
        return _chuan_bi_thu_muc_cuc_bo(source_path)
    if loai_nguon_chuan == "zip":
        return _chuan_bi_ma_nguon_zip(source_path, goc_lam_viec)
    if loai_nguon_chuan == "github":
        return _chuan_bi_ma_nguon_github(source_path, goc_lam_viec)

    return {
        "status": "error",
        "message": (
            f"Loại nguồn không hỗ trợ: '{source_type}'. "
            "Chỉ chấp nhận 'local_dir', 'zip', hoặc 'github'."
        ),
    }
