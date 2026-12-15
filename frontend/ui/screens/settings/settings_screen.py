"""Màn hình Cài đặt hệ thống (SettingsView) cho cấu hình Server, AI và 6 trọng số."""

from __future__ import annotations

from typing import Any

from PyQt6.QtCore import Qt, pyqtSignal  # pylint: disable=no-name-in-module
from PyQt6.QtWidgets import (  # pylint: disable=no-name-in-module
    QDoubleSpinBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from frontend.ui.components.page_header import PageHeader
from frontend.ui.components.panel import Panel
from frontend.ui.screens.settings.settings_panels import AiConfigPanel, ServerConfigPanel
from frontend.ui.screens.settings.settings_stepper import (
    create_criterion_row,
    create_separator,
    create_total_weights_card,
)
from frontend.ui.theme import (
    DEFAULT_WEIGHTS,
    GRADE_A,
    SEV_CRITICAL,
    TEXT_MAIN,
    TEXT_MUTED,
)
from frontend.viewmodel.settings_viewmodel import SettingsViewModel

_KHOA_TIEU_CHI: tuple[str, ...] = (
    "complexity",
    "security",
    "pylint",
    "health",
    "dependency",
    "malware",
)

_ANH_XA_KHOA_BACKEND: dict[str, str] = {
    "radon_mi": "complexity",
    "radon_cc": "complexity",
    "bandit": "security",
    "pylint": "pylint",
    "pip_audit": "dependency",
    "pip-audit": "dependency",
    "malware_ast": "malware",
    "malware-ast": "malware",
}


# pylint: disable=too-many-instance-attributes
class SettingsView(QWidget):
    """Màn hình quản lý kết nối Socket Server, AI và 6 trọng số chấm điểm."""

    status_message = pyqtSignal(str)
    server_config_changed = pyqtSignal(str, int)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._viewmodel = SettingsViewModel(self)
        self._viewmodel.ping_result.connect(self._khi_co_ket_qua_ping)
        self._viewmodel.configs_loaded.connect(self._khi_tai_cau_hinh_xong)
        self._viewmodel.configs_saved.connect(self._khi_luu_cau_hinh_xong)
        self._viewmodel.ai_health_result.connect(self._khi_co_ket_qua_ai)
        self._viewmodel.status_message.connect(self.status_message.emit)

        self._server_panel = ServerConfigPanel(self)
        self._server_panel.ping_requested.connect(self._viewmodel.kiem_tra_ket_noi_server)
        self._ai_panel = AiConfigPanel(self)
        self._ai_panel.health_check_requested.connect(self._viewmodel.kiem_tra_trang_thai_ai)

        self.weight_spins: dict[str, QDoubleSpinBox] = {}
        self.lbl_total_value = QLabel("Tổng hiện tại: 1.00", self)
        self.lbl_total_status = QLabel("● Tổng trọng số hợp lệ (1.00)", self)
        self.btn_reset = QPushButton("Khôi phục mặc định", self)
        self.btn_save = QPushButton("Lưu thay đổi", self)

        self._khoi_tao_giao_dien()
        self._khi_trong_so_thay_doi()

    def _khoi_tao_giao_dien(self) -> None:
        """Xây dựng bố cục cài đặt trong QScrollArea phẳng căn lề trái."""
        self.setObjectName("SettingsView")
        bo_cuc_goc = QVBoxLayout(self)
        bo_cuc_goc.setContentsMargins(0, 0, 0, 0)

        vung_cuon = QScrollArea(self)
        vung_cuon.setObjectName("SettingsScroll")
        vung_cuon.setWidgetResizable(True)
        vung_cuon.setFrameShape(QFrame.Shape.NoFrame)

        widget_noi_dung = QWidget()
        widget_noi_dung.setObjectName("SettingsContent")
        bo_cuc_noi_dung = QVBoxLayout(widget_noi_dung)
        bo_cuc_noi_dung.setContentsMargins(32, 28, 32, 28)
        bo_cuc_noi_dung.setSpacing(16)
        bo_cuc_noi_dung.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)

        khung_bieu_mau = QWidget(widget_noi_dung)
        khung_bieu_mau.setObjectName("SettingsFormContainer")
        khung_bieu_mau.setMaximumWidth(720)
        bo_cuc_bieu_mau = QVBoxLayout(khung_bieu_mau)
        bo_cuc_bieu_mau.setContentsMargins(0, 0, 0, 0)
        bo_cuc_bieu_mau.setSpacing(16)

        bo_cuc_bieu_mau.addWidget(
            PageHeader(
                "Cài đặt",
                "Thiết lập kết nối máy chủ phân tích và cấu hình trọng số đánh giá",
                khung_bieu_mau,
            )
        )
        bo_cuc_bieu_mau.addWidget(self._server_panel)
        bo_cuc_bieu_mau.addWidget(self._ai_panel)
        bo_cuc_bieu_mau.addWidget(self._tao_phan_trong_so())
        bo_cuc_bieu_mau.addLayout(self._tao_hang_nut_hanh_dong())

        bo_cuc_noi_dung.addWidget(khung_bieu_mau)
        vung_cuon.setWidget(widget_noi_dung)
        bo_cuc_goc.addWidget(vung_cuon)

    def _tao_phan_trong_so(self) -> QWidget:
        """Tạo thẻ Panel thiết lập trọng số cho 6 tiêu chí đánh giá."""
        khung = Panel(self)
        bo_cuc = QVBoxLayout(khung)
        bo_cuc.setContentsMargins(20, 18, 20, 20)
        bo_cuc.setSpacing(14)

        nhan_tieu_de = QLabel("TRỌNG SỐ TIÊU CHÍ ĐÁNH GIÁ", khung)
        nhan_tieu_de.setStyleSheet(
            f"font-size: 13px; font-weight: 700; color: {TEXT_MAIN}; letter-spacing: 0.5px;"
        )
        nhan_mo_ta = QLabel(
            "Điều chỉnh tỷ trọng đóng góp của từng tiêu chí vào điểm tổng kết (thang 0–100). "
            "Tổng 6 trọng số phải bằng đúng 1.00.",
            khung,
        )
        nhan_mo_ta.setWordWrap(True)
        nhan_mo_ta.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 12px;")
        bo_cuc.addWidget(nhan_tieu_de)
        bo_cuc.addWidget(nhan_mo_ta)
        bo_cuc.addWidget(create_separator())

        bo_cuc_bieu_mau = QVBoxLayout()
        bo_cuc_bieu_mau.setSpacing(8)
        for chi_so, khoa in enumerate(_KHOA_TIEU_CHI):
            widget_dong, o_nhap_so = create_criterion_row(khoa, self._khi_trong_so_thay_doi)
            self.weight_spins[khoa] = o_nhap_so
            bo_cuc_bieu_mau.addWidget(widget_dong)
            if chi_so < len(_KHOA_TIEU_CHI) - 1:
                bo_cuc_bieu_mau.addWidget(create_separator())

        bo_cuc.addLayout(bo_cuc_bieu_mau)
        bo_cuc.addWidget(create_total_weights_card(self.lbl_total_value, self.lbl_total_status))
        return khung

    def _tao_hang_nut_hanh_dong(self) -> QHBoxLayout:
        """Tạo hàng nút thao tác khôi phục mặc định và lưu thay đổi."""
        bo_cuc = QHBoxLayout()
        bo_cuc.setSpacing(12)
        self.btn_reset.clicked.connect(self._khi_nhan_khoi_phuc)
        self.btn_save.setProperty("role", "primary")
        self.btn_save.clicked.connect(self._khi_nhan_luu)
        bo_cuc.addWidget(self.btn_reset)
        bo_cuc.addStretch()
        bo_cuc.addWidget(self.btn_save)
        return bo_cuc

    def _khi_trong_so_thay_doi(self) -> None:
        """Tính tổng 6 trọng số và bật/tắt nút Lưu thay đổi."""
        tong = round(sum(o_nhap.value() for o_nhap in self.weight_spins.values()), 2)
        self.lbl_total_value.setText(f"Tổng hiện tại: {tong:.2f}")
        hop_le = abs(tong - 1.00) <= 0.001
        self.lbl_total_status.setText(
            "● Tổng trọng số hợp lệ (1.00)"
            if hop_le
            else f"Tổng trọng số đang là {tong:.2f}. Cần bằng đúng 1.00 để lưu."
        )
        mau_sac = GRADE_A if hop_le else SEV_CRITICAL
        self.lbl_total_status.setStyleSheet(
            f"color: {mau_sac}; font-size: 13px; background: transparent; border: none;"
        )
        self.btn_save.setEnabled(hop_le)

    def _khi_co_ket_qua_ping(self, hop_le: bool, thong_diep: str) -> None:
        """Chuyển tiếp kết quả Ping tới ServerConfigPanel."""
        self._server_panel.set_ping_result(hop_le, thong_diep)

    def _khi_co_ket_qua_ai(self, hop_le: bool, thong_diep: str) -> None:
        """Chuyển tiếp kết quả kiểm tra AI tới AiConfigPanel."""
        self._ai_panel.set_health_result(hop_le, thong_diep)

    def _khi_nhan_khoi_phuc(self) -> None:
        """Khôi phục toàn bộ 6 trọng số về giá trị mặc định chuẩn."""
        for khoa in _KHOA_TIEU_CHI:
            if khoa in self.weight_spins:
                self.weight_spins[khoa].setValue(DEFAULT_WEIGHTS.get(khoa, 0.15))
        self.status_message.emit("Đã khôi phục trọng số về giá trị mặc định.")

    def _khi_nhan_luu(self) -> None:
        """Lưu cấu hình máy chủ, AI và 6 trọng số qua ViewModel."""
        may_chu, cong = self._server_panel.get_host_port()
        diem_cuoi_ai, mo_hinh_ai = self._ai_panel.lay_cau_hinh_ai()
        self.btn_save.setEnabled(False)
        self._viewmodel.luu_toan_bo_cai_dat(
            may_chu, cong, diem_cuoi_ai, mo_hinh_ai, self.lay_bang_trong_so()
        )
        self.server_config_changed.emit(may_chu, cong)

    def _khi_luu_cau_hinh_xong(self, _thanh_cong: bool, _thong_diep: str) -> None:
        """Khôi phục trạng thái nút lưu sau khi ViewModel hoàn tất."""
        self.btn_save.setEnabled(True)

    def tai_cau_hinh_hien_tai(self) -> None:
        """Kích hoạt ViewModel tải cấu hình trọng số từ backend."""
        self._viewmodel.tai_cau_hinh_hien_tai()

    def _khi_tai_cau_hinh_xong(self, danh_sach_cau_hinh: list[dict[str, Any]]) -> None:
        """Cập nhật giá trị các ô trọng số từ dữ liệu backend."""
        for muc in danh_sach_cau_hinh:
            khoa_tho = str(muc.get("metric_key") or "").strip().lower()
            khoa_dich = _ANH_XA_KHOA_BACKEND.get(khoa_tho, khoa_tho)
            gia_tri_tho = muc.get("weight")
            if khoa_dich in self.weight_spins and gia_tri_tho is not None:
                gia_tri = float(gia_tri_tho)
                self.weight_spins[khoa_dich].setValue(
                    gia_tri / 100.0 if gia_tri > 1.0 else gia_tri
                )

    def lay_bang_trong_so(self) -> dict[str, float]:
        """Lấy từ điển trọng số hiện tại của 6 tiêu chí."""
        return {khoa: o_nhap.value() for khoa, o_nhap in self.weight_spins.items()}

    def dat_bang_trong_so(self, weights: dict[str, float]) -> None:
        """Thiết lập trọng số thủ công cho các tiêu chí."""
        for khoa, gia_tri in weights.items():
            if khoa in self.weight_spins:
                self.weight_spins[khoa].setValue(gia_tri)


SettingsScreen = SettingsView
