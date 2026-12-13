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
        self._repository = repository or ProjectRepository()

    def tai_danh_sach_du_an(self) -> None:
        """Tải danh sách dự án từ máy chủ qua Repository."""
        self._chay_tac_vu_bat_dong_bo(
            task_fn=self._repository.lay_danh_sach_du_an,
            on_success=self._on_load_success,
            on_error=self._on_load_failed,
            loading_status="Đang tải danh sách dự án...",
        )

    def _on_load_success(self, response: dict[str, Any]) -> None:
        """Xử lý khi danh sách dự án được tải về thành công."""
        projects = response.get("projects") or response.get("data") or []
        if isinstance(projects, list):
            self.projects_loaded.emit(projects)
            self.status_message.emit(f"Đã tải {len(projects)} dự án.")
        else:
            self.projects_loaded.emit([])
            self.status_message.emit("Đã tải 0 dự án.")

    def _on_load_failed(self, error_msg: str) -> None:
        """Xử lý khi tải danh sách dự án thất bại."""
        self.error_occurred.emit(error_msg)
        self.status_message.emit(f"Lỗi kết nối: {error_msg}")

    def tao_du_an(self, data: dict[str, str]) -> None:
        """Thêm mới một dự án vào cơ sở dữ liệu qua Repository."""
        name = data.get("name", "")
        path = data.get("path", "")
        desc = data.get("description", "")
        source_type = data.get("source_type", "local")

        def _do_create() -> dict[str, Any]:
            return self._repository.tao_du_an(
                name=name,
                path=path,
                desc=desc,
                source_type=source_type,
            )

        def _on_success(response: dict[str, Any]) -> None:
            created = response.get("project") or response.get("data") or {}
            self.project_created.emit(created)
            self.status_message.emit(f"Đã thêm dự án '{name}' thành công.")
            self.tai_danh_sach_du_an()

        self._chay_tac_vu_bat_dong_bo(
            task_fn=_do_create,
            on_success=_on_success,
            loading_status=f"Đang thêm dự án '{name}'...",
        )

    def cap_nhat_du_an(self, project_id: int, data: dict[str, str]) -> None:
        """Cập nhật thông tin dự án qua Repository."""
        name = data.get("name", "")
        path = data.get("path", "")
        desc = data.get("description", "")
        source_type = data.get("source_type", "local")

        def _do_update() -> dict[str, Any]:
            return self._repository.cap_nhat_du_an(
                project_id,
                name=name,
                path=path,
                description=desc,
                source_type=source_type,
            )

        def _on_success(response: dict[str, Any]) -> None:
            updated = response.get("project") or response.get("data") or {}
            self.project_updated.emit(updated)
            self.status_message.emit(f"Cập nhật dự án '{name}' thành công.")
            self.tai_danh_sach_du_an()

        self._chay_tac_vu_bat_dong_bo(
            task_fn=_do_update,
            on_success=_on_success,
            loading_status=f"Đang cập nhật dự án '{name}'...",
        )

    def xoa_du_an(self, project_id: int, project_name: str) -> None:
        """Xóa dự án khỏi hệ thống qua Repository."""
        def _do_delete() -> dict[str, Any]:
            return self._repository.xoa_du_an(project_id)

        def _on_success(_response: dict[str, Any]) -> None:
            self.project_deleted.emit(project_id, project_name)
            self.status_message.emit(f"Đã xóa dự án '{project_name}' thành công.")
            self.tai_danh_sach_du_an()

        self._chay_tac_vu_bat_dong_bo(
            task_fn=_do_delete,
            on_success=_on_success,
            loading_status=f"Đang xóa dự án '{project_name}'...",
        )
