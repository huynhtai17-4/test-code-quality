"""Màn hình Quản lý Dự án (ProjectsView) theo chuẩn giao diện kỹ thuật."""

from __future__ import annotations

from typing import Any

from PyQt6.QtCore import QModelIndex, Qt, pyqtSignal  # pylint: disable=no-name-in-module
from PyQt6.QtWidgets import (  # pylint: disable=no-name-in-module
    QComboBox,
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMenu,
    QMessageBox,
    QPushButton,
    QStackedLayout,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from frontend.ui.table_models.project_table_model import ProjectFilterProxyModel, ProjectTableModel
from frontend.ui.components.dialogs.project_dialog import ProjectDialog
from frontend.ui.components.empty_state import EmptyState
from frontend.ui.components.inline_notice import InlineNotice
from frontend.ui.components.page_header import PageHeader
from frontend.ui.components.panel import Panel
from frontend.ui.components.table_utils import chuan_hoa_giao_dien_bang
from frontend.ui.theme import TEXT_MUTED
from frontend.viewmodel.project_viewmodel import ProjectViewModel


# pylint: disable=too-many-instance-attributes
class ProjectsView(QWidget):
    """Màn hình chính quản lý danh sách và điều phối các thao tác Dự án."""

    open_analysis = pyqtSignal(dict)
    project_selected = pyqtSignal(dict)
    status_message = pyqtSignal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._viewmodel = ProjectViewModel(self)
        self._viewmodel.projects_loaded.connect(self._khi_tai_du_an_xong)
        self._viewmodel.error_occurred.connect(self._khi_tai_du_an_loi)
        self._viewmodel.status_message.connect(self.status_message.emit)

        self._table_model = ProjectTableModel([], self)
        self._proxy_model = ProjectFilterProxyModel(self)
        self._proxy_model.setSourceModel(self._table_model)

        self._notice = InlineNotice("", "error", "Thử lại", self)
        self._search_input = QLineEdit(self)
        self._source_combo = QComboBox(self)
        self._table_view = QTableView(self)
        self._stack_layout: QStackedLayout | None = None
        self._btn_analyze = QPushButton("Phân tích", self)
        self._btn_edit = QPushButton("Sửa", self)
        self._btn_delete = QPushButton("Xóa dự án", self)
        self._lbl_count = QLabel("Tổng số: 0 dự án", self)

        self._thiet_lap_giao_dien()
        self.tai_danh_sach_du_an()

    def _thiet_lap_giao_dien(self) -> None:
        """Khởi tạo toàn bộ giao diện màn hình Dự án."""
        bo_cuc = QVBoxLayout(self)
        bo_cuc.setContentsMargins(32, 28, 32, 24)
        bo_cuc.setSpacing(16)

        tieu_de_trang = PageHeader(
            "Dự án", "Quản lý và kiểm định chất lượng các kho mã nguồn mở", self
        )
        nut_lam_moi = QPushButton("Làm mới", self)
        nut_lam_moi.setCursor(Qt.CursorShape.PointingHandCursor)
        nut_lam_moi.clicked.connect(self.tai_danh_sach_du_an)
        nut_them = QPushButton("+ Thêm dự án", self)
        nut_them.setProperty("role", "primary")
        nut_them.setCursor(Qt.CursorShape.PointingHandCursor)
        nut_them.clicked.connect(self.mo_hop_thoai_them_du_an)
        tieu_de_trang.them_nut_hanh_dong(nut_lam_moi)
        tieu_de_trang.them_nut_hanh_dong(nut_them)
        bo_cuc.addWidget(tieu_de_trang)

        bo_cuc.addWidget(self._tao_thanh_bo_loc())
        bo_cuc.addSpacing(6)
        self._notice.retry_clicked.connect(self.tai_danh_sach_du_an)
        self._notice.hide()
        bo_cuc.addWidget(self._notice)

        khung_chong = QWidget(self)
        self._stack_layout = QStackedLayout(khung_chong)
        self._stack_layout.setContentsMargins(0, 0, 0, 0)

        khung_bang = Panel(self)
        bo_cuc_bang = QVBoxLayout(khung_bang)
        bo_cuc_bang.setContentsMargins(0, 0, 0, 0)
        self._cau_hinh_bang()
        bo_cuc_bang.addWidget(self._table_view)
        self._stack_layout.addWidget(khung_bang)

        trang_thai_trong = EmptyState(
            "Chưa có dự án nào",
            "Thêm dự án đầu tiên để bắt đầu phân tích chất lượng và an toàn mã nguồn.",
            "Thêm dự án",
            self,
        )
        trang_thai_trong.action_clicked.connect(self.mo_hop_thoai_them_du_an)
        self._stack_layout.addWidget(trang_thai_trong)
        bo_cuc.addWidget(khung_chong, stretch=1)
        bo_cuc.addWidget(self._tao_thanh_hanh_dong())

    def _tao_thanh_bo_loc(self) -> QWidget:
        """Tạo thanh công cụ tìm kiếm và lọc nguồn dự án."""
        thanh_cong_cu = QWidget(self)
        bo_cuc_ngang = QHBoxLayout(thanh_cong_cu)
        bo_cuc_ngang.setContentsMargins(0, 0, 0, 8)
        bo_cuc_ngang.setSpacing(10)

        self._search_input.setPlaceholderText("Tìm theo tên hoặc đường dẫn...")
        self._search_input.setFixedHeight(36)
        self._search_input.textChanged.connect(self._proxy_model.loc_du_an_theo_tu_khoa)
        self._source_combo.addItems(["Tất cả nguồn", "Thư mục cục bộ", "Kho mã nguồn GitHub"])
        self._source_combo.setFixedHeight(36)
        self._source_combo.currentTextChanged.connect(self._proxy_model.loc_du_an_theo_nguon)

        bo_cuc_ngang.addWidget(self._search_input, stretch=1)
        bo_cuc_ngang.addWidget(self._source_combo)
        return thanh_cong_cu

    def _cau_hinh_bang(self) -> None:
        """Cấu hình bảng hiển thị danh sách dự án."""
        self._table_view.setModel(self._proxy_model)
        chuan_hoa_giao_dien_bang(self._table_view, stretch_col=2, numeric_cols=(4,))
        self._table_view.doubleClicked.connect(self._khi_nhap_dup_dong)
        self._table_view.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self._table_view.customContextMenuRequested.connect(self._hien_menu_ngu_canh)
        mo_hinh_chon = self._table_view.selectionModel()
        if mo_hinh_chon:
            mo_hinh_chon.selectionChanged.connect(self._khi_thay_doi_lua_chon)

    def _tao_thanh_hanh_dong(self) -> QWidget:
        """Tạo thanh hành động ở chân bảng (Phân tích, Sửa, Xóa)."""
        thanh_hanh_dong = QWidget(self)
        bo_cuc_ngang = QHBoxLayout(thanh_hanh_dong)
        bo_cuc_ngang.setContentsMargins(0, 4, 0, 0)
        bo_cuc_ngang.setSpacing(10)

        self._btn_analyze.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_analyze.clicked.connect(self._khi_phan_tich_du_an)
        self._btn_edit.clicked.connect(self._khi_sua_du_an)
        self._btn_delete.setProperty("role", "danger")
        self._btn_delete.clicked.connect(self._khi_xoa_du_an)
        self._lbl_count.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 12px;")

        for nut in (self._btn_analyze, self._btn_edit, self._btn_delete):
            nut.setEnabled(False)
            bo_cuc_ngang.addWidget(nut)
        bo_cuc_ngang.addStretch()
        bo_cuc_ngang.addWidget(self._lbl_count)
        return thanh_hanh_dong

    def lay_du_an_dang_chon(self) -> dict[str, Any] | None:
        """Lấy bản ghi dự án hiện đang được chọn trên bảng."""
        vung_chon = self._table_view.selectionModel()
        cac_chi_muc = vung_chon.selectedRows() if vung_chon and vung_chon.hasSelection() else []
        if not cac_chi_muc:
            return None
        return self._table_model.lay_chi_tiet_du_an(
            self._proxy_model.mapToSource(cac_chi_muc[0]).row()
        )

    def _khi_thay_doi_lua_chon(self) -> None:
        """Kích hoạt các nút hành động và phát tín hiệu chọn dự án."""
        du_an_chon = self.lay_du_an_dang_chon()
        co_lua_chon = du_an_chon is not None
        self._btn_analyze.setEnabled(co_lua_chon)
        self._btn_analyze.setProperty("role", "primary" if co_lua_chon else "")
        self._btn_analyze.style().unpolish(self._btn_analyze)
        self._btn_analyze.style().polish(self._btn_analyze)
        self._btn_edit.setEnabled(co_lua_chon)
        self._btn_delete.setEnabled(co_lua_chon)
        if du_an_chon is not None:
            self.project_selected.emit(du_an_chon)

    def tai_danh_sach_du_an(self) -> None:
        """Kích hoạt ViewModel nạp danh sách dự án từ máy chủ."""
        self._viewmodel.tai_danh_sach_du_an()

    def _khi_tai_du_an_xong(self, danh_sach_du_an: list[dict[str, Any]]) -> None:
        """Cập nhật giao diện khi danh sách dự án tải về thành công."""
        self._notice.hide()
        self._table_model.nap_danh_sach_du_an(danh_sach_du_an)
        self._lbl_count.setText(f"Tổng số: {len(danh_sach_du_an)} dự án")
        if self._stack_layout:
            self._stack_layout.setCurrentIndex(0 if danh_sach_du_an else 1)

    def _khi_tai_du_an_loi(self, thong_bao_loi: str) -> None:
        """Hiển thị thông báo lỗi khi gọi API thất bại."""
        self._notice.hien_thi_thong_bao(
            f"Không thể kết nối máy chủ: {thong_bao_loi}",
            notice_type="error",
            action_text="Thử lại",
        )

    def mo_hop_thoai_them_du_an(self) -> None:
        """Hiển thị hộp thoại thêm mới dự án và gửi dữ liệu tới ViewModel."""
        hop_thoai = ProjectDialog(parent=self)
        if hop_thoai.exec() == QDialog.DialogCode.Accepted:
            self._viewmodel.tao_du_an(hop_thoai.get_data())

    def _khi_sua_du_an(self) -> None:
        """Hiển thị hộp thoại chỉnh sửa thông tin dự án đang chọn."""
        du_an = self.lay_du_an_dang_chon()
        if not du_an:
            return
        hop_thoai = ProjectDialog(project=du_an, parent=self)
        if hop_thoai.exec() == QDialog.DialogCode.Accepted:
            self._viewmodel.cap_nhat_du_an(int(du_an["id"]), hop_thoai.get_data())

    def _khi_xoa_du_an(self) -> None:
        """Hiển thị xác nhận xóa và yêu cầu ViewModel xóa dự án."""
        du_an = self.lay_du_an_dang_chon()
        if not du_an:
            return
        ten_du_an = str(du_an.get("name") or "Dự án")
        hop_xac_nhan = QMessageBox(self)
        hop_xac_nhan.setWindowTitle("Xác nhận xóa dự án")
        hop_xac_nhan.setText(
            f"Xóa dự án <b>{ten_du_an}</b> và toàn bộ dữ liệu phân tích liên quan?"
        )
        hop_xac_nhan.setInformativeText("Thao tác này không thể hoàn tác.")
        nut_xoa = hop_xac_nhan.addButton("Xóa dự án", QMessageBox.ButtonRole.DestructiveRole)
        nut_xoa.setProperty("role", "danger-solid")
        hop_xac_nhan.setDefaultButton(
            hop_xac_nhan.addButton("Giữ lại", QMessageBox.ButtonRole.RejectRole)
        )
        hop_xac_nhan.exec()
        if hop_xac_nhan.clickedButton() == nut_xoa:
            self._viewmodel.xoa_du_an(int(du_an["id"]), ten_du_an)

    def _khi_phan_tich_du_an(self) -> None:
        """Chuyển sang tab phân tích cho dự án đang được chọn."""
        du_an = self.lay_du_an_dang_chon()
        if du_an:
            self.open_analysis.emit(du_an)
            self.status_message.emit(f"Mở phiên phân tích cho dự án: {du_an.get('name')}")

    def _khi_nhap_dup_dong(self, _chi_muc: QModelIndex) -> None:
        """Nhấp đúp chuột vào một dòng để mở phân tích ngay."""
        self._khi_phan_tich_du_an()

    def _hien_menu_ngu_canh(self, vi_tri: Any) -> None:
        """Hiển thị menu ngữ cảnh chuột phải trên bảng dự án."""
        if not self.lay_du_an_dang_chon():
            return
        trinh_don = QMenu(self)
        cac_hanh_dong = {
            trinh_don.addAction("Phân tích dự án"): self._khi_phan_tich_du_an,
            trinh_don.addAction("Chỉnh sửa thông tin"): self._khi_sua_du_an,
        }
        trinh_don.addSeparator()
        cac_hanh_dong[trinh_don.addAction("Xóa dự án")] = self._khi_xoa_du_an
        muc_chon = trinh_don.exec(self._table_view.viewport().mapToGlobal(vi_tri))
        if muc_chon in cac_hanh_dong:
            cac_hanh_dong[muc_chon]()


ProjectsScreen = ProjectsView
