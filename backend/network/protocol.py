"""Giao thức mạng TCP phía Backend: đóng gói và bóc tách gói tin chống phân mảnh (Framing Protocol)."""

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


def _chuyen_doi_kieu_json(obj: Any) -> Any:
    """Chuyển đổi an toàn các kiểu dữ liệu CSDL (Decimal, datetime, date) sang JSON."""
    if isinstance(obj, Decimal):
        return float(obj)
    if isinstance(obj, (datetime.date, datetime.datetime)):
        return obj.isoformat()
    return str(obj)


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

    chunks: list[bytes] = []
    received = 0

    while received < num_bytes:
        try:
            chunk = sock.recv(min(num_bytes - received, 65536))
            if not chunk:
                return None
            chunks.append(chunk)
            received += len(chunk)
        except (ConnectionError, OSError) as exc:
            logger.debug("Lỗi nhận dữ liệu từ socket: %s", exc)
            return None

    return b"".join(chunks)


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
        header = struct.pack(HEADER_FORMAT, len(raw_data))
        sock.sendall(header + raw_data)
        return True
    except (ConnectionError, BrokenPipeError, OSError, struct.error) as exc:
        logger.error("Lỗi khi gửi dữ liệu qua socket: %s", exc)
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
    # Đọc chính xác 4 byte đầu tiên chứa kích thước gói tin (big-endian)
    length_bytes = nhan_du_so_byte(sock, HEADER_SIZE)
    if length_bytes is None:
        return None

    try:
        (payload_length,) = struct.unpack(HEADER_FORMAT, length_bytes)
    except struct.error as exc:
        logger.error("Không thể giải mã độ dài gói tin: %s", exc)
        return None

    if payload_length > max_payload_size:
        logger.warning(
            "Kích thước gói tin (%d bytes) vượt quá giới hạn cho phép (%d bytes)",
            payload_length,
            max_payload_size,
        )
        return None

    # Đọc tiếp phần thân dữ liệu theo đúng độ dài vừa giải mã
    return nhan_du_so_byte(sock, payload_length)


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
        json_bytes = json.dumps(
            data,
            ensure_ascii=False,
            default=_chuyen_doi_kieu_json,
        ).encode("utf-8")
    except (TypeError, ValueError) as exc:
        logger.error("Lỗi tuần tự hóa JSON: %s", exc)
        return False

    return gui_byte_kem_do_dai(sock, json_bytes)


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
    raw_payload = nhan_byte_theo_do_dai(sock, max_payload_size=max_payload_size)
    if raw_payload is None:
        return None

    try:
        decoded_text = raw_payload.decode("utf-8")
        parsed = json.loads(decoded_text)
        if isinstance(parsed, dict):
            return parsed
        return {"data": parsed}
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        logger.error("Lỗi giải mã gói tin JSON: %s", exc)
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
