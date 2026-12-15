"""Màn hình Quản lý Lỗi mã nguồn (IssuesView) theo chuẩn giao diện kỹ thuật."""

from __future__ import annotations

from typing import Any

from PyQt6.QtCore import QItemSelection, Qt, pyqtSignal  # pylint: disable=no-name-in-module
from PyQt6.QtWidgets import (  # pylint: disable=no-name-in-module
    QDialog,
    QPushButton,
    QSplitter,
    QStackedLayout,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from frontend.ui.table_models.issue_table_model import IssueFilterProxyModel, IssueTableModel
from frontend.ui.components.dialogs.manual_issue_dialog import ManualIssueDialog
from frontend.ui.components.inline_notice import InlineNotice
from frontend.ui.components.page_header import PageHeader
from frontend.ui.screens.issues.issue_detail_panel import IssueDetailPanel
from frontend.ui.screens.issues.issues_toolbar import (
    IssuesToolbar,
    build_issues_table_container,
    confirm_delete_issues,
    get_selected_issues,
    show_issues_context_menu,
)
from frontend.viewmodel.issue_viewmodel import IssueViewModel


# pylint: disable=too-many-instance-attributes
class IssuesView(QWidget):
    """Màn hình điều phối bảng lỗi, bộ lọc đa tiêu chí và panel chi tiết lỗi."""

    status_message = pyqtSignal(str)
    issue_updated = pyqtSignal(int)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._session_id: int | None = None
        self._viewmodel = IssueViewModel(self)
        self._viewmodel.issues_loaded.connect(
            lambda danh_sach, _sid: self.nap_danh_sach_loi(danh_sach, self._session_id)
        )
        self._viewmodel.issue_updated.connect(self._khi_cap_nhat_loi_xong)
        self._viewmodel.issues_deleted.connect(self._khi_xoa_loi_xong)
        self._viewmodel.issue_created.connect(
            lambda du_lieu: self.issue_updated.emit(
                int(du_lieu.get("id") or du_lieu.get("issue_id", 0))
            )
        )
        self._viewmodel.issue_explained.connect(self._khi_ai_giai_thich_xong)
        self._viewmodel.error_occurred.connect(self._khi_gap_loi_thao_tac)
        self._viewmodel.status_message.connect(self.status_message.emit)

        self._table_model = IssueTableModel()
        self._proxy_model = IssueFilterProxyModel(self)
        self._proxy_model.setSourceModel(self._table_model)

        self.toolbar = IssuesToolbar(self)
        self.btn_add_issue = QPushButton("+ Thêm lỗi", self)
        self.table_view = QTableView(self)
        self.table_stack = QStackedLayout()
        self.detail_panel = IssueDetailPanel(self)
        self.inline_notice = InlineNotice(parent=self)
        self.inline_notice.hide()

        self._khoi_tao_giao_dien()

    @property
    def session_id(self) -> int | None:
        """Trả về mã phiên phân tích hiện đang xem lỗi."""
        return self._session_id

    def _khoi_tao_giao_dien(self) -> None:
        """Xây dựng bố cục giao diện bảng lỗi và panel chi tiết."""
        bo_cuc_chinh = QVBoxLayout(self)
        bo_cuc_chinh.setContentsMargins(32, 28, 32, 24)
        bo_cuc_chinh.setSpacing(16)

        tieu_de_trang = PageHeader(
            "Lỗi phát hiện",
            "Chi tiết các vi phạm quy chuẩn, độ phức tạp và lỗ hổng bảo mật",
            self,
        )
        self.btn_add_issue.setProperty("role", "primary")
        self.btn_add_issue.clicked.connect(self._khi_nhan_them_loi)
        tieu_de_trang.them_nut_hanh_dong(self.btn_add_issue)
        bo_cuc_chinh.addWidget(tieu_de_trang)
        bo_cuc_chinh.addWidget(self.inline_notice)

        self.toolbar.filters_changed.connect(self._khi_bo_loc_thay_doi)
        self.toolbar.search_changed.connect(self._khi_tu_khoa_thay_doi)
        bo_cuc_chinh.addWidget(self.toolbar)

        khung_bang = build_issues_table_container(
            self, self.table_view, self._proxy_model, self.table_stack
        )
        self.table_view.customContextMenuRequested.connect(self._khi_mo_menu_ngu_canh)
        if mo_hinh_chon := self.table_view.selectionModel():
            mo_hinh_chon.selectionChanged.connect(self._khi_lua_chon_thay_doi)

        self.detail_panel.save_note_requested.connect(self._khi_luu_ghi_chu_chi_tiet)
        self.detail_panel.explain_requested.connect(self._viewmodel.yeu_cau_ai_giai_thich_loi)

        bo_chia = QSplitter(Qt.Orientation.Vertical, self)
        bo_chia.setChildrenCollapsible(False)
        bo_chia.setHandleWidth(8)
        bo_chia.setStyleSheet(
            "QSplitter::handle:vertical {"
            "  height: 8px;"
            "  background-color: #F1F5F9;"
            "  border-top: 1px solid #E2E8F0;"
            "  border-bottom: 1px solid #E2E8F0;"
            "}"
            "QSplitter::handle:vertical:hover { background-color: #CBD5E1; }"
        )
        bo_chia.addWidget(khung_bang)
        bo_chia.addWidget(self.detail_panel)
        bo_chia.setSizes([410, 430])
        bo_chia.setStretchFactor(0, 1)
        bo_chia.setStretchFactor(1, 1)
        bo_cuc_chinh.addWidget(bo_chia, 1)

    def _khi_bo_loc_thay_doi(self, muc_do: str, trang_thai: str, cong_cu: str) -> None:
        """Cập nhật bộ lọc đa tiêu chí trên ProxyModel."""
        self._proxy_model.loc_theo_muc_do(muc_do)
        self._proxy_model.loc_theo_trang_thai(trang_thai)
        self._proxy_model.loc_theo_cong_cu(cong_cu)
        self._cap_nhat_ngan_xep_bang()

    def _khi_tu_khoa_thay_doi(self, van_ban: str) -> None:
        """Cập nhật từ khóa tìm kiếm thời gian thực."""
        self._proxy_model.loc_theo_tu_khoa(van_ban)
        self._cap_nhat_ngan_xep_bang()

    def _cap_nhat_ngan_xep_bang(self) -> None:
        """Chuyển đổi giữa bảng dữ liệu và trạng thái rỗng."""
        dang_trong = self._proxy_model.rowCount() == 0
        self.table_stack.setCurrentIndex(1 if dang_trong else 0)
        if dang_trong:
            self.detail_panel.clear()

    def _lay_danh_sach_loi_chon(self) -> list[dict[str, Any]]:
        """Lấy danh sách các bản ghi lỗi đang được chọn trên bảng."""
        return get_selected_issues(self.table_view, self._proxy_model, self._table_model)

    def _khi_lua_chon_thay_doi(self, _sel: QItemSelection, _desel: QItemSelection) -> None:
        """Cập nhật khung chi tiết khi người dùng chọn dòng trên bảng."""
        danh_sach_chon = self._lay_danh_sach_loi_chon()
        if danh_sach_chon:
            self.detail_panel.hien_thi_chi_tiet_loi(danh_sach_chon[0])
        else:
            self.detail_panel.clear()

    def _khi_luu_ghi_chu_chi_tiet(
        self, ma_loi: int, trang_thai: str, ghi_chu: str | None
    ) -> None:
        """Gửi yêu cầu cập nhật trạng thái và ghi chú lỗi qua ViewModel."""
        if self._session_id is not None:
            self.detail_panel.bat_tat_nut_luu(False)
            self._viewmodel.cap_nhat_mot_loi(ma_loi, trang_thai, ghi_chu)
            return
        if loi_chon := self.detail_panel.lay_loi_dang_chon():
            loi_chon.update({"status": trang_thai, "note": ghi_chu})
        self._table_model.cap_nhat_o_loi(ma_loi, trang_thai, ghi_chu)
        self.status_message.emit("Đã lưu ghi chú lỗi (chế độ độc lập).")

    def _khi_cap_nhat_loi_xong(
        self, ma_loi: int, trang_thai: str, ghi_chu: str | None
    ) -> None:
        """Cập nhật dòng dữ liệu sau khi lưu lỗi thành công."""
        self.detail_panel.bat_tat_nut_luu(True)
        self._table_model.cap_nhat_o_loi(ma_loi, trang_thai, ghi_chu)
        self.issue_updated.emit(ma_loi)

    def _khi_ai_giai_thich_xong(self, loi_cap_nhat: dict[str, Any]) -> None:
        """Cập nhật giao diện sau khi AI phân tích xong."""
        ma_tho = loi_cap_nhat.get("id") or loi_cap_nhat.get("issue_id")
        if not ma_tho:
            return
        ma_loi = int(ma_tho)
        self._table_model.cap_nhat_o_loi(
            issue_id=ma_loi,
            ai_analysis=loi_cap_nhat.get("ai_analysis"),
            ai_triage=loi_cap_nhat.get("ai_triage"),
            ai_patch=loi_cap_nhat.get("ai_patch"),
        )
        loi_chon = self.detail_panel.lay_loi_dang_chon()
        if loi_chon and ma_loi in (loi_chon.get("id"), loi_chon.get("issue_id")):
            self.detail_panel.hien_thi_chi_tiet_loi(loi_cap_nhat)
        self.issue_updated.emit(ma_loi)

    def _khi_gap_loi_thao_tac(self, thong_bao_loi: str) -> None:
        """Hiển thị thông báo lỗi trên giao diện qua InlineNotice."""
        self.detail_panel.bat_tat_nut_luu(True)
        self.inline_notice.hien_thi_thong_bao(
            f"Lỗi thao tác: {thong_bao_loi}", notice_type="error"
        )

    def _khi_mo_menu_ngu_canh(self, vi_tri: Any) -> None:
        """Hiển thị menu ngữ cảnh chuột phải trên bảng dữ liệu."""
        if self._lay_danh_sach_loi_chon():
            show_issues_context_menu(
                self,
                self.table_view,
                vi_tri,
                self._cap_nhat_trang_thai_hang_loat,
                self._khi_xoa_cac_loi_chon,
            )

    def _cap_nhat_trang_thai_hang_loat(self, trang_thai_moi: str) -> None:
        """Cập nhật trạng thái hàng loạt cho các lỗi đang chọn."""
        danh_sach_loi = self._lay_danh_sach_loi_chon()
        if not danh_sach_loi:
            return
        danh_sach_ma_api: list[int] = []
        for su_co in danh_sach_loi:
            ma_loi = su_co.get("id") or su_co.get("issue_id")
            if ma_loi is not None and self._session_id is not None:
                danh_sach_ma_api.append(int(ma_loi))
            else:
                su_co["status"] = trang_thai_moi
                self._table_model.cap_nhat_o_loi(int(ma_loi or 0), trang_thai_moi)
        if danh_sach_ma_api:
            self._viewmodel.cap_nhat_hang_loat_trang_thai(danh_sach_ma_api, trang_thai_moi)
        else:
            self.status_message.emit(f"Đã cập nhật trạng thái cho {len(danh_sach_loi)} lỗi.")

    def _khi_xoa_cac_loi_chon(self) -> None:
        """Xác nhận và xóa các lỗi đang được chọn qua ViewModel."""
        danh_sach_loi = self._lay_danh_sach_loi_chon()
        if not danh_sach_loi or not confirm_delete_issues(self, len(danh_sach_loi)):
            return
        danh_sach_ma_xoa = [
            int(muc.get("id") or muc.get("issue_id") or 0) for muc in danh_sach_loi
        ]
        self._khi_xoa_loi_xong(danh_sach_ma_xoa)
        if self._session_id is not None and danh_sach_ma_xoa:
            self._viewmodel.xoa_nhieu_loi(danh_sach_ma_xoa)
        else:
            self.status_message.emit(
                f"Đã xóa thành công {len(danh_sach_loi)} lỗi khỏi phiên quét."
            )

    def _khi_xoa_loi_xong(self, danh_sach_ma_da_xoa: list[int]) -> None:
        """Cập nhật bảng sau khi xóa lỗi."""
        for ma_da_xoa in danh_sach_ma_da_xoa:
            self._table_model.xoa_dong_loi(ma_da_xoa)
        self._cap_nhat_ngan_xep_bang()

    def _khi_nhan_them_loi(self) -> None:
        """Mở hộp thoại thêm lỗi thủ công và lưu vào CSDL qua ViewModel."""
        hop_thoai = ManualIssueDialog(self)
        if hop_thoai.exec() != QDialog.DialogCode.Accepted:
            return
        du_lieu_loi = hop_thoai.get_issue_data()
        if self._session_id is not None:
            self._viewmodel.them_loi_thu_cong(self._session_id, du_lieu_loi)
            return
        du_lieu_loi["id"] = 999
        self.nap_danh_sach_loi(
            [du_lieu_loi, *self._table_model.lay_toan_bo_loi_bang()], self._session_id
        )
        self.status_message.emit("Đã thêm lỗi thủ công (chế độ độc lập).")

    def tai_danh_sach_loi_phien(self, session_id: int) -> None:
        """Kích hoạt ViewModel nạp danh sách lỗi của phiên phân tích."""
        self._session_id = session_id
        self.inline_notice.hide()
        self._viewmodel.tai_danh_sach_loi_phien(session_id)

    def nap_danh_sach_loi(self, issues: list[dict[str, Any]], session_id: int | None = None) -> None:
        """Nạp trực tiếp danh sách lỗi vào màn hình."""
        self._session_id = session_id
        self._table_model.nap_danh_sach_loi(issues)
        self._cap_nhat_ngan_xep_bang()

    def loc_loi_theo_tep(self, file_path: str) -> None:
        """Thiết lập lọc theo đường dẫn tệp tin cụ thể."""
        self.toolbar.loc_theo_tu_khoa(file_path)
        self._khi_tu_khoa_thay_doi(file_path)


IssuesScreen = IssuesView
