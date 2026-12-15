"""Giao thức mạng TCP phía Frontend: đóng gói và bóc tách gói tin chống phân mảnh (Framing Protocol)."""
# pylint: disable=duplicate-code

from __future__ import annotations

import datetime
import json
import logging
import socket
import struct
from decimal import Decimal
from typing import Any

HEADER_FORMAT: str = ">I"
HEADER_SIZE: int = struct.calcsize(HEADER_FORMAT)  # 4 bytes big-endian
MAX_PAYLOAD_SIZE: int = 100 * 1024 * 1024  # 100 MB giới hạn an toàn chống DoS/tràn bộ nhớ

logger = logging.getLogger(__name__)


def _chuyen_doi_kieu_json(doi_tuong: Any) -> Any:
    """Chuyển đổi an toàn các kiểu dữ liệu CSDL (Decimal, datetime, date) sang JSON."""
    if isinstance(doi_tuong, Decimal):
        return float(doi_tuong)
    if isinstance(doi_tuong, (datetime.date, datetime.datetime)):
        return doi_tuong.isoformat()
    return str(doi_tuong)


def nhan_du_so_byte(sock: socket.socket, num_bytes: int) -> bytes | None:
    """
    Đọc chính xác num_bytes từ TCP socket để tránh cắt dính hoặc phân mảnh gói tin.

    Args:
        sock: Đối tượng TCP socket đang kết nối.
        num_bytes: Số byte chính xác cần nhận.

    Returns:
        bytes | None: Đủ số byte yêu cầu, hoặc None nếu mất kết nối hay gặp lỗi.
    """
    if num_bytes < 0:
        return None
    if num_bytes == 0:
        return b""

    cac_manh: list[bytes] = []
    da_nhan = 0

    while da_nhan < num_bytes:
        try:
            manh_du_lieu = sock.recv(min(num_bytes - da_nhan, 65536))
            if not manh_du_lieu:
                return None
            cac_manh.append(manh_du_lieu)
            da_nhan += len(manh_du_lieu)
        except (ConnectionError, OSError) as ngoai_le:
            logger.debug("Lỗi nhận dữ liệu từ socket: %s", ngoai_le)
            return None

    return b"".join(cac_manh)


def gui_byte_kem_do_dai(sock: socket.socket, raw_data: bytes) -> bool:
    """
    Gửi dữ liệu nhị phân kèm tiền tố 4 byte độ dài (big-endian).

    Args:
        sock: Đối tượng TCP socket.
        raw_data: Mảng byte cần gửi.

    Returns:
        bool: True nếu gửi thành công, False nếu gặp lỗi đường truyền.
    """
    try:
        tieu_de_do_dai = struct.pack(HEADER_FORMAT, len(raw_data))
        sock.sendall(tieu_de_do_dai + raw_data)
        return True
    except (ConnectionError, BrokenPipeError, OSError, struct.error) as ngoai_le:
        logger.error("Lỗi khi gửi dữ liệu qua socket: %s", ngoai_le)
        return False


def nhan_byte_theo_do_dai(
    sock: socket.socket,
    max_payload_size: int = MAX_PAYLOAD_SIZE,
) -> bytes | None:
    """
    Nhận dữ liệu nhị phân có tiền tố 4 byte độ dài.

    Args:
        sock: Đối tượng TCP socket.
        max_payload_size: Giới hạn kích thước gói tin tối đa cho phép.

    Returns:
        bytes | None: Dữ liệu nhị phân nhận được hoặc None nếu ngắt kết nối/vượt giới hạn.
    """
    cac_byte_do_dai = nhan_du_so_byte(sock, HEADER_SIZE)
    if cac_byte_do_dai is None:
        return None

    try:
        (do_dai_goi_tin,) = struct.unpack(HEADER_FORMAT, cac_byte_do_dai)
    except struct.error as ngoai_le:
        logger.error("Không thể giải mã độ dài gói tin: %s", ngoai_le)
        return None

    if do_dai_goi_tin > max_payload_size:
        logger.warning(
            "Kích thước gói tin (%d bytes) vượt quá giới hạn cho phép (%d bytes)",
            do_dai_goi_tin,
            max_payload_size,
        )
        return None

    return nhan_du_so_byte(sock, do_dai_goi_tin)


def gui_goi_tin_json(sock: socket.socket, data: Any) -> bool:
    """
    Tuần tự hóa dữ liệu sang JSON UTF-8 (hỗ trợ Decimal/datetime) và gửi kèm 4 byte độ dài.

    Args:
        sock: Đối tượng TCP socket.
        data: Đối tượng Python (thường là dict) cần truyền tải.

    Returns:
        bool: True nếu gửi thành công, False nếu lỗi tuần tự hóa hoặc đường truyền.
    """
    try:
        du_lieu_json_bytes = json.dumps(
            data,
            ensure_ascii=False,
            default=_chuyen_doi_kieu_json,
        ).encode("utf-8")
    except (TypeError, ValueError) as ngoai_le:
        logger.error("Lỗi tuần tự hóa JSON: %s", ngoai_le)
        return False

    return gui_byte_kem_do_dai(sock, du_lieu_json_bytes)


def nhan_goi_tin_json(
    sock: socket.socket,
    max_payload_size: int = MAX_PAYLOAD_SIZE,
) -> dict[str, Any] | None:
    """
    Nhận và giải mã gói tin JSON UTF-8 từ TCP socket thành dictionary.

    Args:
        sock: Đối tượng TCP socket.
        max_payload_size: Giới hạn kích thước gói tin tối đa.

    Returns:
        dict[str, Any] | None: Dữ liệu JSON hợp lệ hoặc None nếu lỗi/ngắt kết nối.
    """
    du_lieu_tho = nhan_byte_theo_do_dai(sock, max_payload_size=max_payload_size)
    if du_lieu_tho is None:
        return None

    try:
        chuoi_giai_ma = du_lieu_tho.decode("utf-8")
        du_lieu_phan_tich = json.loads(chuoi_giai_ma)
        if isinstance(du_lieu_phan_tich, dict):
            return du_lieu_phan_tich
        return {"data": du_lieu_phan_tich}
    except (UnicodeDecodeError, json.JSONDecodeError) as ngoai_le:
        logger.error("Lỗi giải mã gói tin JSON: %s", ngoai_le)
        return None


__all__ = [
    "HEADER_FORMAT",
    "HEADER_SIZE",
    "MAX_PAYLOAD_SIZE",
    "nhan_du_so_byte",
    "gui_byte_kem_do_dai",
    "nhan_byte_theo_do_dai",
    "gui_goi_tin_json",
    "nhan_goi_tin_json",
]
