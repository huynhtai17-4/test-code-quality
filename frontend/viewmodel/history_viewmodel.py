"""ViewModel quản lý nghiệp vụ lịch sử quét và đối chiếu phiên (HistoryViewModel)."""

from __future__ import annotations

from typing import Any

from PyQt6.QtCore import QObject, pyqtSignal  # pylint: disable=no-name-in-module

from frontend.data.repository.history_repository import HistoryRepository
from frontend.viewmodel.base_viewmodel import BaseViewModel


class HistoryViewModel(BaseViewModel):
    """Điều phối luồng dữ liệu và nghiệp vụ cho màn hình Lịch sử (HistoryView)."""

    history_loaded = pyqtSignal(list, int)
    session_deleted = pyqtSignal(int)

    def __init__(
        self,
        parent: QObject | None = None,
        repository: HistoryRepository | None = None,
    ) -> None:
        super().__init__(parent)
        self._repository = repository or HistoryRepository()

    def tai_lich_su_du_an(self, project_id: int) -> None:
        """Tải danh sách các phiên kiểm định của dự án qua Repository."""
        def _do_load() -> dict[str, Any]:
            return self._repository.lay_lich_su_quet(project_id)

        def _on_success(response: dict[str, Any]) -> None:
            raw_sessions = response.get("history") or response.get("data") or []
            sessions = list(raw_sessions) if isinstance(raw_sessions, list) else []
            self.history_loaded.emit(sessions, project_id)
            self.status_message.emit(f"Đã tải {len(sessions)} phiên phân tích trong lịch sử.")

        def _on_error(error_msg: str) -> None:
            self.error_occurred.emit(error_msg)
            self.status_message.emit(f"Lỗi tải lịch sử quét: {error_msg}")

        self._chay_tac_vu_bat_dong_bo(
            task_fn=_do_load,
            on_success=_on_success,
            on_error=_on_error,
            loading_status=f"Đang tải lịch sử phiên quét dự án #{project_id}...",
        )

    def xoa_phien_quet(self, session_id: int) -> None:
        """Xóa một phiên kiểm định khỏi lịch sử qua Repository."""
        def _do_delete() -> dict[str, Any]:
            return self._repository.xoa_lich_su_quet(session_id)

        def _on_success(_response: dict[str, Any]) -> None:
            self.session_deleted.emit(session_id)
            self.status_message.emit(f"Đã xóa phiên #{session_id} khỏi lịch sử.")

        self._chay_tac_vu_bat_dong_bo(
            task_fn=_do_delete,
            on_success=_on_success,
            loading_status=f"Đang xóa phiên #{session_id}...",
        )
