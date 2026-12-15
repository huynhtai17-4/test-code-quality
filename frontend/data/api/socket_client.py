"""Lớp quản lý kết nối TCP Socket Client (SocketClient) giao tiếp với Backend."""

from __future__ import annotations

import logging
import socket
from types import TracebackType
from typing import Any

from frontend import config as frontend_config
from frontend.data.api import protocol

logger = logging.getLogger(__name__)


class SocketClient:
    """
    Quản lý phiên kết nối TCP Socket Client tới Backend Server.

    - Đọc cấu hình host/port/timeout động từ frontend.config khi khởi tạo.
    - Đóng gói yêu cầu dạng chuẩn: {"action": action, "data": data}.
    - Hỗ trợ context manager (`with SocketClient() as client:`).
    - Bắt ngoại lệ mạng an toàn, không làm crash ứng dụng giao diện.
    """

    def __init__(
        self,
        host: str | None = None,
        port: int | None = None,
        timeout: float | None = None,
    ) -> None:
        self.host: str = host if host is not None else frontend_config.SERVER_HOST
        self.port: int = int(port) if port is not None else int(frontend_config.SERVER_PORT)
        self.timeout: float = (
            float(timeout)
            if timeout is not None
            else float(frontend_config.SOCKET_TIMEOUT)
        )
        self.sock: socket.socket | None = None

    @property
    def is_connected(self) -> bool:
        """Kiểm tra socket có đang được mở hay không."""
        return self.sock is not None

    def connect(self) -> bool:
        """
        Thiết lập kết nối socket TCP tới Backend Server.

        Returns:
            bool: True nếu kết nối thành công, False nếu máy chủ tắt hoặc lỗi mạng.
        """
        if self.sock is not None:
            return True

        try:
            ket_noi_moi = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            ket_noi_moi.settimeout(self.timeout)
            ket_noi_moi.connect((self.host, self.port))
            self.sock = ket_noi_moi
            logger.info("Đã kết nối thành công tới %s:%s", self.host, self.port)
            return True
        except (ConnectionRefusedError, TimeoutError, OSError) as ngoai_le:
            logger.warning("Không thể kết nối tới %s:%s: %s", self.host, self.port, ngoai_le)
            self.close()
            return False

    def gui_yeu_cau_socket(
        self,
        action: str,
        data: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """
        Đóng gói và gửi yêu cầu tới server, sau đó nhận và trả về kết quả phản hồi.

        Args:
            action: Tên hành động router backend (ví dụ: 'project.list', 'analysis.run').
            data: Dữ liệu tham số gửi kèm (mặc định là dict rỗng).

        Returns:
            dict: Phản hồi chuẩn từ server hoặc dict lỗi nếu mất kết nối.
        """
        if self.sock is None and not self.connect():
            return {
                "status": "error",
                "message": f"Không thể kết nối tới máy chủ tại {self.host}:{self.port}",
            }

        if self.sock is None:
            return {
                "status": "error",
                "message": "Kết nối socket chưa được khởi tạo",
            }

        goi_tin_yeu_cau = {
            "action": str(action).strip(),
            "data": data if isinstance(data, dict) else {},
        }

        if not protocol.gui_goi_tin_json(self.sock, goi_tin_yeu_cau):
            self.close()
            return {
                "status": "error",
                "message": "Lỗi đường truyền khi gửi yêu cầu tới máy chủ",
            }

        phan_hoi = protocol.nhan_goi_tin_json(self.sock)
        if phan_hoi is None:
            self.close()
            return {
                "status": "error",
                "message": "Mất kết nối với máy chủ khi chờ phản hồi",
            }

        return phan_hoi

    def close(self) -> None:
        """Đóng kết nối socket một cách an toàn."""
        if self.sock is not None:
            try:
                self.sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            try:
                self.sock.close()
            except OSError:
                pass
            self.sock = None

    def __enter__(self) -> SocketClient:
        """Hỗ trợ ngữ cảnh `with SocketClient() as client:`."""
        self.connect()
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        """Tự động đóng kết nối khi thoát ngữ cảnh."""
        self.close()
