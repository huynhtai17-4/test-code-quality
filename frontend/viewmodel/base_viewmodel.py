"""Lớp ViewModel cơ sở (BaseViewModel) cho tầng ViewModel theo kiến trúc MVVM."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from PyQt6.QtCore import QObject, QThread, pyqtSignal  # pylint: disable=no-name-in-module

from frontend.data.repository.workers.request_worker import RequestWorker

_LUONG_DANG_CHO_THOAT: set[QThread] = set()


def dung_luong_nen_an_toan(
    luong: QThread | None,
    cho_ket_thuc: bool = False,
    timeout_ms: int = 2500,
) -> None:
    """Ngắt tín hiệu, yêu cầu hủy và chờ QThread dừng an toàn trước khi hủy cửa sổ."""
    if luong is None:
        return
    for ten_tin_hieu in ("started", "progress", "finished", "failed"):
        tin_hieu = getattr(luong, ten_tin_hieu, None)
        if tin_hieu is not None:
            try:
                tin_hieu.disconnect()
            except (TypeError, RuntimeError):
                pass
    if hasattr(luong, "cancel"):
        luong.cancel()
    if cho_ket_thuc and luong.isRunning():
        luong.quit()
        if not luong.wait(timeout_ms) and luong.isRunning():
            # Tách khỏi QObject cha đang đóng và giữ tham chiếu tới khi luồng tự thoát
            luong.setParent(None)
            _LUONG_DANG_CHO_THOAT.add(luong)
            luong.finished.connect(
                lambda l=luong: (_LUONG_DANG_CHO_THOAT.discard(l), l.deleteLater())
            )


class BaseViewModel(QObject):  # pylint: disable=too-few-public-methods
    """
    ViewModel cơ sở quản lý vòng đời luồng RequestWorker và truyền tín hiệu trạng thái.
    """

    status_message = pyqtSignal(str)
    error_occurred = pyqtSignal(str)
    loading_changed = pyqtSignal(bool)

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._luong_dang_chay: RequestWorker | None = None

    def huy_tien_trinh_nen_dang_chay(self, cho_ket_thuc: bool = False) -> None:
        """Ngắt kết nối tín hiệu an toàn và hủy bỏ tác vụ nền đang thực thi nếu có."""
        luong = self._luong_dang_chay
        if luong is None:
            return
        self._luong_dang_chay = None
        dung_luong_nen_an_toan(luong, cho_ket_thuc=cho_ket_thuc)
        if not cho_ket_thuc:
            self.loading_changed.emit(False)

    def dung_khi_dong(self) -> None:
        """Dừng và chờ luồng nền kết thúc an toàn khi đóng ứng dụng."""
        self.huy_tien_trinh_nen_dang_chay(cho_ket_thuc=True)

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

        luong = RequestWorker(task_fn, parent=self)

        def _xu_ly_hoan_tat(ket_qua: Any) -> None:
            if self._luong_dang_chay is not luong:
                return
            self._luong_dang_chay = None
            self.loading_changed.emit(False)
            on_success(ket_qua)

        def _xu_ly_that_bai(thong_bao_loi: str) -> None:
            if self._luong_dang_chay is not luong:
                return
            self._luong_dang_chay = None
            self.loading_changed.emit(False)
            if on_error:
                on_error(thong_bao_loi)
            else:
                self.error_occurred.emit(thong_bao_loi)

        luong.finished.connect(_xu_ly_hoan_tat)
        luong.failed.connect(_xu_ly_that_bai)

        self._luong_dang_chay = luong
        luong.start()
