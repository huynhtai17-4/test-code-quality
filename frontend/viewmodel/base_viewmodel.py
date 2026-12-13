"""Lớp ViewModel cơ sở (BaseViewModel) cho tầng ViewModel theo kiến trúc MVVM."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from PyQt6.QtCore import QObject, pyqtSignal  # pylint: disable=no-name-in-module

from frontend.data.repository.workers.request_worker import RequestWorker


class BaseViewModel(QObject):  # pylint: disable=too-few-public-methods
    """
    ViewModel cơ sở quản lý vòng đời luồng RequestWorker và truyền tín hiệu trạng thái.
    """

    status_message = pyqtSignal(str)
    error_occurred = pyqtSignal(str)
    loading_changed = pyqtSignal(bool)

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._active_worker: RequestWorker | None = None

    def huy_tien_trinh_nen_dang_chay(self) -> None:
        """Ngắt kết nối tín hiệu an toàn và hủy bỏ tác vụ nền đang thực thi nếu có."""
        worker = self._active_worker
        if worker is None:
            return
        self._active_worker = None
        for sig in (worker.finished, worker.failed):
            try:
                sig.disconnect()
            except (TypeError, RuntimeError):
                pass
        worker.cancel()
        self.loading_changed.emit(False)

    def _chay_tac_vu_bat_dong_bo(
        self,
        task_fn: Callable[[], Any],
        on_success: Callable[[Any], None],
        on_error: Callable[[str], None] | None = None,
        loading_status: str | None = None,
    ) -> None:
        """Thực thi một hàm đồng bộ bất đồng bộ qua RequestWorker."""
        self.huy_tien_trinh_nen_dang_chay()

        if loading_status:
            self.status_message.emit(loading_status)
        self.loading_changed.emit(True)

        worker = RequestWorker(task_fn, parent=self)

        def _handle_finished(result: Any) -> None:
            if self._active_worker is not worker:
                return
            self._active_worker = None
            self.loading_changed.emit(False)
            on_success(result)

        def _handle_failed(err_msg: str) -> None:
            if self._active_worker is not worker:
                return
            self._active_worker = None
            self.loading_changed.emit(False)
            if on_error:
                on_error(err_msg)
            else:
                self.error_occurred.emit(err_msg)

        worker.finished.connect(_handle_finished)
        worker.failed.connect(_handle_failed)

        self._active_worker = worker
        worker.start()
