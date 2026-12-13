"""ViewModel quản lý nghiệp vụ phân tích và xuất báo cáo (AnalysisViewModel)."""

from __future__ import annotations

import logging
from typing import Any

from PyQt6.QtCore import QObject, pyqtSignal  # pylint: disable=no-name-in-module

from frontend.data.repository.analysis_repository import AnalysisRepository
from frontend.data.repository.workers.analysis_worker import AnalysisWorker
from frontend.viewmodel.base_viewmodel import BaseViewModel

logger = logging.getLogger(__name__)


class AnalysisViewModel(BaseViewModel):
    """Điều phối luồng chạy phân tích nền và xuất báo cáo cho màn hình Phân tích."""

    analysis_progress = pyqtSignal(str, int)
    analysis_finished = pyqtSignal(dict)
    analysis_failed = pyqtSignal(str)
    report_exported = pyqtSignal(str)

    def __init__(
        self,
        parent: QObject | None = None,
        repository: AnalysisRepository | None = None,
    ) -> None:
        super().__init__(parent)
        self._repository = repository or AnalysisRepository()
        self._analysis_worker: AnalysisWorker | None = None

    def bat_dau_phan_tich(self, project_id: int) -> None:
        """Khởi động luồng chạy phân tích mã nguồn thời gian thực."""
        self.huy_phan_tich()

        self.status_message.emit("Đang khởi tạo phiên phân tích...")
        self.loading_changed.emit(True)

        worker = AnalysisWorker(project_id, self)
        worker.progress.connect(self._on_progress)
        worker.finished.connect(self._on_finished)
        worker.failed.connect(self._on_failed)

        self._analysis_worker = worker
        worker.start()

    def huy_phan_tich(self) -> None:
        """Hủy bỏ phiên phân tích đang chạy."""
        if self._analysis_worker and self._analysis_worker.isRunning():
            self._analysis_worker.cancel()
            self._analysis_worker = None
            self.loading_changed.emit(False)
            self.status_message.emit("Đã hủy quá trình phân tích.")

    def _on_progress(self, msg: str, pct: int) -> None:
        """Chuyển tiếp tín hiệu tiến độ phân tích."""
        self.analysis_progress.emit(msg, pct)
        self.status_message.emit(f"[{pct}%] {msg}")

    def _on_finished(self, response: dict[str, Any]) -> None:
        """Xử lý khi hoàn tất phân tích thành công."""
        self._analysis_worker = None
        self.loading_changed.emit(False)
        self.analysis_finished.emit(response)
        self.status_message.emit("Quá trình phân tích hoàn tất.")

    def _on_failed(self, error_msg: str) -> None:
        """Xử lý khi phân tích gặp sự cố."""
        self._analysis_worker = None
        self.loading_changed.emit(False)
        self.analysis_failed.emit(error_msg)
        self.status_message.emit(f"Phân tích thất bại: {error_msg}")

    def luu_tep_bao_cao_html(self, file_path: str, html_content: str) -> None:
        """Lưu nội dung báo cáo HTML vào tệp tin chỉ định qua Repository."""
        try:
            self._repository.luu_tep_bao_cao_html(file_path, html_content)
            self.report_exported.emit(file_path)
            self.status_message.emit(f"Đã xuất báo cáo thành công: {file_path}")
        except OSError as err:
            logger.error("Lỗi khi lưu tệp báo cáo: %s", err)
            self.error_occurred.emit(f"Không thể ghi tệp báo cáo: {err}")

    @staticmethod
    def gom_loi_nghiem_trong_va_cao(
        session_id: int | None,
        data: dict[str, Any],
    ) -> list[dict[str, Any]]:
        """Lọc và trả về danh sách lỗi Critical / High từ dữ liệu hoặc Repository."""
        return AnalysisRepository.gom_loi_nghiem_trong_va_cao(session_id, data)
