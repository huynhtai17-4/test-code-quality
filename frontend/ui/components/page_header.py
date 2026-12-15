"""Thanh tiêu đề trang (PageHeader) tích hợp nút hành động chuẩn giao diện kỹ thuật."""

from PyQt6.QtWidgets import (  # pylint: disable=no-name-in-module
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from frontend.ui.theme import TEXT_MAIN, TEXT_MUTED


class PageHeader(QWidget):
    """Tiêu đề màn hình gồm nhãn chính, phụ đề kỹ thuật và khu vực nút thao tác bên phải."""

    def __init__(
        self,
        title: str,
        subtitle: str = "",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("PageHeaderWidget")

        bo_cuc_chinh = QHBoxLayout(self)
        bo_cuc_chinh.setContentsMargins(0, 0, 0, 0)
        bo_cuc_chinh.setSpacing(16)

        bo_cuc_chu = QVBoxLayout()
        bo_cuc_chu.setContentsMargins(0, 0, 0, 0)
        bo_cuc_chu.setSpacing(3)

        self._lbl_title = QLabel(title, self)
        self._lbl_title.setObjectName("PageTitle")
        self._lbl_title.setStyleSheet(
            f"color: {TEXT_MAIN}; font-size: 20px; font-weight: 700; "
            "letter-spacing: -0.3px; border: none;"
        )

        self._lbl_subtitle = QLabel(subtitle, self)
        self._lbl_subtitle.setObjectName("PageSubtitle")
        self._lbl_subtitle.setStyleSheet(
            f"color: {TEXT_MUTED}; font-size: 12px; font-weight: 500; border: none;"
        )
        if not subtitle:
            self._lbl_subtitle.hide()

        bo_cuc_chu.addWidget(self._lbl_title)
        bo_cuc_chu.addWidget(self._lbl_subtitle)
        bo_cuc_chinh.addLayout(bo_cuc_chu)

        bo_cuc_chinh.addStretch()

        self._actions_layout = QHBoxLayout()
        self._actions_layout.setContentsMargins(0, 0, 0, 0)
        self._actions_layout.setSpacing(8)
        bo_cuc_chinh.addLayout(self._actions_layout)

    @property
    def lbl_title(self) -> QLabel:
        """Thuộc tính truy cập nhãn tiêu đề."""
        return self._lbl_title

    @property
    def lbl_subtitle(self) -> QLabel:
        """Thuộc tính truy cập nhãn phụ đề."""
        return self._lbl_subtitle

    def dat_tieu_de(self, title: str) -> None:
        """Cập nhật tiêu đề màn hình."""
        self._lbl_title.setText(str(title).strip())

    def dat_phu_de(self, subtitle: str) -> None:
        """Cập nhật phụ đề kỹ thuật."""
        phu_de_sach = str(subtitle).strip()
        self._lbl_subtitle.setText(phu_de_sach)
        self._lbl_subtitle.setVisible(bool(phu_de_sach))

    def them_nut_hanh_dong(self, button: QPushButton) -> None:
        """Thêm nút hành động vào phía bên phải của tiêu đề trang."""
        self._actions_layout.addWidget(button)
