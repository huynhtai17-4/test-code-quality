"""Component thanh điều hướng bên trái (SidebarWidget) cho cửa sổ chính."""

from __future__ import annotations

from PyQt6.QtCore import QSize, Qt, pyqtSignal  # pylint: disable=no-name-in-module
from PyQt6.QtGui import (  # pylint: disable=no-name-in-module
    QColor,
    QIcon,
    QPainter,
    QPen,
    QPixmap,
)
from PyQt6.QtWidgets import (  # pylint: disable=no-name-in-module
    QButtonGroup,
    QFrame,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from frontend import config
from frontend.ui import theme

_MUC_DIEU_HUONG: tuple[tuple[int, str, str, str], ...] = (
    (0, "projects", "Dự án", "Quản lý danh sách dự án"),
    (1, "analysis", "Phân tích", "Phân tích và kiểm định chất lượng mã nguồn"),
    (2, "issues", "Lỗi phát hiện", "Chi tiết lỗi phát hiện và đề xuất khắc phục"),
    (3, "history", "Lịch sử quét", "Lịch sử các phiên quét và so sánh chất lượng"),
)


def _ve_bieu_tuong_pixmap(loai_bieu_tuong: str, ma_mau: str, kich_thuoc: int = 16) -> QPixmap:
    """Vẽ icon tối giản nét mảnh 1.5px bằng QPainter cho Sidebar."""
    anh_dem = QPixmap(kich_thuoc, kich_thuoc)
    anh_dem.fill(Qt.GlobalColor.transparent)

    but_ve = QPainter(anh_dem)
    but_ve.setRenderHint(QPainter.RenderHint.Antialiasing)

    net_ve = QPen(QColor(ma_mau), 1.5)
    net_ve.setCapStyle(Qt.PenCapStyle.RoundCap)
    net_ve.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    but_ve.setPen(net_ve)

    if loai_bieu_tuong == "projects":
        but_ve.drawLine(2, 3, 5, 3)
        but_ve.drawLine(5, 3, 7, 5)
        but_ve.drawLine(7, 5, 14, 5)
        but_ve.drawLine(14, 5, 14, 13)
        but_ve.drawLine(14, 13, 2, 13)
        but_ve.drawLine(2, 13, 2, 3)
    elif loai_bieu_tuong == "analysis":
        but_ve.drawLine(3, 13, 3, 8)
        but_ve.drawLine(6, 13, 6, 4)
        but_ve.drawLine(10, 13, 10, 7)
        but_ve.drawLine(13, 13, 13, 3)
        but_ve.drawLine(2, 14, 14, 14)
    elif loai_bieu_tuong == "issues":
        but_ve.drawLine(8, 2, 14, 13)
        but_ve.drawLine(14, 13, 2, 13)
        but_ve.drawLine(2, 13, 8, 2)
        but_ve.drawLine(8, 5, 8, 9)
        but_ve.drawPoint(8, 11)
    elif loai_bieu_tuong == "history":
        but_ve.drawEllipse(2, 2, 12, 12)
        but_ve.drawLine(8, 4, 8, 8)
        but_ve.drawLine(8, 8, 11, 8)
    elif loai_bieu_tuong == "settings":
        but_ve.drawEllipse(4, 4, 8, 8)
        but_ve.drawLine(8, 1, 8, 3)
        but_ve.drawLine(8, 13, 8, 15)
        but_ve.drawLine(1, 8, 3, 8)
        but_ve.drawLine(13, 8, 15, 8)
        but_ve.drawLine(3, 3, 5, 5)
        but_ve.drawLine(11, 11, 13, 13)
        but_ve.drawLine(3, 13, 5, 11)
        but_ve.drawLine(11, 5, 13, 3)

    but_ve.end()
    return anh_dem


def _tao_bieu_tuong_thanh_ben(loai_bieu_tuong: str) -> QIcon:
    """Tạo QIcon 2 trạng thái: bình thường (#64748B) và kích hoạt (#FFFFFF)."""
    bieu_tuong = QIcon()
    bieu_tuong.addPixmap(
        _ve_bieu_tuong_pixmap(loai_bieu_tuong, "#64748B"), QIcon.Mode.Normal, QIcon.State.Off
    )
    bieu_tuong.addPixmap(
        _ve_bieu_tuong_pixmap(loai_bieu_tuong, "#FFFFFF"), QIcon.Mode.Normal, QIcon.State.On
    )
    return bieu_tuong


class SidebarWidget(QFrame):
    """Cột điều hướng bên trái cố định 188px kèm thẻ trạng thái máy chủ."""

    tab_selected = pyqtSignal(int)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("Sidebar")
        self.setFixedWidth(theme.SIDEBAR_WIDTH)

        self._btn_group = QButtonGroup(self)
        self._btn_group.setExclusive(True)
        self._lbl_server_status: QLabel | None = None

        self._khoi_tao_giao_dien()

    def _khoi_tao_giao_dien(self) -> None:
        """Khởi tạo logo, nhóm nút điều hướng và thẻ trạng thái kết nối."""
        bo_cuc = QVBoxLayout(self)
        bo_cuc.setContentsMargins(0, 0, 0, 12)
        bo_cuc.setSpacing(2)

        nhan_logo = QLabel("Code Quality", self)
        nhan_logo.setObjectName("SidebarLogo")
        nhan_logo.setStyleSheet(
            "color: #0F172A; font-size: 15px; font-weight: 700; padding: 16px 16px 12px 16px;"
        )
        bo_cuc.addWidget(nhan_logo)

        for chi_so, khoa_bieu_tuong, nhan, goi_y in _MUC_DIEU_HUONG:
            nut = self._tao_nut_dieu_huong(khoa_bieu_tuong, nhan, goi_y)
            self._btn_group.addButton(nut, chi_so)
            bo_cuc.addWidget(nut)

        bo_cuc.addStretch()
        bo_cuc.addWidget(self._tao_the_may_chu())

        duong_ke_ngan = QFrame(self)
        duong_ke_ngan.setObjectName("SidebarSeparator")
        duong_ke_ngan.setFrameShape(QFrame.Shape.HLine)
        bo_cuc.addWidget(duong_ke_ngan)

        nut_cai_dat = self._tao_nut_dieu_huong(
            "settings",
            "Cài đặt",
            "Cài đặt kết nối máy chủ và trọng số đánh giá",
        )
        self._btn_group.addButton(nut_cai_dat, 4)
        bo_cuc.addWidget(nut_cai_dat)

        self._btn_group.idClicked.connect(self.tab_selected.emit)
        self.set_active_tab(0)

    def _tao_nut_dieu_huong(self, khoa_bieu_tuong: str, van_ban: str, goi_y: str) -> QPushButton:
        """Tạo nút điều hướng có icon 2 trạng thái."""
        nut = QPushButton(van_ban, self)
        nut.setToolTip(goi_y)
        nut.setIcon(_tao_bieu_tuong_thanh_ben(khoa_bieu_tuong))
        nut.setIconSize(QSize(16, 16))
        nut.setCheckable(True)
        return nut

    def _tao_the_may_chu(self) -> QFrame:
        """Tạo thẻ tóm tắt kết nối máy chủ ở đáy Sidebar."""
        the = QFrame(self)
        the.setObjectName("SidebarServerCard")
        bo_cuc_the = QVBoxLayout(the)
        bo_cuc_the.setContentsMargins(8, 6, 8, 6)
        bo_cuc_the.setSpacing(2)

        nhan_tieu_de = QLabel("MÁY CHỦ", the)
        nhan_tieu_de.setStyleSheet("color: #7E8B9B; font-size: 10px; font-weight: bold;")
        self._lbl_server_status = QLabel(
            f"● {config.SERVER_HOST}:{config.SERVER_PORT}",
            the,
        )
        self._lbl_server_status.setStyleSheet(
            f"color: {theme.GRADE_F}; font-size: 11px; font-weight: 500;"
        )

        bo_cuc_the.addWidget(nhan_tieu_de)
        bo_cuc_the.addWidget(self._lbl_server_status)
        return the

    def set_active_tab(self, index: int) -> None:
        """Đồng bộ trạng thái nút đang được chọn theo chỉ mục tab."""
        nut = self._btn_group.button(index)
        if nut and not nut.isChecked():
            nut.setChecked(True)

    def update_server_status(self, is_alive: bool, host: str, port: int) -> None:
        """Cập nhật màu sắc và địa chỉ máy chủ hiển thị ở thẻ trạng thái."""
        if self._lbl_server_status is None:
            return
        if is_alive:
            self._lbl_server_status.setText(f"● {host}:{port}")
            mau_sac = theme.GRADE_A
        else:
            self._lbl_server_status.setText("● Mất kết nối")
            mau_sac = theme.GRADE_F
        self._lbl_server_status.setStyleSheet(
            f"color: {mau_sac}; font-size: 11px; font-weight: 500;"
        )
