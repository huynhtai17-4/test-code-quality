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


def _tao_tieu_de_phan(tieu_de: str, mo_ta: str, cha: QWidget) -> QVBoxLayout:
    """Tạo khối tiêu đề và mô tả ngắn cho từng thẻ cấu hình."""
    hop_tieu_de = QVBoxLayout()
    hop_tieu_de.setSpacing(4)
    nhan_tieu_de = QLabel(tieu_de, cha)
    nhan_tieu_de.setStyleSheet(
        f"font-size: 13px; font-weight: 700; color: {TEXT_MAIN}; letter-spacing: 0.5px;"
    )
    nhan_mo_ta = QLabel(mo_ta, cha)
    nhan_mo_ta.setWordWrap(True)
    nhan_mo_ta.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 12px;")
    hop_tieu_de.addWidget(nhan_tieu_de)
    hop_tieu_de.addWidget(nhan_mo_ta)
    return hop_tieu_de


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
        bo_cuc = QVBoxLayout(self)
        bo_cuc.setContentsMargins(20, 18, 20, 20)
        bo_cuc.setSpacing(14)

        bo_cuc.addLayout(
            _tao_tieu_de_phan(
                "KẾT NỐI MÁY CHỦ",
                "Cấu hình địa chỉ IP và cổng giao tiếp TCP Socket với máy chủ Backend phân tích",
                self,
            )
        )
        bo_cuc.addWidget(create_separator())

        bieu_mau = QFormLayout()
        bieu_mau.setSpacing(12)
        bieu_mau.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)
        self.ip_edit.setPlaceholderText("ví dụ: 127.0.0.1")
        self.port_spin.setRange(1024, 65535)
        self.port_spin.setValue(config.SERVER_PORT)
        bieu_mau.addRow("Địa chỉ IP:", self.ip_edit)
        bieu_mau.addRow("Cổng kết nối:", self.port_spin)
        bo_cuc.addLayout(bieu_mau)

        bo_cuc_ping = QHBoxLayout()
        bo_cuc_ping.setSpacing(12)
        self.btn_ping.clicked.connect(self._khi_nhan_kiem_tra_ket_noi)
        self.lbl_ping_result.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 12px;")
        bo_cuc_ping.addWidget(self.btn_ping)
        bo_cuc_ping.addWidget(self.lbl_ping_result, 1)
        bo_cuc.addLayout(bo_cuc_ping)

    def _khi_nhan_kiem_tra_ket_noi(self) -> None:
        """Phát tín hiệu yêu cầu kiểm tra kết nối máy chủ."""
        may_chu, cong = self.get_host_port()
        self.btn_ping.setEnabled(False)
        self.lbl_ping_result.setText("Đang kiểm tra kết nối...")
        self.lbl_ping_result.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 13px;")
        self.ping_requested.emit(may_chu, cong)

    def get_host_port(self) -> tuple[str, int]:
        """Trả về cặp (host, port) hiện đang nhập trên form."""
        may_chu = self.ip_edit.text().strip() or config.SERVER_HOST
        return may_chu, self.port_spin.value()

    def set_ping_result(self, is_ok: bool, message: str) -> None:
        """Hiển thị kết quả kiểm tra kết nối từ ViewModel."""
        self.btn_ping.setEnabled(True)
        self.lbl_ping_result.setText(message)
        mau_sac = GRADE_A if is_ok else GRADE_F
        self.lbl_ping_result.setStyleSheet(f"color: {mau_sac}; font-size: 13px;")


class AiConfigPanel(Panel):
    """Thẻ cấu hình địa chỉ AI Proxy, mô hình và nút kiểm tra sức khỏe AI."""

    health_check_requested = pyqtSignal(object)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.ai_endpoint_edit = QLineEdit(config.AI_ENDPOINT, self)
        self.ai_model_combo = QComboBox(self)
        self.ai_model_combo.addItem("AI Tiêu chuẩn", "deepseek-chat")
        self.ai_model_combo.addItem("AI Suy luận nâng cao", "deepseek-reasoner")
        chi_so = self.ai_model_combo.findData(config.AI_MODEL)
        if chi_so >= 0:
            self.ai_model_combo.setCurrentIndex(chi_so)
        self.btn_check_ai = QPushButton("Kiểm tra kết nối AI", self)
        self.lbl_ai_result = QLabel("", self)
        self._khoi_tao_giao_dien()

    def _khoi_tao_giao_dien(self) -> None:
        """Khởi tạo form nhập địa chỉ proxy AI và khu vực phản hồi kiểm tra."""
        bo_cuc = QVBoxLayout(self)
        bo_cuc.setContentsMargins(20, 18, 20, 20)
        bo_cuc.setSpacing(14)

        bo_cuc.addLayout(
            _tao_tieu_de_phan(
                "CẤU HÌNH TRÍ TUỆ NHÂN TẠO (AI)",
                "Cấu hình địa chỉ proxy và mô hình AI để phân tích chuyên sâu các lỗi Critical/High",
                self,
            )
        )
        bo_cuc.addWidget(create_separator())

        bieu_mau = QFormLayout()
        bieu_mau.setSpacing(12)
        bieu_mau.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)
        self.ai_endpoint_edit.setPlaceholderText("http://127.0.0.1:8001/chat")
        bieu_mau.addRow("Địa chỉ AI Proxy:", self.ai_endpoint_edit)
        bieu_mau.addRow("Mô hình AI:", self.ai_model_combo)
        bo_cuc.addLayout(bieu_mau)

        bo_cuc_kiem_tra = QHBoxLayout()
        bo_cuc_kiem_tra.setSpacing(12)
        self.btn_check_ai.clicked.connect(self._khi_nhan_kiem_tra_ai)
        self.lbl_ai_result.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 12px;")
        bo_cuc_kiem_tra.addWidget(self.btn_check_ai)
        bo_cuc_kiem_tra.addWidget(self.lbl_ai_result, 1)
        bo_cuc.addLayout(bo_cuc_kiem_tra)

    def _khi_nhan_kiem_tra_ai(self) -> None:
        """Phát tín hiệu yêu cầu kiểm tra kết nối AI."""
        diem_cuoi = self.ai_endpoint_edit.text().strip() or None
        self.btn_check_ai.setEnabled(False)
        self.lbl_ai_result.setText("Đang kiểm tra kết nối AI...")
        self.lbl_ai_result.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 13px;")
        self.health_check_requested.emit(diem_cuoi)

    def lay_cau_hinh_ai(self) -> tuple[str, str]:
        """Trả về cặp (ai_endpoint, ai_model) hiện đang chọn trên form."""
        diem_cuoi = self.ai_endpoint_edit.text().strip() or config.AI_ENDPOINT
        mo_hinh = str(
            self.ai_model_combo.currentData()
            or self.ai_model_combo.currentText()
            or config.AI_MODEL
        ).strip()
        return diem_cuoi, mo_hinh

    def set_health_result(self, is_ok: bool, message: str) -> None:
        """Hiển thị kết quả kiểm tra sức khỏe AI từ ViewModel."""
        self.btn_check_ai.setEnabled(True)
        self.lbl_ai_result.setText(message)
        mau_sac = GRADE_A if is_ok else GRADE_F
        self.lbl_ai_result.setStyleSheet(f"color: {mau_sac}; font-size: 13px;")
