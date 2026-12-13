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
    zip_file_path = Path(zip_path).resolve()
    if not zip_file_path.exists():
        raise FileNotFoundError(f"Không tìm thấy file zip: {zip_path}")

    dest_dir = Path(extract_to).resolve()
    dest_dir.mkdir(parents=True, exist_ok=True)

    with zipfile.ZipFile(zip_file_path, "r") as archive:
        for member in archive.infolist():
            # Kiểm tra đường dẫn tuyệt đối của từng file con
            target_file = (dest_dir / member.filename).resolve()
            if not target_file.is_relative_to(dest_dir):
                raise ValueError(
                    f"Phát hiện nguy cơ tấn công Zip Slip! File '{member.filename}' "
                    f"nằm ngoài thư mục đích: {dest_dir}"
                )
        archive.extractall(dest_dir)

    return dest_dir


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
    target_path = Path(target_dir).resolve()
    target_path.mkdir(parents=True, exist_ok=True)

    git_exec = shutil.which("git")
    if not git_exec:
        raise FileNotFoundError("Không tìm thấy lệnh git trên hệ thống (vui lòng cài đặt Git).")

    clean_url = str(repo_url).strip()
    cmd = [git_exec, "clone", "--depth", "1", clean_url, str(target_path)]

    try:
        process = subprocess.run(  # nosec B603
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
            check=False,
            shell=False,
        )
        if process.returncode != 0:
            stderr_msg = (process.stderr or process.stdout or "").strip()
            raise RuntimeError(f"Lỗi khi clone Git repository ({clean_url}): {stderr_msg}")
    except subprocess.TimeoutExpired as exc:
        raise TimeoutError(
            f"Quá thời gian ({timeout_seconds}s) khi clone Git repository: {clean_url}"
        ) from exc

    return target_path


def don_dep_thu_muc_tam(target_dir: str | Path) -> None:
    """
    Xóa thư mục làm việc tạm thời sau khi phân tích xong.

    Tự động gỡ bỏ thuộc tính read-only để tránh lỗi xung đột trên Windows (đặc biệt thư mục .git).
    """
    path = Path(target_dir).resolve()
    if not path.exists():
        return

    # Gỡ thuộc tính read-only trên Windows
    for root, dirs, files in os.walk(path):
        for fname in files:
            full_file = os.path.join(root, fname)
            try:
                os.chmod(full_file, stat.S_IWRITE)
            except OSError:
                pass
        for dname in dirs:
            full_dir = os.path.join(root, dname)
            try:
                os.chmod(full_dir, stat.S_IWRITE)
            except OSError:
                pass

    try:
        shutil.rmtree(path, ignore_errors=True)
    except OSError:
        pass


def _chuan_bi_thu_muc_cuc_bo(source_path: str) -> dict[str, Any]:
    """Xử lý nạp mã nguồn từ thư mục cục bộ có sẵn."""
    local_path = Path(source_path).resolve()
    if not local_path.exists():
        return {
            "status": "error",
            "message": f"Thư mục cục bộ không tồn tại: {source_path}",
        }
    if not local_path.is_dir():
        return {
            "status": "error",
            "message": f"Đường dẫn không phải là thư mục: {source_path}",
        }
    return {
        "status": "ok",
        "working_dir": str(local_path),
        "cleanup_needed": False,
    }


def _chuan_bi_ma_nguon_zip(zip_path: str, ws_root: Path) -> dict[str, Any]:
    """Xử lý giải nén file zip vào workspace tạm."""
    zip_file = Path(zip_path).resolve()
    if not zip_file.exists():
        return {"status": "error", "message": f"File zip không tồn tại: {zip_path}"}
    if not zip_file.is_file():
        return {"status": "error", "message": f"Đường dẫn không phải là file zip: {zip_path}"}

    target_ws = ws_root / f"zip_{uuid.uuid4().hex[:10]}"
    try:
        extracted_dir = giai_nen_zip_an_toan(zip_file, target_ws)
        return {
            "status": "ok",
            "working_dir": str(extracted_dir),
            "cleanup_needed": True,
        }
    except Exception as exc:  # pylint: disable=broad-exception-caught
        don_dep_thu_muc_tam(target_ws)
        return {"status": "error", "message": f"Lỗi giải nén file zip: {exc}"}


def _chuan_bi_ma_nguon_github(repo_url: str, ws_root: Path) -> dict[str, Any]:
    """Xử lý clone repository GitHub vào workspace tạm."""
    target_ws = ws_root / f"git_{uuid.uuid4().hex[:10]}"
    try:
        cloned_dir = tai_kho_git(repo_url, target_ws)
        return {
            "status": "ok",
            "working_dir": str(cloned_dir),
            "cleanup_needed": True,
        }
    except Exception as exc:  # pylint: disable=broad-exception-caught
        don_dep_thu_muc_tam(target_ws)
        return {"status": "error", "message": f"Lỗi clone Git repository: {exc}"}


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
    ws_root = Path(workspace_root).resolve() if workspace_root else DEFAULT_WORKSPACE_ROOT
    ws_root.mkdir(parents=True, exist_ok=True)

    normalized_type = str(source_type).strip().lower()
    if normalized_type == "local_dir":
        return _chuan_bi_thu_muc_cuc_bo(source_path)
    if normalized_type == "zip":
        return _chuan_bi_ma_nguon_zip(source_path, ws_root)
    if normalized_type == "github":
        return _chuan_bi_ma_nguon_github(source_path, ws_root)

    return {
        "status": "error",
        "message": (
            f"Loại nguồn không hỗ trợ: '{source_type}'. "
            "Chỉ chấp nhận 'local_dir', 'zip', hoặc 'github'."
        ),
    }
