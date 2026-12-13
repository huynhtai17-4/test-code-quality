"""ViewModel quản lý nghiệp vụ danh sách lỗi mã nguồn (IssueViewModel)."""

from __future__ import annotations

from typing import Any

from PyQt6.QtCore import QObject, pyqtSignal  # pylint: disable=no-name-in-module

from frontend.data.repository.issue_repository import IssueRepository
from frontend.viewmodel.base_viewmodel import BaseViewModel


class IssueViewModel(BaseViewModel):
    """Điều phối luồng dữ liệu và nghiệp vụ cho màn hình Quản lý Lỗi (IssuesView)."""

    issues_loaded = pyqtSignal(list, int)
    issue_updated = pyqtSignal(int, str, object)
    issues_deleted = pyqtSignal(list)
    issue_created = pyqtSignal(dict)
    issue_explained = pyqtSignal(dict)

    def __init__(
        self,
        parent: QObject | None = None,
        repository: IssueRepository | None = None,
    ) -> None:
        super().__init__(parent)
        self._repository = repository or IssueRepository()

    def tai_danh_sach_loi_phien(self, session_id: int) -> None:
        """Tải danh sách lỗi của phiên phân tích từ máy chủ qua Repository."""
        def _do_load() -> dict[str, Any]:
            return self._repository.lay_danh_sach_loi(session_id)

        def _on_success(response: dict[str, Any]) -> None:
            raw_issues = response.get("issues") or response.get("data") or []
            issues = list(raw_issues) if isinstance(raw_issues, list) else []
            self.issues_loaded.emit(issues, session_id)
            self.status_message.emit(f"Đã nạp {len(issues)} lỗi của phiên #{session_id}.")

        def _on_error(error_msg: str) -> None:
            self.error_occurred.emit(error_msg)
            self.status_message.emit(f"Lỗi tải danh sách lỗi: {error_msg}")

        self._chay_tac_vu_bat_dong_bo(
            task_fn=_do_load,
            on_success=_on_success,
            on_error=_on_error,
            loading_status=f"Đang tải danh sách lỗi phiên #{session_id}...",
        )

    def cap_nhat_mot_loi(self, issue_id: int, status: str, note: str | None = None) -> None:
        """Cập nhật trạng thái hoặc ghi chú của lỗi qua Repository."""
        def _do_update() -> dict[str, Any]:
            return self._repository.cap_nhat_trang_thai_loi(issue_id, status, note)

        def _on_success(_response: dict[str, Any]) -> None:
            self.issue_updated.emit(issue_id, status, note)
            self.status_message.emit(f"Đã cập nhật lỗi #{issue_id}.")

        self._chay_tac_vu_bat_dong_bo(
            task_fn=_do_update,
            on_success=_on_success,
            loading_status=f"Đang cập nhật lỗi #{issue_id}...",
        )

    def cap_nhat_hang_loat_trang_thai(self, issue_ids: list[int], new_status: str) -> None:
        """Cập nhật trạng thái hàng loạt cho nhiều lỗi."""
        if not issue_ids:
            return

        def _do_batch() -> list[int]:
            return self._repository.cap_nhat_hang_loat_trang_thai(issue_ids, new_status)

        def _on_success(response: Any) -> None:
            raw = response.get("data", []) if isinstance(response, dict) else response
            succeeded_ids = list(raw) if isinstance(raw, list) else []
            for iid in succeeded_ids:
                self.issue_updated.emit(iid, new_status, None)
            self.status_message.emit(
                f"Đã đổi trạng thái {len(succeeded_ids)} lỗi thành công."
            )

        self._chay_tac_vu_bat_dong_bo(
            task_fn=_do_batch,
            on_success=_on_success,
            loading_status=f"Đang đổi trạng thái {len(issue_ids)} lỗi...",
        )

    def xoa_nhieu_loi(self, issue_ids: list[int]) -> None:
        """Xóa một hoặc nhiều lỗi khỏi hệ thống."""
        if not issue_ids:
            return

        def _do_delete() -> list[int]:
            return self._repository.xoa_nhieu_loi(issue_ids)

        def _on_success(response: Any) -> None:
            raw = response.get("data", []) if isinstance(response, dict) else response
            deleted_ids = list(raw) if isinstance(raw, list) else []
            self.issues_deleted.emit(deleted_ids)
            self.status_message.emit(f"Đã xóa thành công {len(deleted_ids)} lỗi.")

        self._chay_tac_vu_bat_dong_bo(
            task_fn=_do_delete,
            on_success=_on_success,
            loading_status=f"Đang xóa {len(issue_ids)} lỗi...",
        )

    def them_loi_thu_cong(self, session_id: int, issue_data: dict[str, Any]) -> None:
        """Thêm mới một lỗi ghi nhận thủ công vào phiên phân tích."""
        fpath = str(issue_data.get("file_path", "")).strip()
        line = issue_data.get("line_number")
        sev = str(issue_data.get("severity", "medium"))
        msg = str(issue_data.get("message", "")).strip()
        note = issue_data.get("note")

        def _do_create() -> dict[str, Any]:
            return self._repository.them_loi_thu_cong(
                session_id=session_id,
                file_path=fpath,
                line_number=line,
                severity=sev,
                message=msg,
                note=note,
            )

        def _on_success(response: dict[str, Any]) -> None:
            created = response.get("issue") or response.get("data") or {}
            self.issue_created.emit(created)
            self.status_message.emit("Thêm lỗi thủ công thành công.")
            self.tai_danh_sach_loi_phien(session_id)

        self._chay_tac_vu_bat_dong_bo(
            task_fn=_do_create,
            on_success=_on_success,
            loading_status="Đang lưu lỗi thủ công...",
        )

    def yeu_cau_ai_giai_thich_loi(self, issue_id: int) -> None:
        """Yêu cầu AI phân tích chuyên sâu và đề xuất sửa lỗi qua Repository."""
        def _do_explain() -> dict[str, Any]:
            return self._repository.yeu_cau_ai_giai_thich_loi(issue_id)

        def _on_success(response: dict[str, Any]) -> None:
            updated_issue = response.get("data") or response
            self.issue_explained.emit(updated_issue)
            self.status_message.emit(f"Đã phân tích xong lỗi #{issue_id} bằng AI.")

        def _on_error(error_msg: str) -> None:
            self.error_occurred.emit(error_msg)
            self.status_message.emit(f"Phân tích AI thất bại: {error_msg}")

        self._chay_tac_vu_bat_dong_bo(
            task_fn=_do_explain,
            on_success=_on_success,
            on_error=_on_error,
            loading_status=f"Đang gửi lỗi #{issue_id} tới AI...",
        )
