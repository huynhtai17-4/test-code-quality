"""
Tệp khởi chạy chính của ứng dụng Desktop GUI Client.
Khởi tạo QApplication, nạp QSS, cấu hình Matplotlib và mở MainWindow.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

# Đảm bảo đường dẫn import hoạt động khi chạy từ thư mục bất kỳ
_THU_MUC_GOC = Path(__file__).resolve().parents[1]
if str(_THU_MUC_GOC) not in sys.path:
    sys.path.insert(0, str(_THU_MUC_GOC))

# pylint: disable=no-name-in-module,wrong-import-position
from PyQt6.QtCore import Qt, qInstallMessageHandler
from PyQt6.QtWidgets import QApplication


def _bo_loc_thong_diep_qt(_che_do: Any, _ngu_canh: Any, thong_diep: str) -> None:
    """Bộ lọc thông điệp Qt để loại bỏ các cảnh báo nội bộ không gây hại của Qt C++."""
    chuoi_thong_diep = str(thong_diep)
    if "setPointSize" in chuoi_thong_diep or "already owned by another" in chuoi_thong_diep:
        return
    sys.stderr.write(f"{chuoi_thong_diep}\n")
    sys.stderr.flush()


qInstallMessageHandler(_bo_loc_thong_diep_qt)

from frontend.ui import theme
from frontend.ui.navigation.main_window import MainWindow
from frontend.ui.theme.chart_style import ap_dung_giao_dien_bieu_do


def main() -> None:
    """Khởi tạo toàn bộ môi trường và khởi chạy ứng dụng GUI."""
    ung_dung = QApplication(sys.argv)
    ung_dung.setOrganizationName("CodeQualityAnalyzer")
    ung_dung.setApplicationName("DesktopClient")
    if hasattr(ung_dung.styleHints(), "setColorScheme"):
        ung_dung.styleHints().setColorScheme(Qt.ColorScheme.Light)

    # Nạp và kích hoạt phông chữ kỹ thuật Geist Mono toàn cục
    theme.khoi_tao_phong_chu_ung_dung(ung_dung)

    # Nạp stylesheet hệ thống phẳng
    bang_kieu_giao_dien = theme.nap_tep_giao_dien_qss()
    if bang_kieu_giao_dien:
        ung_dung.setStyleSheet(bang_kieu_giao_dien)

    # Nạp cấu hình đồ thị phẳng của Matplotlib
    ap_dung_giao_dien_bieu_do()

    # Khởi tạo và hiển thị cửa sổ chính
    cua_so_chinh = MainWindow()
    cua_so_chinh.show()

    sys.exit(ung_dung.exec())


if __name__ == "__main__":
    main()
