"""Gói module dùng chung giữa Backend và Frontend."""

from shared.protocol import (
    HEADER_FORMAT,
    HEADER_SIZE,
    MAX_PAYLOAD_SIZE,
    recv_bytes,
    recv_exact,
    recv_json,
    send_bytes,
    send_json,
)

__all__ = [
    "HEADER_FORMAT",
    "HEADER_SIZE",
    "MAX_PAYLOAD_SIZE",
    "recv_exact",
    "send_bytes",
    "recv_bytes",
    "send_json",
    "recv_json",
]
