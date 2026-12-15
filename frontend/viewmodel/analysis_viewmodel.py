"""ViewModel quản lý nghiệp vụ phân tích và xuất báo cáo (AnalysisViewModel)."""

from __future__ import annotations

import logging
from typing import Any

from PyQt6.QtCore import QObject, pyqtSignal  # pylint: disable=no-name-in-module

from frontend.data.repository.analysis_repository import AnalysisRepository
from frontend.data.repository.workers.analysis_worker import AnalysisWorker
from frontend.viewmodel.base_viewmodel import BaseViewModel, dung_luong_nen_an_toan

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
        self._kho_du_lieu = repository or AnalysisRepository()
        self._luong_phan_tich: AnalysisWorker | None = None

    def bat_dau_phan_tich(self, project_id: int) -> None:
        """Khởi động luồng chạy phân tích mã nguồn thời gian thực."""
        self.huy_phan_tich()

        self.status_message.emit("Đang khởi tạo phiên phân tích...")
        self.loading_changed.emit(True)

        luong = AnalysisWorker(project_id, self)
        luong.progress.connect(self._khi_co_tien_do)
        luong.finished.connect(self._khi_hoan_tat)
        luong.failed.connect(self._khi_that_bai)

        self._luong_phan_tich = luong
        luong.start()

    def huy_phan_tich(self) -> None:
        """Hủy bỏ phiên phân tích đang chạy."""
        luong = self._luong_phan_tich
        if luong and luong.isRunning():
            self._luong_phan_tich = None
            dung_luong_nen_an_toan(luong, cho_ket_thuc=False)
            self.loading_changed.emit(False)
            self.status_message.emit("Đã hủy quá trình phân tích.")

    def dung_khi_dong(self) -> None:
        """Dừng mọi luồng phân tích và tác vụ nền khi đóng ứng dụng."""
        super().dung_khi_dong()
        luong = self._luong_phan_tich
        self._luong_phan_tich = None
        dung_luong_nen_an_toan(luong, cho_ket_thuc=True)

    def _khi_co_tien_do(self, thong_diep: str, phan_tram: int) -> None:
        """Chuyển tiếp tín hiệu tiến độ phân tích."""
        self.analysis_progress.emit(thong_diep, phan_tram)
        self.status_message.emit(f"[{phan_tram}%] {thong_diep}")

    def _khi_hoan_tat(self, phan_hoi: dict[str, Any]) -> None:
        """Xử lý khi hoàn tất phân tích thành công."""
        self._luong_phan_tich = None
        self.loading_changed.emit(False)
        self.analysis_finished.emit(phan_hoi)
        self.status_message.emit("Quá trình phân tích hoàn tất.")

    def _khi_that_bai(self, thong_bao_loi: str) -> None:
        """Xử lý khi phân tích gặp sự cố."""
        self._luong_phan_tich = None
        self.loading_changed.emit(False)
        self.analysis_failed.emit(thong_bao_loi)
        self.status_message.emit(f"Phân tích thất bại: {thong_bao_loi}")

    def luu_tep_bao_cao_html(self, file_path: str, html_content: str) -> None:
        """Lưu nội dung báo cáo HTML vào tệp tin chỉ định qua Repository."""
        try:
            self._kho_du_lieu.luu_tep_bao_cao_html(file_path, html_content)
            self.report_exported.emit(file_path)
            self.status_message.emit(f"Đã xuất báo cáo thành công: {file_path}")
        except OSError as ngoai_le:
            logger.error("Lỗi khi lưu tệp báo cáo: %s", ngoai_le)
            self.error_occurred.emit(f"Không thể ghi tệp báo cáo: {ngoai_le}")

    @staticmethod
    def gom_loi_nghiem_trong_va_cao(
        session_id: int | None,
        data: dict[str, Any],
    ) -> list[dict[str, Any]]:
        """Lọc và trả về danh sách lỗi Critical / High từ dữ liệu hoặc Repository."""
        return AnalysisRepository.gom_loi_nghiem_trong_va_cao(session_id, data)
