"""Luồng chạy ngầm thực thi các tác vụ mạng ngắn (RequestWorker) kế thừa QThread."""

from collections.abc import Callable
from typing import Any

from PyQt6.QtCore import QObject, QThread, pyqtSignal  # pylint: disable=no-name-in-module


class RequestWorker(QThread):
    """
    Luồng bất đồng bộ cho các tác vụ mạng ngắn (CRUD danh sách, lấy cấu hình, đổi trạng thái lỗi).

    Đảm bảo giao diện người dùng không bị đơ giật trong khi chờ Socket Backend phản hồi,
    đồng thời hỗ trợ hủy bỏ an toàn để ngăn phát tín hiệu lỗi thời về giao diện.
    """

    finished = pyqtSignal(dict)
    failed = pyqtSignal(str)

    def __init__(
        self,
        api_func: Callable[..., Any],
        *args: Any,
        parent: QObject | None = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(parent)
        self._ham_api = api_func
        self._tham_so_vi_tri = args
        self._tham_so_tu_khoa = kwargs
        self._da_huy: bool = False

    def cancel(self) -> None:
        """Đánh dấu hủy tác vụ để ngăn phát tín hiệu finished/failed sau khi hủy."""
        self._da_huy = True

    @property
    def is_cancelled(self) -> bool:
        """Trả về True nếu tác vụ nền đã được yêu cầu hủy."""
        return self._da_huy

    def run(self) -> None:
        """Thực thi hàm API trong luồng phụ và phát tín hiệu an toàn về giao diện chính."""
        if self._da_huy:
            return
        try:
            phan_hoi = self._ham_api(*self._tham_so_vi_tri, **self._tham_so_tu_khoa)
            if self._da_huy:
                return
            if isinstance(phan_hoi, dict) and phan_hoi.get("status") == "error":
                thong_bao_loi = str(phan_hoi.get("message") or "Yêu cầu từ máy chủ thất bại")
                self.failed.emit(thong_bao_loi)
            elif isinstance(phan_hoi, dict):
                self.finished.emit(phan_hoi)
            else:
                self.finished.emit({"status": "ok", "data": phan_hoi})
        except Exception as ngoai_le:  # pylint: disable=broad-exception-caught
            if not self._da_huy:
                self.failed.emit(str(ngoai_le))
