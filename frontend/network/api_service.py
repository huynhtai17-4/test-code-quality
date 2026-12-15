"""Các hàm tiện ích API gọi ngắn hạn (Short-lived Socket Client) tới Backend."""

from __future__ import annotations

from typing import Any

from frontend import config as frontend_config
from frontend.network.socket_client import SocketClient


def _goi_api_socket(
    action: str,
    data: dict[str, Any] | None = None,
    timeout: float | None = None,
) -> dict[str, Any]:
    """Hàm phụ trợ: Mở kết nối -> Gửi yêu cầu -> Nhận phản hồi -> Đóng kết nối."""
    with SocketClient(timeout=timeout) as client_socket:
        return client_socket.gui_yeu_cau_socket(action=action, data=data)


def kiem_tra_ket_noi_server(
    host: str | None = None,
    port: int | None = None,
    timeout: float = 3.0,
) -> bool:
    """
    Kiểm tra máy chủ Backend có đang hoạt động và chấp nhận kết nối hay không.

    Args:
        host: Địa chỉ IP máy chủ (mặc định đọc từ frontend.config.SERVER_HOST).
        port: Cổng kết nối (mặc định đọc từ frontend.config.SERVER_PORT).
        timeout: Thời gian chờ tối đa (giây).

    Returns:
        bool: True nếu kết nối thành công, False nếu máy chủ chưa bật.
    """
    try:
        with SocketClient(host=host, port=port, timeout=timeout) as client_socket:
            return client_socket.is_connected
    except Exception:  # pylint: disable=broad-exception-caught
        return False


def lay_danh_sach_du_an() -> dict[str, Any]:
    """Lấy danh sách tất cả các dự án trong hệ thống."""
    return _goi_api_socket("project.list", {})


def lay_chi_tiet_du_an(project_id: int) -> dict[str, Any]:
    """Lấy thông tin chi tiết một dự án theo ID."""
    return _goi_api_socket("project.get", {"project_id": project_id})


def tao_du_an(
    name: str,
    path: str,
    desc: str = "",
    source_type: str = "local",
    timeout: float = 60.0,
) -> dict[str, Any]:
    """
    Đăng ký một dự án mới vào hệ thống.

    Args:
        name: Tên dự án.
        path: Đường dẫn thư mục mã nguồn hoặc URL Git.
        desc: Mô tả ngắn gọn về dự án.
        source_type: Loại nguồn ('local', 'git', ...).
        timeout: Thời gian chờ tối đa cho tạo/clone dự án.
    """
    du_lieu_gui = {
        "name": name,
        "source_path": path,
        "description": desc,
        "source_type": source_type,
    }
    return _goi_api_socket("project.create", du_lieu_gui, timeout=timeout)


def cap_nhat_du_an(
    project_id: int,
    name: str | None = None,
    path: str | None = None,
    description: str | None = None,
    source_type: str | None = None,
) -> dict[str, Any]:
    """Cập nhật thông tin dự án."""
    du_lieu_gui: dict[str, Any] = {"project_id": project_id}
    if name is not None:
        du_lieu_gui["name"] = name
    if path is not None:
        du_lieu_gui["source_path"] = path
    if description is not None:
        du_lieu_gui["description"] = description
    if source_type is not None:
        du_lieu_gui["source_type"] = source_type
    return _goi_api_socket("project.update", du_lieu_gui)


def xoa_du_an(project_id: int) -> dict[str, Any]:
    """Xóa một dự án theo ID kèm toàn bộ dữ liệu lịch sử liên quan."""
    return _goi_api_socket("project.delete", {"project_id": project_id})


def chay_phan_tich_ma_nguon(
    project_id: int,
    timeout: float | None = None,
) -> dict[str, Any]:
    """
    Khởi động phiên kiểm định mã nguồn toàn diện cho dự án.

    Args:
        project_id: ID của dự án cần phân tích.
        timeout: Thời gian chờ tối đa (mặc định frontend.config.ANALYSIS_TIMEOUT).
    """
    thoi_gian_cho = (
        float(timeout)
        if timeout is not None
        else float(frontend_config.ANALYSIS_TIMEOUT)
    )
    return _goi_api_socket("analysis.run", {"project_id": project_id}, timeout=thoi_gian_cho)


def lay_danh_sach_loi(
    session_id: int,
    status: str | None = None,
    severity: str | None = None,
    tool: str | None = None,
) -> dict[str, Any]:
    """Lấy danh sách lỗi mã nguồn của một phiên quét."""
    du_lieu_gui: dict[str, Any] = {"session_id": session_id}
    if status:
        du_lieu_gui["status"] = status
    if severity:
        du_lieu_gui["severity"] = severity
    if tool:
        du_lieu_gui["tool"] = tool
    return _goi_api_socket("issue.list", du_lieu_gui)


def cap_nhat_trang_thai_loi(
    issue_id: int,
    status: str,
    note: str | None = None,
) -> dict[str, Any]:
    """Cập nhật trạng thái xử lý lỗi (open/in_progress/fixed/ignored) và ghi chú."""
    du_lieu_gui: dict[str, Any] = {"issue_id": issue_id, "status": status}
    if note is not None:
        du_lieu_gui["note"] = note
    return _goi_api_socket("issue.update_status", du_lieu_gui)


def xoa_loi(issue_id: int) -> dict[str, Any]:
    """Xóa một lỗi khỏi cơ sở dữ liệu."""
    return _goi_api_socket("issue.delete", {"issue_id": issue_id})


def them_loi_thu_cong(
    session_id: int,
    file: str,
    line: int | None = None,
    severity: str = "medium",
    message: str = "",
    note: str | None = None,
) -> dict[str, Any]:
    """Thêm lỗi thủ công từ phản ánh của người kiểm thử."""
    du_lieu_gui: dict[str, Any] = {
        "session_id": session_id,
        "file_path": file,
        "line_number": line,
        "severity": severity,
        "message": message,
    }
    if note is not None:
        du_lieu_gui["note"] = note
    return _goi_api_socket("issue.create", du_lieu_gui)


def lay_lich_su_quet(project_id: int, limit: int = 50) -> dict[str, Any]:
    """Xem danh sách các lần quét trước đây của dự án."""
    return _goi_api_socket("history.list", {"project_id": project_id, "limit": limit})


def xoa_lich_su_quet(session_id: int) -> dict[str, Any]:
    """Xóa một phiên quét trong lịch sử."""
    return _goi_api_socket("history.delete", {"session_id": session_id})


def lay_cau_hinh_trong_so(active_only: bool = False) -> dict[str, Any]:
    """Lấy danh sách các tiêu chí và trọng số tính điểm."""
    return _goi_api_socket("config.get", {"active_only": active_only})


def cap_nhat_trong_so(
    criterion_or_weights: str | dict[str, float],
    weight: float | None = None,
) -> dict[str, Any]:
    """
    Cập nhật trọng số tính điểm cho một hoặc nhiều tiêu chí.

    Args:
        criterion_or_weights: Tên tiêu chí (str) hoặc dictionary {metric: weight}.
        weight: Giá trị trọng số (float) nếu cập nhật đơn lẻ.
    """
    if isinstance(criterion_or_weights, dict):
        return _goi_api_socket("config.update", {"weights": criterion_or_weights})
    return _goi_api_socket("config.update", {"criterion": criterion_or_weights, "weight": weight})


def yeu_cau_ai_giai_thich_loi(issue_id: int) -> dict[str, Any]:
    """Yêu cầu AI phân tích chuyên sâu và đề xuất mã sửa cho một lỗi."""
    return _goi_api_socket("ai.explain_issue", {"issue_id": issue_id}, timeout=60.0)


def kiem_tra_trang_thai_ai(endpoint: str | None = None) -> dict[str, Any]:
    """Kiểm tra tình trạng hoạt động của máy chủ AI Proxy."""
    return _goi_api_socket("ai.health", {"endpoint": endpoint}, timeout=5.0)


def cap_nhat_cau_hinh_ai_client(endpoint: str, model: str) -> dict[str, Any]:
    """Cập nhật cấu hình AI endpoint và model đang chạy trên Backend."""
    return _goi_api_socket(
        "ai.config",
        {"endpoint": endpoint, "model": model},
        timeout=10.0,
    )
