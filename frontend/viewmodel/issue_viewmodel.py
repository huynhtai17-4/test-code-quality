"""ViewModel quản lý nghiệp vụ danh sách lỗi mã nguồn (IssueViewModel)."""

from __future__ import annotations

from typing import Any

from PyQt6.QtCore import QObject, pyqtSignal  # pylint: disable=no-name-in-module

from frontend.data.repository.issue_repository import IssueRepository
from frontend.viewmodel.base_viewmodel import BaseViewModel


class IssueViewModel(BaseViewModel):
    """Điều phối luồng dữ liệu và nghiệp vụ cho màn hình Quản lý Lỗi (IssuesView)."""

    issues_loaded = pyqtSignal(list, int)
    issue_updated = pyqtSignal(int, str, object)
    issues_deleted = pyqtSignal(list)
    issue_created = pyqtSignal(dict)
    issue_explained = pyqtSignal(dict)

    def __init__(
        self,
        parent: QObject | None = None,
        repository: IssueRepository | None = None,
    ) -> None:
        super().__init__(parent)
        self._kho_du_lieu = repository or IssueRepository()

    def tai_danh_sach_loi_phien(self, session_id: int) -> None:
        """Tải danh sách lỗi của phiên phân tích từ máy chủ qua Repository."""
        def _thuc_hien_tai() -> dict[str, Any]:
            return self._kho_du_lieu.lay_danh_sach_loi(session_id)

        def _khi_thanh_cong(phan_hoi: dict[str, Any]) -> None:
            ds_loi_tho = phan_hoi.get("issues") or phan_hoi.get("data") or []
            ds_loi = list(ds_loi_tho) if isinstance(ds_loi_tho, list) else []
            self.issues_loaded.emit(ds_loi, session_id)
            self.status_message.emit(f"Đã nạp {len(ds_loi)} lỗi của phiên #{session_id}.")

        def _khi_loi(thong_bao_loi: str) -> None:
            self.error_occurred.emit(thong_bao_loi)
            self.status_message.emit(f"Lỗi tải danh sách lỗi: {thong_bao_loi}")

        self._chay_tac_vu_bat_dong_bo(
            task_fn=_thuc_hien_tai,
            on_success=_khi_thanh_cong,
            on_error=_khi_loi,
            loading_status=f"Đang tải danh sách lỗi phiên #{session_id}...",
        )

    def cap_nhat_mot_loi(self, issue_id: int, status: str, note: str | None = None) -> None:
        """Cập nhật trạng thái hoặc ghi chú của lỗi qua Repository."""
        def _thuc_hien_cap_nhat() -> dict[str, Any]:
            return self._kho_du_lieu.cap_nhat_trang_thai_loi(issue_id, status, note)

        def _khi_thanh_cong(_phan_hoi: dict[str, Any]) -> None:
            self.issue_updated.emit(issue_id, status, note)
            self.status_message.emit(f"Đã cập nhật lỗi #{issue_id}.")

        self._chay_tac_vu_bat_dong_bo(
            task_fn=_thuc_hien_cap_nhat,
            on_success=_khi_thanh_cong,
            loading_status=f"Đang cập nhật lỗi #{issue_id}...",
        )

    def cap_nhat_hang_loat_trang_thai(self, issue_ids: list[int], new_status: str) -> None:
        """Cập nhật trạng thái hàng loạt cho nhiều lỗi."""
        if not issue_ids:
            return

        def _thuc_hien_hang_loat() -> list[int]:
            return self._kho_du_lieu.cap_nhat_hang_loat_trang_thai(issue_ids, new_status)

        def _khi_thanh_cong(phan_hoi: Any) -> None:
            du_lieu_tho = phan_hoi.get("data", []) if isinstance(phan_hoi, dict) else phan_hoi
            ds_ma_thanh_cong = list(du_lieu_tho) if isinstance(du_lieu_tho, list) else []
            for ma_loi in ds_ma_thanh_cong:
                self.issue_updated.emit(ma_loi, new_status, None)
            self.status_message.emit(
                f"Đã đổi trạng thái {len(ds_ma_thanh_cong)} lỗi thành công."
            )

        self._chay_tac_vu_bat_dong_bo(
            task_fn=_thuc_hien_hang_loat,
            on_success=_khi_thanh_cong,
            loading_status=f"Đang đổi trạng thái {len(issue_ids)} lỗi...",
        )

    def xoa_nhieu_loi(self, issue_ids: list[int]) -> None:
        """Xóa một hoặc nhiều lỗi khỏi hệ thống."""
        if not issue_ids:
            return

        def _thuc_hien_xoa() -> list[int]:
            return self._kho_du_lieu.xoa_nhieu_loi(issue_ids)

        def _khi_thanh_cong(phan_hoi: Any) -> None:
            du_lieu_tho = phan_hoi.get("data", []) if isinstance(phan_hoi, dict) else phan_hoi
            ds_ma_da_xoa = list(du_lieu_tho) if isinstance(du_lieu_tho, list) else []
            self.issues_deleted.emit(ds_ma_da_xoa)
            self.status_message.emit(f"Đã xóa thành công {len(ds_ma_da_xoa)} lỗi.")

        self._chay_tac_vu_bat_dong_bo(
            task_fn=_thuc_hien_xoa,
            on_success=_khi_thanh_cong,
            loading_status=f"Đang xóa {len(issue_ids)} lỗi...",
        )

    def them_loi_thu_cong(self, session_id: int, issue_data: dict[str, Any]) -> None:
        """Thêm mới một lỗi ghi nhận thủ công vào phiên phân tích."""
        duong_dan_tep = str(issue_data.get("file_path", "")).strip()
        so_dong = issue_data.get("line_number")
        muc_do = str(issue_data.get("severity", "medium"))
        mo_ta = str(issue_data.get("message", "")).strip()
        ghi_chu = issue_data.get("note")

        def _thuc_hien_tao() -> dict[str, Any]:
            return self._kho_du_lieu.them_loi_thu_cong(
                session_id=session_id,
                file_path=duong_dan_tep,
                line_number=so_dong,
                severity=muc_do,
                message=mo_ta,
                note=ghi_chu,
            )

        def _khi_thanh_cong(phan_hoi: dict[str, Any]) -> None:
            loi_moi_tao = phan_hoi.get("issue") or phan_hoi.get("data") or {}
            self.issue_created.emit(loi_moi_tao)
            self.status_message.emit("Thêm lỗi thủ công thành công.")
            self.tai_danh_sach_loi_phien(session_id)

        self._chay_tac_vu_bat_dong_bo(
            task_fn=_thuc_hien_tao,
            on_success=_khi_thanh_cong,
            loading_status="Đang lưu lỗi thủ công...",
        )

    def yeu_cau_ai_giai_thich_loi(self, issue_id: int) -> None:
        """Yêu cầu AI phân tích chuyên sâu và đề xuất sửa lỗi qua Repository."""
        def _thuc_hien_giai_thich() -> dict[str, Any]:
            return self._kho_du_lieu.yeu_cau_ai_giai_thich_loi(issue_id)

        def _khi_thanh_cong(phan_hoi: dict[str, Any]) -> None:
            loi_da_cap_nhat = phan_hoi.get("data") or phan_hoi
            self.issue_explained.emit(loi_da_cap_nhat)
            self.status_message.emit(f"Đã phân tích xong lỗi #{issue_id} bằng AI.")

        def _khi_loi(thong_bao_loi: str) -> None:
            self.error_occurred.emit(thong_bao_loi)
            self.status_message.emit(f"Phân tích AI thất bại: {thong_bao_loi}")

        self._chay_tac_vu_bat_dong_bo(
            task_fn=_thuc_hien_giai_thich,
            on_success=_khi_thanh_cong,
            on_error=_khi_loi,
            loading_status=f"Đang gửi lỗi #{issue_id} tới AI...",
        )
