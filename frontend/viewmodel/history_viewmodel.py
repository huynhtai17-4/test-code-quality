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
        self._kho_du_lieu = repository or HistoryRepository()

    def tai_lich_su_du_an(self, project_id: int) -> None:
        """Tải danh sách các phiên kiểm định của dự án qua Repository."""
        def _thuc_hien_tai() -> dict[str, Any]:
            return self._kho_du_lieu.lay_lich_su_quet(project_id)

        def _khi_thanh_cong(phan_hoi: dict[str, Any]) -> None:
            ds_phien_tho = phan_hoi.get("history") or phan_hoi.get("data") or []
            ds_phien = list(ds_phien_tho) if isinstance(ds_phien_tho, list) else []
            self.history_loaded.emit(ds_phien, project_id)
            self.status_message.emit(f"Đã tải {len(ds_phien)} phiên phân tích trong lịch sử.")

        def _khi_loi(thong_bao_loi: str) -> None:
            self.error_occurred.emit(thong_bao_loi)
            self.status_message.emit(f"Lỗi tải lịch sử quét: {thong_bao_loi}")

        self._chay_tac_vu_bat_dong_bo(
            task_fn=_thuc_hien_tai,
            on_success=_khi_thanh_cong,
            on_error=_khi_loi,
            loading_status=f"Đang tải lịch sử phiên quét dự án #{project_id}...",
        )

    def xoa_phien_quet(self, session_id: int) -> None:
        """Xóa một phiên kiểm định khỏi lịch sử qua Repository."""
        def _thuc_hien_xoa() -> dict[str, Any]:
            return self._kho_du_lieu.xoa_lich_su_quet(session_id)

        def _khi_thanh_cong(_phan_hoi: dict[str, Any]) -> None:
            self.session_deleted.emit(session_id)
            self.status_message.emit(f"Đã xóa phiên #{session_id} khỏi lịch sử.")

        self._chay_tac_vu_bat_dong_bo(
            task_fn=_thuc_hien_xoa,
            on_success=_khi_thanh_cong,
            loading_status=f"Đang xóa phiên #{session_id}...",
        )
