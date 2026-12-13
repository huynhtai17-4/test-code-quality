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

_CRITERIA_KEYS: tuple[str, ...] = (
    "complexity",
    "security",
    "pylint",
    "health",
    "dependency",
    "malware",
)

_BACKEND_KEY_MAP: dict[str, str] = {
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
        self._viewmodel.ping_result.connect(self._on_ping_result)
        self._viewmodel.configs_loaded.connect(self._on_configs_loaded)
        self._viewmodel.configs_saved.connect(self._on_configs_saved)
        self._viewmodel.ai_health_result.connect(self._on_ai_health_result)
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
        self._on_weight_changed()

    def _khoi_tao_giao_dien(self) -> None:
        """Xây dựng bố cục cài đặt trong QScrollArea phẳng căn lề trái."""
        self.setObjectName("SettingsView")
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea(self)
        scroll.setObjectName("SettingsScroll")
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)

        content_widget = QWidget()
        content_widget.setObjectName("SettingsContent")
        content_layout = QVBoxLayout(content_widget)
        content_layout.setContentsMargins(32, 28, 32, 28)
        content_layout.setSpacing(16)
        content_layout.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)

        form_container = QWidget(content_widget)
        form_container.setObjectName("SettingsFormContainer")
        form_container.setMaximumWidth(720)
        form_layout = QVBoxLayout(form_container)
        form_layout.setContentsMargins(0, 0, 0, 0)
        form_layout.setSpacing(16)

        form_layout.addWidget(
            PageHeader(
                "Cài đặt",
                "Thiết lập kết nối máy chủ phân tích và cấu hình trọng số đánh giá",
                form_container,
            )
        )
        form_layout.addWidget(self._server_panel)
        form_layout.addWidget(self._ai_panel)
        form_layout.addWidget(self._create_weights_section())
        form_layout.addLayout(self._create_action_buttons())

        content_layout.addWidget(form_container)
        scroll.setWidget(content_widget)
        root_layout.addWidget(scroll)

    def _create_weights_section(self) -> QWidget:
        """Tạo thẻ Panel thiết lập trọng số cho 6 tiêu chí đánh giá."""
        panel = Panel(self)
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(20, 18, 20, 20)
        layout.setSpacing(14)

        title_lbl = QLabel("TRỌNG SỐ TIÊU CHÍ ĐÁNH GIÁ", panel)
        title_lbl.setStyleSheet(
            f"font-size: 13px; font-weight: 700; color: {TEXT_MAIN}; letter-spacing: 0.5px;"
        )
        desc_lbl = QLabel(
            "Điều chỉnh tỷ trọng đóng góp của từng tiêu chí vào điểm tổng kết (thang 0–100). "
            "Tổng 6 trọng số phải bằng đúng 1.00.",
            panel,
        )
        desc_lbl.setWordWrap(True)
        desc_lbl.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 12px;")
        layout.addWidget(title_lbl)
        layout.addWidget(desc_lbl)
        layout.addWidget(create_separator())

        form_layout = QVBoxLayout()
        form_layout.setSpacing(8)
        for idx, key in enumerate(_CRITERIA_KEYS):
            row_widget, spin = create_criterion_row(key, self._on_weight_changed)
            self.weight_spins[key] = spin
            form_layout.addWidget(row_widget)
            if idx < len(_CRITERIA_KEYS) - 1:
                form_layout.addWidget(create_separator())

        layout.addLayout(form_layout)
        layout.addWidget(create_total_weights_card(self.lbl_total_value, self.lbl_total_status))
        return panel

    def _create_action_buttons(self) -> QHBoxLayout:
        """Tạo hàng nút thao tác khôi phục mặc định và lưu thay đổi."""
        layout = QHBoxLayout()
        layout.setSpacing(12)
        self.btn_reset.clicked.connect(self._on_reset_clicked)
        self.btn_save.setProperty("role", "primary")
        self.btn_save.clicked.connect(self._on_save_clicked)
        layout.addWidget(self.btn_reset)
        layout.addStretch()
        layout.addWidget(self.btn_save)
        return layout

    def _on_weight_changed(self) -> None:
        """Tính tổng 6 trọng số và bật/tắt nút Lưu thay đổi."""
        total = round(sum(spin.value() for spin in self.weight_spins.values()), 2)
        self.lbl_total_value.setText(f"Tổng hiện tại: {total:.2f}")
        is_valid = abs(total - 1.00) <= 0.001
        self.lbl_total_status.setText(
            "● Tổng trọng số hợp lệ (1.00)"
            if is_valid
            else f"Tổng trọng số đang là {total:.2f}. Cần bằng đúng 1.00 để lưu."
        )
        color = GRADE_A if is_valid else SEV_CRITICAL
        self.lbl_total_status.setStyleSheet(
            f"color: {color}; font-size: 13px; background: transparent; border: none;"
        )
        self.btn_save.setEnabled(is_valid)

    def _on_ping_result(self, is_ok: bool, message: str) -> None:
        """Chuyển tiếp kết quả Ping tới ServerConfigPanel."""
        self._server_panel.set_ping_result(is_ok, message)

    def _on_ai_health_result(self, is_ok: bool, message: str) -> None:
        """Chuyển tiếp kết quả kiểm tra AI tới AiConfigPanel."""
        self._ai_panel.set_health_result(is_ok, message)

    def _on_reset_clicked(self) -> None:
        """Khôi phục toàn bộ 6 trọng số về giá trị mặc định chuẩn."""
        for key in _CRITERIA_KEYS:
            if key in self.weight_spins:
                self.weight_spins[key].setValue(DEFAULT_WEIGHTS.get(key, 0.15))
        self.status_message.emit("Đã khôi phục trọng số về giá trị mặc định.")

    def _on_save_clicked(self) -> None:
        """Lưu cấu hình máy chủ, AI và 6 trọng số qua ViewModel."""
        host, port = self._server_panel.get_host_port()
        ai_endpoint, ai_model = self._ai_panel.lay_cau_hinh_ai()
        self.btn_save.setEnabled(False)
        self._viewmodel.luu_toan_bo_cai_dat(host, port, ai_endpoint, ai_model, self.lay_bang_trong_so())
        self.server_config_changed.emit(host, port)

    def _on_configs_saved(self, _success: bool, _message: str) -> None:
        """Khôi phục trạng thái nút lưu sau khi ViewModel hoàn tất."""
        self.btn_save.setEnabled(True)

    def tai_cau_hinh_hien_tai(self) -> None:
        """Kích hoạt ViewModel tải cấu hình trọng số từ backend."""
        self._viewmodel.tai_cau_hinh_hien_tai()

    def _on_configs_loaded(self, configs: list[dict[str, Any]]) -> None:
        """Cập nhật giá trị các ô trọng số từ dữ liệu backend."""
        for item in configs:
            raw_key = str(item.get("metric_key") or "").strip().lower()
            target_key = _BACKEND_KEY_MAP.get(raw_key, raw_key)
            raw_val = item.get("weight")
            if target_key in self.weight_spins and raw_val is not None:
                val = float(raw_val)
                self.weight_spins[target_key].setValue(val / 100.0 if val > 1.0 else val)

    def lay_bang_trong_so(self) -> dict[str, float]:
        """Lấy từ điển trọng số hiện tại của 6 tiêu chí."""
        return {key: spin.value() for key, spin in self.weight_spins.items()}

    def dat_bang_trong_so(self, weights: dict[str, float]) -> None:
        """Thiết lập trọng số thủ công cho các tiêu chí."""
        for key, val in weights.items():
            if key in self.weight_spins:
                self.weight_spins[key].setValue(val)


SettingsScreen = SettingsView
