"""Màn hình Lịch sử & So sánh các phiên phân tích (HistoryView)."""

from __future__ import annotations

from typing import Any

from PyQt6.QtCore import (  # pylint: disable=no-name-in-module
    QItemSelection,
    QModelIndex,
    pyqtSignal,
)
from PyQt6.QtWidgets import (  # pylint: disable=no-name-in-module
    QAbstractItemView,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QStackedLayout,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from frontend.ui.table_models.history_table_model import HistoryTableModel
from frontend.ui.components.dialogs.comparison_dialog import ComparisonDialog
from frontend.ui.components.empty_state import EmptyState
from frontend.ui.components.inline_notice import InlineNotice
from frontend.ui.components.page_header import PageHeader
from frontend.ui.components.panel import Panel
from frontend.ui.components.pill_badge_delegate import PillBadgeDelegate
from frontend.ui.components.table_utils import chuan_hoa_giao_dien_bang
from frontend.ui.screens.history.history_trend_canvas import HistoryTrendCanvas
from frontend.ui.theme import TEXT_MUTED
from frontend.viewmodel.history_viewmodel import HistoryViewModel


_SUBTITLE_MAC_DINH = (
    "Theo dõi xu hướng chất lượng và so sánh kết quả giữa các phiên kiểm định"
)


# pylint: disable=too-many-instance-attributes
class HistoryView(QWidget):
    """Màn hình Lịch sử phân tích & So sánh chất lượng mã nguồn."""

    open_session_issues = pyqtSignal(int)
    status_message = pyqtSignal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._project_id: int | None = None
        self._project_name: str | None = None
        self._header = PageHeader(
            title="Lịch sử quét",
            subtitle=_SUBTITLE_MAC_DINH,
            parent=self,
        )
        self._viewmodel = HistoryViewModel(self)
        self._viewmodel.history_loaded.connect(self._khi_tai_lich_su_xong)
        self._viewmodel.session_deleted.connect(self._khi_xoa_phien_xong)
        self._viewmodel.error_occurred.connect(self._khi_tai_lich_su_loi)
        self._viewmodel.status_message.connect(self.status_message.emit)

        self._table_model = HistoryTableModel()
        self.table_view = QTableView(self)
        self.trend_canvas = HistoryTrendCanvas(self)
        self.content_stack = QStackedLayout()
        self.lbl_count = QLabel("Tổng số phiên: 0", self)
        self.btn_compare = QPushButton("So sánh 2 phiên", self)
        self.btn_view_issues = QPushButton("Xem chi tiết lỗi", self)
        self.btn_delete = QPushButton("Xóa phiên quét", self)
        self.inline_notice = InlineNotice(parent=self)
        self.inline_notice.hide()
        self.inline_notice.retry_clicked.connect(self._khi_nhan_thu_lai)
        self.chart_frame: QFrame = Panel(self)

        self._khoi_tao_giao_dien()

    @property
    def project_id(self) -> int | None:
        """Trả về mã dự án hiện đang xem lịch sử."""
        return self._project_id

    def _khoi_tao_giao_dien(self) -> None:
        """Xây dựng bố cục tiêu đề, biểu đồ xu hướng và bảng lịch sử."""
        bo_cuc_chinh = QVBoxLayout(self)
        bo_cuc_chinh.setContentsMargins(32, 28, 32, 24)
        bo_cuc_chinh.setSpacing(16)

        self.btn_compare.clicked.connect(self._khi_nhan_so_sanh)
        self.btn_view_issues.clicked.connect(self._khi_nhan_xem_loi)
        self.btn_delete.setProperty("role", "danger")
        self.btn_delete.clicked.connect(self._khi_nhan_xoa)
        for nut in (self.btn_compare, self.btn_view_issues, self.btn_delete):
            nut.setEnabled(False)
            self._header.them_nut_hanh_dong(nut)
        bo_cuc_chinh.addWidget(self._header)
        bo_cuc_chinh.addWidget(self.inline_notice)

        bo_cuc_bieu_do = QVBoxLayout(self.chart_frame)
        bo_cuc_bieu_do.setContentsMargins(16, 14, 16, 12)
        bo_cuc_bieu_do.setSpacing(6)
        nhan_tieu_de = QLabel(
            "Xu hướng điểm số chất lượng qua các phiên kiểm định", self.chart_frame
        )
        nhan_tieu_de.setStyleSheet(
            "font-size: 13px; font-weight: 600; color: #0F172A; border: none;"
        )
        bo_cuc_bieu_do.addWidget(nhan_tieu_de)
        bo_cuc_bieu_do.addWidget(self.trend_canvas)
        self.chart_frame.hide()
        bo_cuc_chinh.addWidget(self.chart_frame)
        bo_cuc_chinh.addWidget(self._tao_khu_vuc_bang(), 1)

    def _tao_khu_vuc_bang(self) -> QWidget:
        """Tạo khu vực bảng dữ liệu phiên quét và chân trang."""
        khung_chua = QWidget(self)
        bo_cuc_khung = QVBoxLayout(khung_chua)
        bo_cuc_khung.setContentsMargins(0, 0, 0, 0)
        bo_cuc_khung.setSpacing(10)

        self.table_view.setModel(self._table_model)
        self.table_view.setItemDelegateForColumn(3, PillBadgeDelegate("grade", self.table_view))
        chuan_hoa_giao_dien_bang(self.table_view, stretch_col=1, numeric_cols=(2, 4, 5, 6))
        self.table_view.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.table_view.doubleClicked.connect(self._khi_nhap_dup_dong)
        mo_hinh_chon = self.table_view.selectionModel()
        if mo_hinh_chon:
            mo_hinh_chon.selectionChanged.connect(self._khi_thay_doi_lua_chon)

        khung_bang = Panel(self)
        bo_cuc_bang = QVBoxLayout(khung_bang)
        bo_cuc_bang.setContentsMargins(0, 0, 0, 0)
        bo_cuc_bang.addWidget(self.table_view)

        trang_thai_trong = EmptyState(
            title="Chưa có lịch sử phân tích",
            description="Dự án này chưa có phiên kiểm định nào. Hãy chạy phân tích để ghi nhận.",
            parent=self,
        )
        self.content_stack.addWidget(khung_bang)
        self.content_stack.addWidget(trang_thai_trong)
        bo_cuc_khung.addLayout(self.content_stack, 1)

        chan_trang = QHBoxLayout()
        chan_trang.setContentsMargins(0, 4, 0, 0)
        self.lbl_count.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 12px;")
        chan_trang.addStretch()
        chan_trang.addWidget(self.lbl_count)
        bo_cuc_khung.addLayout(chan_trang)
        return khung_chua

    def _khi_thay_doi_lua_chon(self, _sel: QItemSelection, _desel: QItemSelection) -> None:
        """Cập nhật trạng thái bật/tắt các nút thao tác theo số dòng đang chọn."""
        so_luong = len(self.table_view.selectionModel().selectedRows())
        self.btn_compare.setEnabled(so_luong == 2)
        self.btn_view_issues.setEnabled(so_luong == 1)
        self.btn_delete.setEnabled(so_luong >= 1)

    def _khi_nhan_so_sanh(self) -> None:
        """Mở hộp thoại so sánh giữa 2 phiên quét đang được chọn."""
        cac_chi_muc = self.table_view.selectionModel().selectedRows()
        if len(cac_chi_muc) != 2:
            return
        phien_1 = self._table_model.lay_phien_tai_dong(cac_chi_muc[0].row())
        phien_2 = self._table_model.lay_phien_tai_dong(cac_chi_muc[1].row())
        if phien_1 and phien_2:
            ComparisonDialog(phien_1, phien_2, self).exec()

    def _mo_phien_tai_dong(self, dong: int) -> None:
        """Phát tín hiệu mở danh sách lỗi của phiên quét tại hàng chỉ định."""
        phien = self._table_model.lay_phien_tai_dong(dong)
        if phien and phien.get("id") is not None:
            ma_phien = int(phien["id"])
            self.open_session_issues.emit(ma_phien)
            self.status_message.emit(f"Chuyển đến danh sách lỗi của phiên #{ma_phien}.")

    def _khi_nhan_xem_loi(self) -> None:
        """Chuyển sang màn hình Issues cho phiên đang chọn."""
        cac_chi_muc = self.table_view.selectionModel().selectedRows()
        if len(cac_chi_muc) == 1:
            self._mo_phien_tai_dong(cac_chi_muc[0].row())

    def _khi_nhap_dup_dong(self, chi_muc: QModelIndex) -> None:
        """Nhấp đúp chuột vào một phiên để chuyển nhanh sang xem lỗi."""
        self._mo_phien_tai_dong(chi_muc.row())

    def _khi_nhan_xoa(self) -> None:
        """Xác nhận và xóa một hoặc nhiều phiên quét qua ViewModel."""
        cac_chi_muc = self.table_view.selectionModel().selectedRows()
        if not cac_chi_muc:
            return
        xac_nhan = QMessageBox.question(
            self,
            "Xác nhận xóa phiên quét",
            f"Bạn có chắc chắn muốn xóa {len(cac_chi_muc)} phiên quét đã chọn khỏi hệ thống?\n"
            "Toàn bộ kết quả điểm số và danh sách lỗi liên quan sẽ bị xóa vĩnh viễn.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if xac_nhan != QMessageBox.StandardButton.Yes:
            return
        danh_sach_ma_xoa = [
            int(phien["id"])
            for chi_muc in cac_chi_muc
            if (phien := self._table_model.lay_phien_tai_dong(chi_muc.row()))
            and phien.get("id") is not None
        ]
        for ma_phien in danh_sach_ma_xoa:
            self._table_model.xoa_dong_phien(ma_phien)
            self._viewmodel.xoa_phien_quet(ma_phien)
        self._cap_nhat_trang_thai_giao_dien()

    def _khi_xoa_phien_xong(self, ma_phien: int) -> None:
        """Cập nhật giao diện sau khi một phiên bị xóa."""
        self._table_model.xoa_dong_phien(ma_phien)
        self._cap_nhat_trang_thai_giao_dien()

    def _cap_nhat_trang_thai_giao_dien(self) -> None:
        """Cập nhật biểu đồ xu hướng, nhãn số lượng và trạng thái rỗng."""
        danh_sach_phien = self._table_model.lay_tat_ca_phien()
        self.lbl_count.setText(f"Tổng số phiên: {len(danh_sach_phien)}")
        self.content_stack.setCurrentIndex(0 if danh_sach_phien else 1)
        self.chart_frame.setVisible(len(danh_sach_phien) >= 2)
        if not danh_sach_phien:
            self.trend_canvas.ve_trang_thai_trong("Chưa có phiên phân tích nào")
        elif len(danh_sach_phien) >= 2:
            self.trend_canvas.ve_bieu_do_xu_huong(danh_sach_phien)

    def _khi_nhan_thu_lai(self) -> None:
        """Thử tải lại lịch sử quét khi bấm nút Thử lại trên InlineNotice."""
        if self._project_id is not None:
            self.tai_lich_su_du_an(self._project_id)

    def _cap_nhat_phu_de_du_an(self) -> None:
        """Cập nhật phụ đề tiêu đề trang để hiển thị rõ dự án đang xem."""
        if self._project_name:
            self._header.dat_phu_de(
                f"Dự án: {self._project_name} — "
                "Theo dõi xu hướng chất lượng và so sánh các phiên kiểm định"
            )
        else:
            self._header.dat_phu_de(_SUBTITLE_MAC_DINH)

    def tai_lich_su_du_an(
        self, project_id: int, project_name: str | None = None
    ) -> None:
        """Kích hoạt ViewModel nạp lịch sử quét của dự án từ backend."""
        if project_name is not None:
            self._project_name = project_name.strip() or None
        elif project_id != self._project_id:
            self._project_name = None
        self._project_id = project_id
        self._cap_nhat_phu_de_du_an()
        self.inline_notice.hide()
        self._viewmodel.tai_lich_su_du_an(project_id)

    def _khi_tai_lich_su_xong(self, danh_sach_phien: list[dict[str, Any]], _ma_du_an: int) -> None:
        """Cập nhật danh sách phiên quét và biểu đồ khi nạp thành công."""
        self._table_model.nap_lich_su_phien(danh_sach_phien)
        self._cap_nhat_trang_thai_giao_dien()

    def _khi_tai_lich_su_loi(self, thong_bao_loi: str) -> None:
        """Hiển thị thông báo lỗi khi không thể nạp lịch sử."""
        self.inline_notice.hien_thi_thong_bao(
            f"Lỗi khi tải lịch sử quét: {thong_bao_loi}",
            notice_type="error",
            action_text="Thử lại",
        )

    def nap_lich_su_phien(self, sessions: list[dict[str, Any]], project_id: int | None = None) -> None:
        """Nạp trực tiếp danh sách phiên quét vào màn hình."""
        if project_id != self._project_id:
            self._project_name = None
            self._cap_nhat_phu_de_du_an()
        self._project_id = project_id
        self._table_model.nap_lich_su_phien(sessions)
        self._cap_nhat_trang_thai_giao_dien()


HistoryScreen = HistoryView
