"""Handler xử lý các yêu cầu CRUD cho đối tượng dự án (projects)."""

from typing import Any

from backend.data.repository import project_repository, session_repository
from backend.handlers._base import phan_hoi_loi, doc_so_nguyen_duong, phan_hoi_thanh_cong


def xu_ly_tao_du_an(data: dict[str, Any]) -> dict[str, Any]:
    """Xử lý thêm mới dự án vào hệ thống.

    Yêu cầu các trường: 'name', 'source_path' (hoặc 'path').
    """
    try:
        name = str(data.get("name", "")).strip()
        if not name:
            return phan_hoi_loi("Tên dự án (name) không được để trống")

        source_path = str(data.get("source_path") or data.get("path") or "").strip()
        if not source_path:
            return phan_hoi_loi("Đường dẫn mã nguồn (source_path) không được để trống")

        description = data.get("description")
        language = str(data.get("language") or "python").strip()

        proj_id = project_repository.tao_du_an(
            name=name,
            path=source_path,
            description=description,
            language=language,
        )
        return phan_hoi_thanh_cong({"project_id": proj_id})
    except Exception as exc:  # pylint: disable=broad-exception-caught
        return phan_hoi_loi(f"Lỗi khi tạo dự án: {exc}")


def xu_ly_danh_sach_du_an(_data: dict[str, Any]) -> dict[str, Any]:
    """Lấy danh sách tất cả các dự án đã đăng ký trong hệ thống."""
    try:
        projects = project_repository.lay_tat_ca_du_an()
        for proj in projects:
            sessions = session_repository.lay_lich_su_phien_theo_du_an(proj["id"], limit=1)
            if sessions:
                proj["latest_session"] = sessions[0]
        return phan_hoi_thanh_cong(projects)
    except Exception as exc:  # pylint: disable=broad-exception-caught
        return phan_hoi_loi(f"Lỗi khi lấy danh sách dự án: {exc}")


def xu_ly_chi_tiet_du_an(data: dict[str, Any]) -> dict[str, Any]:
    """Lấy thông tin chi tiết một dự án theo project_id."""
    try:
        project_id = doc_so_nguyen_duong(data.get("project_id"), "project_id")
        project = project_repository.lay_du_an_theo_id(project_id)
        if not project:
            return phan_hoi_loi(f"Không tìm thấy dự án với ID = {project_id}")
        sessions = session_repository.lay_lich_su_phien_theo_du_an(project_id, limit=1)
        if sessions:
            project["latest_session"] = sessions[0]
        return phan_hoi_thanh_cong(project)
    except Exception as exc:  # pylint: disable=broad-exception-caught
        return phan_hoi_loi(f"Lỗi khi lấy thông tin dự án: {exc}")


def xu_ly_cap_nhat_du_an(data: dict[str, Any]) -> dict[str, Any]:
    """Cập nhật thông tin dự án (name, path/source_path, description, language)."""
    try:
        project_id = doc_so_nguyen_duong(data.get("project_id"), "project_id")

        fields: dict[str, Any] = {}
        if "name" in data and str(data["name"]).strip():
            fields["name"] = str(data["name"]).strip()
        if "path" in data and str(data["path"]).strip():
            fields["path"] = str(data["path"]).strip()
        elif "source_path" in data and str(data["source_path"]).strip():
            fields["path"] = str(data["source_path"]).strip()
        if "description" in data:
            fields["description"] = data["description"]
        if "language" in data and str(data["language"]).strip():
            fields["language"] = str(data["language"]).strip()

        if not fields:
            return phan_hoi_loi("Không có trường dữ liệu hợp lệ để cập nhật")

        updated = project_repository.cap_nhat_du_an(project_id, **fields)
        return phan_hoi_thanh_cong({"updated": updated})
    except Exception as exc:  # pylint: disable=broad-exception-caught
        return phan_hoi_loi(f"Lỗi khi cập nhật dự án: {exc}")


def xu_ly_xoa_du_an(data: dict[str, Any]) -> dict[str, Any]:
    """Xóa dự án theo project_id (tự động xóa kèm các session và issue liên quan)."""
    try:
        project_id = doc_so_nguyen_duong(data.get("project_id"), "project_id")
        deleted = project_repository.xoa_du_an(project_id)
        return phan_hoi_thanh_cong({"deleted": deleted})
    except Exception as exc:  # pylint: disable=broad-exception-caught
        return phan_hoi_loi(f"Lỗi khi xóa dự án: {exc}")
