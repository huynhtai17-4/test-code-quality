"""Component giao diện hỗ trợ điều chỉnh trọng số đánh giá chất lượng mã nguồn."""

from __future__ import annotations

from typing import Any

from PyQt6.QtCore import Qt  # pylint: disable=no-name-in-module
from PyQt6.QtWidgets import (  # pylint: disable=no-name-in-module
    QDoubleSpinBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from frontend.ui.theme import (
    BORDER_SOFT,
    CRITERIA_LABELS,
    DEFAULT_WEIGHTS,
    TEXT_MAIN,
    TEXT_MUTED,
)

_NHAN_DU_PHONG: dict[str, str] = {
    "malware": "Phát hiện mã độc & AST",
}

_PHU_DE_TIEU_CHI: dict[str, str] = {
    "complexity": "Độ phức tạp Cyclomatic & chỉ số bảo trì (Radon CC/MI)",
    "security": "Lỗ hổng bảo mật & mã độc tiềm ẩn (Bandit)",
    "pylint": "Quy chuẩn cú pháp, cấu trúc & PEP8 (Pylint)",
    "health": "Tần suất commit, hoạt động & tài liệu (Git Health)",
    "dependency": "Lỗ hổng an toàn trong các thư viện phụ thuộc (CVE)",
    "malware": "Hành vi mã độc AST, reverse shell & Shannon Entropy",
}


def create_separator() -> QFrame:
    """Tạo đường phân cách mỏng 1px phẳng theo chuẩn giao diện."""
    duong_ke = QFrame()
    duong_ke.setFrameShape(QFrame.Shape.HLine)
    duong_ke.setFrameShadow(QFrame.Shadow.Plain)
    duong_ke.setStyleSheet(
        f"color: {BORDER_SOFT}; background-color: {BORDER_SOFT}; max-height: 1px;"
    )
    return duong_ke


def create_criterion_row(
    key: str,
    on_changed: Any,
) -> tuple[QWidget, QDoubleSpinBox]:
    """Tạo một dòng cấu hình cho từng tiêu chí đánh giá chất lượng."""
    widget_dong = QWidget()
    bo_cuc_dong = QHBoxLayout(widget_dong)
    bo_cuc_dong.setContentsMargins(0, 4, 0, 4)
    bo_cuc_dong.setSpacing(12)

    cot_ten = QVBoxLayout()
    cot_ten.setSpacing(2)
    chu_tieu_de = CRITERIA_LABELS.get(key, _NHAN_DU_PHONG.get(key, key))
    nhan_ten = QLabel(chu_tieu_de)
    nhan_ten.setStyleSheet(f"font-size: 13px; font-weight: 600; color: {TEXT_MAIN};")
    nhan_phu_de = QLabel(_PHU_DE_TIEU_CHI.get(key, ""))
    nhan_phu_de.setStyleSheet(f"font-size: 11px; color: {TEXT_MUTED};")
    cot_ten.addWidget(nhan_ten)
    cot_ten.addWidget(nhan_phu_de)

    bo_dieu_chinh = QFrame()
    bo_dieu_chinh.setObjectName("CriteriaStepper")
    bo_dieu_chinh.setFixedSize(116, 30)
    bo_cuc_dieu_chinh = QHBoxLayout(bo_dieu_chinh)
    bo_cuc_dieu_chinh.setContentsMargins(0, 0, 0, 0)
    bo_cuc_dieu_chinh.setSpacing(0)

    nut_giam = QPushButton("−")
    nut_giam.setObjectName("StepperMinus")
    nut_giam.setFixedSize(30, 30)
    nut_giam.setCursor(Qt.CursorShape.PointingHandCursor)

    o_nhap_so = QDoubleSpinBox()
    o_nhap_so.setObjectName("StepperSpin")
    o_nhap_so.setRange(0.00, 1.00)
    o_nhap_so.setSingleStep(0.05)
    o_nhap_so.setDecimals(2)
    o_nhap_so.setValue(DEFAULT_WEIGHTS.get(key, 0.15))
    o_nhap_so.valueChanged.connect(on_changed)
    o_nhap_so.setFixedSize(56, 30)
    o_nhap_so.setAlignment(Qt.AlignmentFlag.AlignCenter)

    nut_tang = QPushButton("+")
    nut_tang.setObjectName("StepperPlus")
    nut_tang.setFixedSize(30, 30)
    nut_tang.setCursor(Qt.CursorShape.PointingHandCursor)

    nut_giam.clicked.connect(
        lambda _checked=False, s=o_nhap_so: s.setValue(max(0.0, round(s.value() - 0.05, 2)))
    )
    nut_tang.clicked.connect(
        lambda _checked=False, s=o_nhap_so: s.setValue(min(1.0, round(s.value() + 0.05, 2)))
    )

    bo_cuc_dieu_chinh.addWidget(nut_giam)
    bo_cuc_dieu_chinh.addWidget(o_nhap_so)
    bo_cuc_dieu_chinh.addWidget(nut_tang)

    bo_cuc_dong.addLayout(cot_ten, 1)
    bo_cuc_dong.addWidget(
        bo_dieu_chinh, 0, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
    )
    return widget_dong, o_nhap_so


def create_total_weights_card(lbl_val: QLabel, lbl_status: QLabel) -> QFrame:
    """Tạo thẻ tóm tắt và kiểm tra tính hợp lệ của tổng 6 trọng số."""
    the = QFrame()
    the.setStyleSheet(
        "background-color: #F8FAFC; border: 1px solid #E2E5E9; border-radius: 4px;"
    )
    hop = QHBoxLayout(the)
    hop.setContentsMargins(12, 10, 12, 10)
    hop.setSpacing(14)

    lbl_val.setStyleSheet(
        f"font-size: 13px; font-weight: 600; color: {TEXT_MAIN}; "
        "background: transparent; border: none;"
    )
    lbl_status.setStyleSheet("font-size: 13px; background: transparent; border: none;")

    hop.addWidget(lbl_val)
    hop.addWidget(lbl_status, 1)
    return the
