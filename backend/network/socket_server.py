"""Module TCP Socket Server đa luồng xử lý các kết nối từ client."""

from __future__ import annotations

import logging
import socket
import threading

from backend.config import SERVER_HOST, SERVER_PORT
from backend.network import protocol, router

logger = logging.getLogger(__name__)


class SocketServer:
    """TCP Socket Server đa luồng xử lý đồng thời nhiều kết nối từ Frontend/Client."""

    def __init__(
        self,
        host: str | None = None,
        port: int | None = None,
    ) -> None:
        """Khởi tạo cấu hình máy chủ socket từ tham số hoặc backend.config."""
        self.host: str = host if host is not None else SERVER_HOST
        self.port: int = port if port is not None else SERVER_PORT
        self.is_running: bool = False
        self.server_sock: socket.socket | None = None
        self._khoa_dong_bo = threading.Lock()

    def xu_ly_ket_noi_client(
        self,
        client_sock: socket.socket,
        client_addr: tuple[str, int],
    ) -> None:
        """
        Xử lý từng kết nối client độc lập trong một luồng riêng biệt.

        Args:
            client_sock: Socket kết nối với client.
            client_addr: Địa chỉ (host, port) của client.
        """
        logger.info("[+] Client kết nối từ %s:%s", client_addr[0], client_addr[1])
        try:
            while self.is_running:
                # Đọc trọn vẹn gói tin JSON từ TCP socket theo giao thức 4-byte độ dài
                yeu_cau = protocol.nhan_goi_tin_json(client_sock)
                if yeu_cau is None:
                    logger.info(
                        "[-] Client %s:%s đã ngắt kết nối",
                        client_addr[0],
                        client_addr[1],
                    )
                    break

                # Điều phối yêu cầu sang handler tương ứng rồi gửi phản hồi JSON về client
                phan_hoi = router.dieu_phoi_yeu_cau(yeu_cau)
                gui_thanh_cong = protocol.gui_goi_tin_json(client_sock, phan_hoi)
                if not gui_thanh_cong:
                    logger.warning(
                        "Không thể gửi phản hồi tới client %s:%s",
                        client_addr[0],
                        client_addr[1],
                    )
                    break
        except Exception as loi:  # pylint: disable=broad-exception-caught
            logger.error(
                "Lỗi giao tiếp với client %s:%s: %s",
                client_addr[0],
                client_addr[1],
                loi,
            )
        finally:
            try:
                client_sock.close()
            except OSError:
                pass
            logger.debug("Đã đóng kết nối client %s:%s", client_addr[0], client_addr[1])

    def start(self) -> None:
        """
        Khởi động máy chủ TCP socket và lắng nghe các kết nối đến.

        Tạo luồng daemon mới cho mỗi client kết nối.
        """
        self.server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

        try:
            self.server_sock.bind((self.host, self.port))
            if self.port == 0:
                self.port = self.server_sock.getsockname()[1]
            self.server_sock.listen(10)
            self.server_sock.settimeout(1.0)
            self.is_running = True
            print(f"[+] Server đang lắng nghe tại {self.host}:{self.port}...")
            logger.info("Server đã khởi động tại %s:%s", self.host, self.port)

            while self.is_running:
                try:
                    ket_noi_client, dia_chi_client = self.server_sock.accept()
                except (TimeoutError, socket.timeout):
                    continue
                except OSError:
                    break

                # Mỗi client kết nối được xử lý trên một luồng daemon độc lập để không chặn client khác
                luong_xu_ly = threading.Thread(
                    target=self.xu_ly_ket_noi_client,
                    args=(ket_noi_client, dia_chi_client),
                    daemon=True,
                )
                luong_xu_ly.start()

        except KeyboardInterrupt:
            print("\n[*] Đang tắt server do nhận tín hiệu ngắt (Ctrl+C)...")
        except OSError as loi:
            logger.error("Lỗi socket/port (%s): %s", self.port, loi)
            raise
        except Exception as loi:  # pylint: disable=broad-exception-caught
            logger.error("Lỗi máy chủ socket: %s", loi)
            raise
        finally:
            self.stop()

    def stop(self) -> None:
        """Dừng máy chủ và giải phóng socket."""
        with self._khoa_dong_bo:
            if not self.is_running and self.server_sock is None:
                return
            self.is_running = False
            if self.server_sock:
                try:
                    self.server_sock.close()
                except OSError:
                    pass
                self.server_sock = None
            logger.info("Máy chủ socket đã dừng thành công.")
