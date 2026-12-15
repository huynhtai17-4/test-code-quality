"""ViewModel quản lý cấu hình hệ thống và kiểm tra kết nối (SettingsViewModel)."""

from __future__ import annotations

from typing import Any

from PyQt6.QtCore import QObject, pyqtSignal  # pylint: disable=no-name-in-module

from frontend.data.repository.settings_repository import SettingsRepository
from frontend.viewmodel.base_viewmodel import BaseViewModel


class SettingsViewModel(BaseViewModel):
    """Điều phối luồng cấu hình và kiểm tra kết nối cho màn hình Cài đặt (SettingsView)."""

    ping_result = pyqtSignal(bool, str)
    ai_health_result = pyqtSignal(bool, str)
    configs_loaded = pyqtSignal(list)
    configs_saved = pyqtSignal(bool, str)

    def __init__(
        self,
        parent: QObject | None = None,
        repository: SettingsRepository | None = None,
    ) -> None:
        super().__init__(parent)
        self._kho_du_lieu = repository or SettingsRepository()

    def kiem_tra_trang_thai_ai(self, endpoint: str | None = None) -> None:
        """Kiểm tra tình trạng hoạt động của dịch vụ AI."""
        def _thuc_hien_kiem_tra() -> dict[str, Any]:
            return self._kho_du_lieu.kiem_tra_trang_thai_ai(endpoint)

        def _khi_thanh_cong(phan_hoi: dict[str, Any]) -> None:
            du_lieu = phan_hoi.get("data", {})
            kha_dung = bool(du_lieu.get("available", False))
            che_do = du_lieu.get("mode", "unknown")
            thong_diep = du_lieu.get("message", "")
            if kha_dung:
                self.ai_health_result.emit(True, f"● Sẵn sàng ({che_do}): {thong_diep}")
                self.status_message.emit("Dịch vụ AI sẵn sàng.")
            else:
                self.ai_health_result.emit(
                    False, f"● Không khả dụng ({che_do}): {thong_diep}"
                )
                self.status_message.emit("Dịch vụ AI không khả dụng.")

        def _khi_loi(thong_bao_loi: str) -> None:
            self.ai_health_result.emit(False, f"● Lỗi kiểm tra AI: {thong_bao_loi}")
            self.status_message.emit("Không thể kết nối máy chủ AI.")

        self._chay_tac_vu_bat_dong_bo(
            task_fn=_thuc_hien_kiem_tra,
            on_success=_khi_thanh_cong,
            on_error=_khi_loi,
            loading_status="Đang kiểm tra kết nối AI...",
        )

    def kiem_tra_ket_noi_server(self, host: str, port: int) -> None:
        """Kiểm tra khả năng kết nối tới Socket Server Backend."""
        def _thuc_hien_ping() -> bool:
            return self._kho_du_lieu.kiem_tra_ket_noi_server(
                host=host, port=port, timeout=3.0
            )

        def _khi_thanh_cong(phan_hoi: Any) -> None:
            ket_noi_thanh_cong = (
                bool(phan_hoi.get("data", False))
                if isinstance(phan_hoi, dict)
                else bool(phan_hoi)
            )
            if ket_noi_thanh_cong:
                self.ping_result.emit(True, "● Kết nối thành công tới máy chủ")
                self.status_message.emit("Kết nối máy chủ Backend thành công.")
            else:
                self.ping_result.emit(
                    False,
                    "● Không thể kết nối tới máy chủ (kiểm tra lại cổng và tiến trình Backend)",
                )
                self.status_message.emit("Không thể kết nối tới máy chủ.")

        def _khi_loi(thong_bao_loi: str) -> None:
            self.ping_result.emit(False, f"● Lỗi kiểm tra kết nối: {thong_bao_loi}")
            self.status_message.emit("Không thể kết nối tới máy chủ.")

        self._chay_tac_vu_bat_dong_bo(
            task_fn=_thuc_hien_ping,
            on_success=_khi_thanh_cong,
            on_error=_khi_loi,
            loading_status="Đang kiểm tra kết nối máy chủ...",
        )

    def tai_cau_hinh_hien_tai(self) -> None:
        """Tải cấu hình trọng số thực tế từ Backend qua Repository."""
        def _thuc_hien_tai() -> dict[str, Any]:
            return self._kho_du_lieu.lay_cau_hinh_trong_so()

        def _khi_thanh_cong(phan_hoi: dict[str, Any]) -> None:
            ds_cau_hinh = phan_hoi.get("data")
            if isinstance(ds_cau_hinh, list):
                self.configs_loaded.emit(ds_cau_hinh)
                self.status_message.emit("Đã nạp cấu hình trọng số từ máy chủ.")
            else:
                self.configs_loaded.emit([])

        def _khi_loi(_thong_bao_loi: str) -> None:
            self.status_message.emit("Không thể đọc cấu hình trọng số từ máy chủ.")

        self._chay_tac_vu_bat_dong_bo(
            task_fn=_thuc_hien_tai,
            on_success=_khi_thanh_cong,
            on_error=_khi_loi,
            loading_status="Đang tải cấu hình...",
        )

    def luu_bang_trong_so(self, weights: dict[str, float]) -> None:
        """Lưu các giá trị trọng số vào cơ sở dữ liệu qua Repository."""
        def _thuc_hien_luu() -> dict[str, Any]:
            return self._kho_du_lieu.cap_nhat_trong_so(weights)

        def _khi_thanh_cong(_phan_hoi: dict[str, Any]) -> None:
            self.configs_saved.emit(True, "Đã lưu cấu hình trọng số thành công.")
            self.status_message.emit("Đã lưu cấu hình trọng số thành công.")

        def _khi_loi(thong_bao_loi: str) -> None:
            self.configs_saved.emit(False, thong_bao_loi)
            self.status_message.emit(f"Lỗi khi lưu cấu hình trọng số: {thong_bao_loi}")

        self._chay_tac_vu_bat_dong_bo(
            task_fn=_thuc_hien_luu,
            on_success=_khi_thanh_cong,
            on_error=_khi_loi,
            loading_status="Đang lưu cấu hình trọng số...",
        )

    def luu_cau_hinh_ai_server(self, endpoint: str, model: str) -> None:
        """Cập nhật cấu hình AI cục bộ và đồng bộ xuống máy chủ Backend."""
        self._kho_du_lieu.cap_nhat_cau_hinh_ai_cuc_bo(endpoint, model)

        def _thuc_hien_luu_ai() -> dict[str, Any]:
            return self._kho_du_lieu.cap_nhat_cau_hinh_ai_client(endpoint, model)

        def _khi_thanh_cong(_phan_hoi: dict[str, Any]) -> None:
            self.configs_saved.emit(True, "Đã lưu cấu hình AI thành công.")
            self.status_message.emit("Đã lưu cấu hình AI thành công.")

        def _khi_loi(thong_bao_loi: str) -> None:
            self.configs_saved.emit(False, thong_bao_loi)
            self.status_message.emit(f"Lỗi khi lưu cấu hình AI: {thong_bao_loi}")

        self._chay_tac_vu_bat_dong_bo(
            task_fn=_thuc_hien_luu_ai,
            on_success=_khi_thanh_cong,
            on_error=_khi_loi,
            loading_status="Đang lưu cấu hình AI...",
        )

    def luu_toan_bo_cai_dat(  # pylint: disable=too-many-arguments,too-many-positional-arguments
        self,
        host: str,
        port: int,
        ai_endpoint: str,
        ai_model: str,
        weights: dict[str, float],
    ) -> None:
        """Cập nhật cấu hình Server, AI và trọng số 6 tiêu chí đồng bộ lên Backend."""
        self._kho_du_lieu.cap_nhat_cau_hinh_server_cuc_bo(host, port)
        self._kho_du_lieu.cap_nhat_cau_hinh_ai_cuc_bo(ai_endpoint, ai_model)

        def _thuc_hien_luu_tat_ca() -> dict[str, Any]:
            return self._kho_du_lieu.luu_toan_bo_cai_dat(ai_endpoint, ai_model, weights)

        def _khi_thanh_cong(_phan_hoi: dict[str, Any]) -> None:
            self.configs_saved.emit(True, "Đã lưu toàn bộ cấu hình hệ thống thành công.")
            self.status_message.emit("Đã lưu toàn bộ cấu hình hệ thống thành công.")

        def _khi_loi(thong_bao_loi: str) -> None:
            self.configs_saved.emit(False, thong_bao_loi)
            self.status_message.emit(f"Lỗi khi lưu cấu hình hệ thống: {thong_bao_loi}")

        self._chay_tac_vu_bat_dong_bo(
            task_fn=_thuc_hien_luu_tat_ca,
            on_success=_khi_thanh_cong,
            on_error=_khi_loi,
            loading_status="Đang lưu toàn bộ cấu hình hệ thống...",
        )
