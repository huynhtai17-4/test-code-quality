"""Giao thức mạng TCP phía Frontend: dùng chung khung gói tin từ shared.protocol."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[3]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

# pylint: disable=wrong-import-position
from shared.protocol import (
    HEADER_FORMAT,
    HEADER_SIZE,
    MAX_PAYLOAD_SIZE,
    _json_default,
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
    "_json_default",
    "recv_exact",
    "send_bytes",
    "recv_bytes",
    "send_json",
    "recv_json",
]
