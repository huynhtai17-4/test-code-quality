"""Các Panel cấu hình kết nối Máy chủ Socket và AI cho SettingsView."""

from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal  # pylint: disable=no-name-in-module
from PyQt6.QtWidgets import (  # pylint: disable=no-name-in-module
    QComboBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from frontend import config
from frontend.ui.components.panel import Panel
from frontend.ui.screens.settings.settings_stepper import create_separator
from frontend.ui.theme import GRADE_A, GRADE_F, TEXT_MAIN, TEXT_MUTED


def _build_section_header(title: str, description: str, parent: QWidget) -> QVBoxLayout:
    """Tạo khối tiêu đề và mô tả ngắn cho từng thẻ cấu hình."""
    header_box = QVBoxLayout()
    header_box.setSpacing(4)
    title_lbl = QLabel(title, parent)
    title_lbl.setStyleSheet(
        f"font-size: 13px; font-weight: 700; color: {TEXT_MAIN}; letter-spacing: 0.5px;"
    )
    desc_lbl = QLabel(description, parent)
    desc_lbl.setWordWrap(True)
    desc_lbl.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 12px;")
    header_box.addWidget(title_lbl)
    header_box.addWidget(desc_lbl)
    return header_box


class ServerConfigPanel(Panel):
    """Thẻ cấu hình địa chỉ IP, cổng kết nối TCP Socket và nút kiểm tra Ping."""

    ping_requested = pyqtSignal(str, int)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.ip_edit = QLineEdit(config.SERVER_HOST, self)
        self.port_spin = QSpinBox(self)
        self.port_spin.setObjectName("PortSpin")
        self.btn_ping = QPushButton("Kiểm tra kết nối", self)
        self.lbl_ping_result = QLabel("", self)
        self._khoi_tao_giao_dien()

    def _khoi_tao_giao_dien(self) -> None:
        """Khởi tạo form nhập địa chỉ máy chủ và khu vực phản hồi Ping."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 20)
        layout.setSpacing(14)

        layout.addLayout(
            _build_section_header(
                "KẾT NỐI MÁY CHỦ",
                "Cấu hình địa chỉ IP và cổng giao tiếp TCP Socket với máy chủ Backend phân tích",
                self,
            )
        )
        layout.addWidget(create_separator())

        form = QFormLayout()
        form.setSpacing(12)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)
        self.ip_edit.setPlaceholderText("ví dụ: 127.0.0.1")
        self.port_spin.setRange(1024, 65535)
        self.port_spin.setValue(config.SERVER_PORT)
        form.addRow("Địa chỉ IP:", self.ip_edit)
        form.addRow("Cổng kết nối:", self.port_spin)
        layout.addLayout(form)

        ping_layout = QHBoxLayout()
        ping_layout.setSpacing(12)
        self.btn_ping.clicked.connect(self._on_ping_clicked)
        self.lbl_ping_result.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 12px;")
        ping_layout.addWidget(self.btn_ping)
        ping_layout.addWidget(self.lbl_ping_result, 1)
        layout.addLayout(ping_layout)

    def _on_ping_clicked(self) -> None:
        """Phát tín hiệu yêu cầu kiểm tra kết nối máy chủ."""
        host, port = self.get_host_port()
        self.btn_ping.setEnabled(False)
        self.lbl_ping_result.setText("Đang kiểm tra kết nối...")
        self.lbl_ping_result.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 13px;")
        self.ping_requested.emit(host, port)

    def get_host_port(self) -> tuple[str, int]:
        """Trả về cặp (host, port) hiện đang nhập trên form."""
        host = self.ip_edit.text().strip() or config.SERVER_HOST
        return host, self.port_spin.value()

    def set_ping_result(self, is_ok: bool, message: str) -> None:
        """Hiển thị kết quả kiểm tra kết nối từ ViewModel."""
        self.btn_ping.setEnabled(True)
        self.lbl_ping_result.setText(message)
        color = GRADE_A if is_ok else GRADE_F
        self.lbl_ping_result.setStyleSheet(f"color: {color}; font-size: 13px;")


class AiConfigPanel(Panel):
    """Thẻ cấu hình địa chỉ AI Proxy, mô hình và nút kiểm tra sức khỏe AI."""

    health_check_requested = pyqtSignal(object)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.ai_endpoint_edit = QLineEdit(config.AI_ENDPOINT, self)
        self.ai_model_combo = QComboBox(self)
        self.ai_model_combo.addItem("AI Tiêu chuẩn", "deepseek-chat")
        self.ai_model_combo.addItem("AI Suy luận nâng cao", "deepseek-reasoner")
        idx = self.ai_model_combo.findData(config.AI_MODEL)
        if idx >= 0:
            self.ai_model_combo.setCurrentIndex(idx)
        self.btn_check_ai = QPushButton("Kiểm tra kết nối AI", self)
        self.lbl_ai_result = QLabel("", self)
        self._khoi_tao_giao_dien()

    def _khoi_tao_giao_dien(self) -> None:
        """Khởi tạo form nhập địa chỉ proxy AI và khu vực phản hồi kiểm tra."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 20)
        layout.setSpacing(14)

        layout.addLayout(
            _build_section_header(
                "CẤU HÌNH TRÍ TUỆ NHÂN TẠO (AI)",
                "Cấu hình địa chỉ proxy và mô hình AI để phân tích chuyên sâu các lỗi Critical/High",
                self,
            )
        )
        layout.addWidget(create_separator())

        form = QFormLayout()
        form.setSpacing(12)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)
        self.ai_endpoint_edit.setPlaceholderText("http://127.0.0.1:8001/chat")
        form.addRow("Địa chỉ AI Proxy:", self.ai_endpoint_edit)
        form.addRow("Mô hình AI:", self.ai_model_combo)
        layout.addLayout(form)

        check_layout = QHBoxLayout()
        check_layout.setSpacing(12)
        self.btn_check_ai.clicked.connect(self._on_check_clicked)
        self.lbl_ai_result.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 12px;")
        check_layout.addWidget(self.btn_check_ai)
        check_layout.addWidget(self.lbl_ai_result, 1)
        layout.addLayout(check_layout)

    def _on_check_clicked(self) -> None:
        """Phát tín hiệu yêu cầu kiểm tra kết nối AI."""
        endpoint = self.ai_endpoint_edit.text().strip() or None
        self.btn_check_ai.setEnabled(False)
        self.lbl_ai_result.setText("Đang kiểm tra kết nối AI...")
        self.lbl_ai_result.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 13px;")
        self.health_check_requested.emit(endpoint)

    def lay_cau_hinh_ai(self) -> tuple[str, str]:
        """Trả về cặp (ai_endpoint, ai_model) hiện đang chọn trên form."""
        endpoint = self.ai_endpoint_edit.text().strip() or config.AI_ENDPOINT
        model = str(
            self.ai_model_combo.currentData()
            or self.ai_model_combo.currentText()
            or config.AI_MODEL
        ).strip()
        return endpoint, model

    def set_health_result(self, is_ok: bool, message: str) -> None:
        """Hiển thị kết quả kiểm tra sức khỏe AI từ ViewModel."""
        self.btn_check_ai.setEnabled(True)
        self.lbl_ai_result.setText(message)
        color = GRADE_A if is_ok else GRADE_F
        self.lbl_ai_result.setStyleSheet(f"color: {color}; font-size: 13px;")
