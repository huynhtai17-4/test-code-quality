"""Package tầng giao tiếp mạng TCP API cho ứng dụng Frontend Desktop."""

from frontend.data.api import api_service, protocol
from frontend.data.api.socket_client import SocketClient

__all__ = [
    "api_service",
    "protocol",
    "SocketClient",
]
