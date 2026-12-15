"""Điểm khởi chạy chính (entrypoint) của Backend TCP Socket Server."""

import logging
import signal
import sys
from pathlib import Path
from typing import Any

# Đảm bảo đường dẫn import hoạt động khi chạy từ thư mục bất kỳ
ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

# pylint: disable=wrong-import-position
from backend.config import DB_DATABASE, DB_HOST, DB_PORT, SERVER_HOST, SERVER_PORT
from backend.data.database.migrations import chay_cap_nhat_csdl
from backend.network.socket_server import SocketServer

# Cấu hình ghi Log
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("run_server")


def _in_thong_tin_khoi_dong() -> None:
    """In giao diện banner thông tin khởi động hệ thống trực quan."""
    duong_vien = "=" * 70
    duong_ke_phu = "-" * 70
    khung_thong_tin = f"""
{duong_vien}
   CODE QUALITY & SECURITY ANALYZER - BACKEND SERVER
{duong_vien}
  [*] Địa chỉ lắng nghe : {SERVER_HOST}:{SERVER_PORT}
  [*] CSDL MySQL        : {DB_HOST}:{DB_PORT} (Database: {DB_DATABASE})
  [*] Kiến trúc xử lý   : Multi-threaded TCP Socket Server (Framing)
  [*] Bộ công cụ hỗ trợ : Radon, Pylint, Bandit, Pip-audit, Project Health, Malware AST
{duong_ke_phu}
  [i] Hướng dẫn: Nhấn Ctrl+C để dừng máy chủ an toàn.
{duong_vien}
"""
    print(khung_thong_tin)


def main() -> None:
    """Khởi tạo CSDL (migrations) và vận hành Socket Server."""
    _in_thong_tin_khoi_dong()

    try:
        chay_cap_nhat_csdl()
    except Exception as loi:  # pylint: disable=broad-exception-caught
        logger.warning("Cảnh báo di trú CSDL khi khởi động: %s", loi)

    may_chu = SocketServer(host=SERVER_HOST, port=SERVER_PORT)

    def _xu_ly_tat_may_chu(ma_tin_hieu: int, _khung_ngan_xep: Any) -> None:
        """Xử lý tín hiệu ngắt từ hệ điều hành (SIGINT, SIGTERM)."""
        print(f"\n[*] Đã nhận tín hiệu dừng hệ thống ({ma_tin_hieu}). Đang tắt máy chủ...")
        may_chu.stop()
        print("[+] Máy chủ đã dừng và giải phóng tài nguyên. Tạm biệt!")
        sys.exit(0)

    signal.signal(signal.SIGINT, _xu_ly_tat_may_chu)
    if hasattr(signal, "SIGTERM"):
        signal.signal(signal.SIGTERM, _xu_ly_tat_may_chu)

    try:
        may_chu.start()
    except OSError as loi:
        print("\n" + "!" * 70)
        print("[-] CẢNH BÁO LỖI KHỞI ĐỘNG MÁY CHỦ (OSError):")
        print(f"    Chi tiết: {loi}")
        print(f"    -> Cổng {SERVER_PORT} có thể đang bị ứng dụng khác chiếm dụng.")
        print("    -> Gợi ý: Hãy kiểm tra tiến trình đang sử dụng hoặc thay đổi")
        print("              biến SERVER_PORT trong tệp cấu hình 'backend/.env'.")
        print("!" * 70 + "\n")
        sys.exit(1)
    except Exception as loi:  # pylint: disable=broad-exception-caught
        logger.exception("Lỗi không mong muốn trong tiến trình chính: %s", loi)
        sys.exit(1)


if __name__ == "__main__":
    main()
