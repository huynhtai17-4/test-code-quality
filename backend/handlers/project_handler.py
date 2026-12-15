"""Handler xử lý các yêu cầu CRUD cho đối tượng dự án (projects)."""

from typing import Any

from backend.data.repository import project_repository, session_repository
from backend.handlers._base import phan_hoi_loi, doc_so_nguyen_duong, phan_hoi_thanh_cong


def xu_ly_tao_du_an(data: dict[str, Any]) -> dict[str, Any]:
    """Xử lý thêm mới dự án vào hệ thống.

    Yêu cầu các trường: 'name', 'source_path' (hoặc 'path').
    """
    try:
        ten_du_an = str(data.get("name", "")).strip()
        if not ten_du_an:
            return phan_hoi_loi("Tên dự án (name) không được để trống")

        duong_dan_nguon = str(data.get("source_path") or data.get("path") or "").strip()
        if not duong_dan_nguon:
            return phan_hoi_loi("Đường dẫn mã nguồn (source_path) không được để trống")

        mo_ta = data.get("description")
        ngon_ngu = str(data.get("language") or "python").strip()

        ma_du_an = project_repository.tao_du_an(
            name=ten_du_an,
            path=duong_dan_nguon,
            description=mo_ta,
            language=ngon_ngu,
        )
        return phan_hoi_thanh_cong({"project_id": ma_du_an})
    except Exception as loi:  # pylint: disable=broad-exception-caught
        return phan_hoi_loi(f"Lỗi khi tạo dự án: {loi}")


def xu_ly_danh_sach_du_an(_du_lieu: dict[str, Any]) -> dict[str, Any]:
    """Lấy danh sách tất cả các dự án đã đăng ký trong hệ thống."""
    try:
        danh_sach_du_an = project_repository.lay_tat_ca_du_an()
        for du_an in danh_sach_du_an:
            cac_phien = session_repository.lay_lich_su_phien_theo_du_an(du_an["id"], limit=1)
            if cac_phien:
                du_an["latest_session"] = cac_phien[0]
        return phan_hoi_thanh_cong(danh_sach_du_an)
    except Exception as loi:  # pylint: disable=broad-exception-caught
        return phan_hoi_loi(f"Lỗi khi lấy danh sách dự án: {loi}")


def xu_ly_chi_tiet_du_an(data: dict[str, Any]) -> dict[str, Any]:
    """Lấy thông tin chi tiết một dự án theo project_id."""
    try:
        ma_du_an = doc_so_nguyen_duong(data.get("project_id"), "project_id")
        du_an = project_repository.lay_du_an_theo_id(ma_du_an)
        if not du_an:
            return phan_hoi_loi(f"Không tìm thấy dự án với ID = {ma_du_an}")
        cac_phien = session_repository.lay_lich_su_phien_theo_du_an(ma_du_an, limit=1)
        if cac_phien:
            du_an["latest_session"] = cac_phien[0]
        return phan_hoi_thanh_cong(du_an)
    except Exception as loi:  # pylint: disable=broad-exception-caught
        return phan_hoi_loi(f"Lỗi khi lấy thông tin dự án: {loi}")


def xu_ly_cap_nhat_du_an(data: dict[str, Any]) -> dict[str, Any]:
    """Cập nhật thông tin dự án (name, path/source_path, description, language)."""
    try:
        ma_du_an = doc_so_nguyen_duong(data.get("project_id"), "project_id")

        truong_cap_nhat: dict[str, Any] = {}
        if "name" in data and str(data["name"]).strip():
            truong_cap_nhat["name"] = str(data["name"]).strip()
        if "path" in data and str(data["path"]).strip():
            truong_cap_nhat["path"] = str(data["path"]).strip()
        elif "source_path" in data and str(data["source_path"]).strip():
            truong_cap_nhat["path"] = str(data["source_path"]).strip()
        if "description" in data:
            truong_cap_nhat["description"] = data["description"]
        if "language" in data and str(data["language"]).strip():
            truong_cap_nhat["language"] = str(data["language"]).strip()

        if not truong_cap_nhat:
            return phan_hoi_loi("Không có trường dữ liệu hợp lệ để cập nhật")

        da_cap_nhat = project_repository.cap_nhat_du_an(ma_du_an, **truong_cap_nhat)
        return phan_hoi_thanh_cong({"updated": da_cap_nhat})
    except Exception as loi:  # pylint: disable=broad-exception-caught
        return phan_hoi_loi(f"Lỗi khi cập nhật dự án: {loi}")


def xu_ly_xoa_du_an(data: dict[str, Any]) -> dict[str, Any]:
    """Xóa dự án theo project_id (tự động xóa kèm các session và issue liên quan)."""
    try:
        ma_du_an = doc_so_nguyen_duong(data.get("project_id"), "project_id")
        da_xoa = project_repository.xoa_du_an(ma_du_an)
        return phan_hoi_thanh_cong({"deleted": da_xoa})
    except Exception as loi:  # pylint: disable=broad-exception-caught
        return phan_hoi_loi(f"Lỗi khi xóa dự án: {loi}")
