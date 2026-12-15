"""ViewModel quản lý nghiệp vụ danh sách và CRUD dự án (ProjectViewModel)."""

from __future__ import annotations

from typing import Any

from PyQt6.QtCore import QObject, pyqtSignal  # pylint: disable=no-name-in-module

from frontend.data.repository.project_repository import ProjectRepository
from frontend.viewmodel.base_viewmodel import BaseViewModel


class ProjectViewModel(BaseViewModel):
    """Điều phối luồng dữ liệu và nghiệp vụ cho màn hình Quản lý Dự án."""

    projects_loaded = pyqtSignal(list)
    project_created = pyqtSignal(dict)
    project_updated = pyqtSignal(dict)
    project_deleted = pyqtSignal(int, str)

    def __init__(
        self,
        parent: QObject | None = None,
        repository: ProjectRepository | None = None,
    ) -> None:
        super().__init__(parent)
        self._kho_du_lieu = repository or ProjectRepository()

    def tai_danh_sach_du_an(self) -> None:
        """Tải danh sách dự án từ máy chủ qua Repository."""
        self._chay_tac_vu_bat_dong_bo(
            task_fn=self._kho_du_lieu.lay_danh_sach_du_an,
            on_success=self._khi_tai_thanh_cong,
            on_error=self._khi_tai_that_bai,
            loading_status="Đang tải danh sách dự án...",
        )

    def _khi_tai_thanh_cong(self, phan_hoi: dict[str, Any]) -> None:
        """Xử lý khi danh sách dự án được tải về thành công."""
        ds_du_an = phan_hoi.get("projects") or phan_hoi.get("data") or []
        if isinstance(ds_du_an, list):
            self.projects_loaded.emit(ds_du_an)
            self.status_message.emit(f"Đã tải {len(ds_du_an)} dự án.")
        else:
            self.projects_loaded.emit([])
            self.status_message.emit("Đã tải 0 dự án.")

    def _khi_tai_that_bai(self, thong_bao_loi: str) -> None:
        """Xử lý khi tải danh sách dự án thất bại."""
        self.error_occurred.emit(thong_bao_loi)
        self.status_message.emit(f"Lỗi kết nối: {thong_bao_loi}")

    def tao_du_an(self, data: dict[str, str]) -> None:
        """Thêm mới một dự án vào cơ sở dữ liệu qua Repository."""
        ten_du_an = data.get("name", "")
        duong_dan = data.get("path", "")
        mo_ta = data.get("description", "")
        loai_nguon = data.get("source_type", "local")

        def _thuc_hien_tao() -> dict[str, Any]:
            return self._kho_du_lieu.tao_du_an(
                name=ten_du_an,
                path=duong_dan,
                desc=mo_ta,
                source_type=loai_nguon,
            )

        def _khi_thanh_cong(phan_hoi: dict[str, Any]) -> None:
            du_an_moi = phan_hoi.get("project") or phan_hoi.get("data") or {}
            self.project_created.emit(du_an_moi)
            self.status_message.emit(f"Đã thêm dự án '{ten_du_an}' thành công.")
            self.tai_danh_sach_du_an()

        self._chay_tac_vu_bat_dong_bo(
            task_fn=_thuc_hien_tao,
            on_success=_khi_thanh_cong,
            loading_status=f"Đang thêm dự án '{ten_du_an}'...",
        )

    def cap_nhat_du_an(self, project_id: int, data: dict[str, str]) -> None:
        """Cập nhật thông tin dự án qua Repository."""
        ten_du_an = data.get("name", "")
        duong_dan = data.get("path", "")
        mo_ta = data.get("description", "")
        loai_nguon = data.get("source_type", "local")

        def _thuc_hien_cap_nhat() -> dict[str, Any]:
            return self._kho_du_lieu.cap_nhat_du_an(
                project_id,
                name=ten_du_an,
                path=duong_dan,
                description=mo_ta,
                source_type=loai_nguon,
            )

        def _khi_thanh_cong(phan_hoi: dict[str, Any]) -> None:
            du_an_cap_nhat = phan_hoi.get("project") or phan_hoi.get("data") or {}
            self.project_updated.emit(du_an_cap_nhat)
            self.status_message.emit(f"Cập nhật dự án '{ten_du_an}' thành công.")
            self.tai_danh_sach_du_an()

        self._chay_tac_vu_bat_dong_bo(
            task_fn=_thuc_hien_cap_nhat,
            on_success=_khi_thanh_cong,
            loading_status=f"Đang cập nhật dự án '{ten_du_an}'...",
        )

    def xoa_du_an(self, project_id: int, project_name: str) -> None:
        """Xóa dự án khỏi hệ thống qua Repository."""
        def _thuc_hien_xoa() -> dict[str, Any]:
            return self._kho_du_lieu.xoa_du_an(project_id)

        def _khi_thanh_cong(_phan_hoi: dict[str, Any]) -> None:
            self.project_deleted.emit(project_id, project_name)
            self.status_message.emit(f"Đã xóa dự án '{project_name}' thành công.")
            self.tai_danh_sach_du_an()

        self._chay_tac_vu_bat_dong_bo(
            task_fn=_thuc_hien_xoa,
            on_success=_khi_thanh_cong,
            loading_status=f"Đang xóa dự án '{project_name}'...",
        )
