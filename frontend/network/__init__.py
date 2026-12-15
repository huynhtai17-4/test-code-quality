"""Package tầng giao tiếp mạng TCP Socket cho ứng dụng Frontend Desktop."""

from frontend.network import api_service, protocol
from frontend.network.socket_client import SocketClient

__all__ = [
    "api_service",
    "protocol",
    "SocketClient",
]
