"""Cấu hình tham số kết nối máy chủ Backend và AI DeepSeek cho ứng dụng Frontend."""

SERVER_HOST: str = "127.0.0.1"
SERVER_PORT: int = 8000
SOCKET_TIMEOUT: int = 15
ANALYSIS_TIMEOUT: int = 300

AI_ENDPOINT: str = "http://127.0.0.1:8001/chat"
AI_MODEL: str = "deepseek-chat"


def cap_nhat_cau_hinh_server(host: str, port: int) -> None:
    """
    Cập nhật động địa chỉ IP/host và cổng kết nối máy chủ Backend.

    Args:
        host: Địa chỉ máy chủ Backend mới.
        port: Cổng TCP máy chủ Backend mới.
    """
    global SERVER_HOST, SERVER_PORT  # pylint: disable=global-statement
    clean_host = str(host).strip()
    if clean_host:
        SERVER_HOST = clean_host
    SERVER_PORT = int(port)


def cap_nhat_cau_hinh_ai_client(endpoint: str, model: str) -> None:
    """
    Cập nhật động endpoint và tên mô hình AI DeepSeek.

    Args:
        endpoint: Đường dẫn HTTP API của máy chủ AI Proxy.
        model: Tên mô hình AI sử dụng (ví dụ: deepseek-chat).
    """
    global AI_ENDPOINT, AI_MODEL  # pylint: disable=global-statement
    clean_endpoint = str(endpoint).strip()
    if clean_endpoint:
        AI_ENDPOINT = clean_endpoint
    clean_model = str(model).strip()
    if clean_model:
        AI_MODEL = clean_model
