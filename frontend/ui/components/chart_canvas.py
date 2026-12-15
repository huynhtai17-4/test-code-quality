"""Canvas tích hợp Matplotlib hiển thị các loại biểu đồ trực quan."""

import base64
import io
import logging
import math
from typing import Any

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from PyQt6.QtCore import Qt  # pylint: disable=no-name-in-module
from PyQt6.QtGui import QWheelEvent  # pylint: disable=no-name-in-module
from PyQt6.QtWidgets import QVBoxLayout, QWidget  # pylint: disable=no-name-in-module

from frontend.ui.theme.chart_style import (
    CHART_ACCENT,
    CHART_SEVERITY_COLORS,
    CHART_TEXT_MUTED,
    CRITERIA_LABELS,
    ap_dung_giao_dien_bieu_do,
)

logger = logging.getLogger(__name__)

_NHAN_RADAR_DA_DONG: dict[str, str] = {
    "complexity": "Độ phức tạp\n& bảo trì",
    "security": "An toàn\nbảo mật",
    "pylint": "Quy chuẩn\nmã nguồn",
    "health": "Sức khỏe\n& Git",
    "dependency": "Thư viện\n& CVE",
    "malware": "Phát hiện\nmã độc & AST",
}


class _ScrollPassThroughCanvas(FigureCanvasQTAgg):  # pylint: disable=too-few-public-methods
    """Canvas Matplotlib bỏ qua wheelEvent để nhường quyền cuộn cho QScrollArea cha."""

    def wheelEvent(self, event: QWheelEvent | None) -> None:  # pylint: disable=invalid-name
        """Từ chối sự kiện lăn chuột để truyền mượt lên khung cuộn cha."""
        if event is not None:
            event.ignore()


class AnalysisChartCanvas(QWidget):
    """
    Widget nhúng Matplotlib phẳng cho màn hình Phân tích.

    Cung cấp các phương thức vẽ:
    - Donut phân bố mức độ lỗi (Critical/High/Medium/Low).
    - Đa giác Radar 6 tiêu chí chấm điểm (thang 0-100).
    - Biểu đồ cột ngang Top 5 file có nguy cơ cao nhất.
    - Xuất ảnh đồ thị PNG chất lượng cao.
    """

    def __init__(
        self,
        parent: QWidget | None = None,
        width: float = 4.6,
        height: float = 3.2,
        dpi: int = 100,
    ) -> None:
        super().__init__(parent)
        ap_dung_giao_dien_bieu_do()

        self.fig = Figure(figsize=(width, height), dpi=dpi)
        self.canvas = _ScrollPassThroughCanvas(self.fig)
        self.canvas.setFocusPolicy(Qt.FocusPolicy.NoFocus)

        bo_cuc = QVBoxLayout(self)
        bo_cuc.setContentsMargins(0, 0, 0, 0)
        bo_cuc.addWidget(self.canvas)

        self.ve_trang_thai_trong("Chưa có dữ liệu biểu đồ")

    def ve_trang_thai_trong(self, message: str = "Chưa có dữ liệu biểu đồ") -> None:
        """Hiển thị dòng chữ thông báo giữa canvas khi chưa có dữ liệu."""
        self.fig.clear()
        truc = self.fig.add_subplot(111)
        truc.axis("off")
        truc.text(
            0.5,
            0.5,
            message,
            ha="center",
            va="center",
            color=CHART_TEXT_MUTED,
            fontsize=11,
            transform=truc.transAxes,
        )
        self.canvas.draw()

    def ve_bieu_do_tron_muc_do_loi(self, distribution: dict[str, int]) -> None:
        """Vẽ biểu đồ hình vành khuyên (Donut) phân bố 4 mức độ nghiêm trọng của lỗi."""
        self.fig.clear()
        phan_bo = distribution or {}
        dac_ta = (
            ("Critical", "Nghiêm trọng"),
            ("High", "Cao"),
            ("Medium", "Trung bình"),
            ("Low", "Thấp"),
        )
        muc_tho = [
            (muc_do, nhan_vi, int(phan_bo.get(muc_do) or phan_bo.get(muc_do.lower()) or 0))
            for muc_do, nhan_vi in dac_ta
        ]
        tong = sum(so_luong for _, _, so_luong in muc_tho)
        if tong <= 0:
            self.ve_trang_thai_trong("Chưa ghi nhận lỗi nào trong dự án")
            return

        muc_hop_le = [(muc_do, nhan, so_luong) for muc_do, nhan, so_luong in muc_tho if so_luong > 0]
        truc = self.fig.add_subplot(111)
        cac_mieng, _, _ = truc.pie(
            [so_luong for _, _, so_luong in muc_hop_le],
            labels=None,
            colors=[CHART_SEVERITY_COLORS[muc_do] for muc_do, _, _ in muc_hop_le],
            startangle=140,
            autopct=lambda pct: f"{pct:.1f}%" if pct >= 6.0 else "",
            pctdistance=0.77,
            wedgeprops={"width": 0.45, "edgecolor": "#FFFFFF", "linewidth": 1.5},
            textprops={"color": "#FFFFFF", "fontsize": 8.5, "fontweight": "semibold"},
        )
        truc.text(
            0,
            0,
            f"Tổng\n{tong}",
            ha="center",
            va="center",
            fontsize=10.5,
            fontweight="semibold",
            color="#1E293B",
        )
        truc.legend(
            cac_mieng,
            [
                f"{nhan}: {so_luong} ({(so_luong / tong) * 100:.1f}%)"
                for _, nhan, so_luong in muc_hop_le
            ],
            loc="center left",
            bbox_to_anchor=(0.92, 0.5),
            frameon=False,
            fontsize=9,
            labelcolor=CHART_TEXT_MUTED,
            handlelength=1.2,
            handletextpad=0.6,
            labelspacing=0.8,
        )
        truc.set_title("Phân bố mức độ lỗi", pad=12)
        self.fig.subplots_adjust(left=0.04, right=0.62, top=0.86, bottom=0.06)
        self.canvas.draw()

    def ve_bieu_do_radar_tieu_chi(self, criteria_scores: dict[str, float]) -> None:
        """Vẽ biểu đồ Radar đa giác 5-6 tiêu chí đánh giá chất lượng (thang điểm 0–100)."""
        self.fig.clear()
        if not criteria_scores:
            self.ve_trang_thai_trong("Chưa có điểm tiêu chí")
            return

        tat_ca_khoa = ("complexity", "security", "pylint", "health", "dependency", "malware")
        danh_sach_khoa = tat_ca_khoa if "malware" in criteria_scores else tat_ca_khoa[:-1]

        nhan = [
            _NHAN_RADAR_DA_DONG.get(khoa, CRITERIA_LABELS.get(khoa, khoa))
            for khoa in danh_sach_khoa
        ]
        gia_tri_tho = [float(criteria_scores.get(khoa, 0.0)) for khoa in danh_sach_khoa]

        so_tieu_chi = len(danh_sach_khoa)
        cac_goc = [chi_so / float(so_tieu_chi) * 2 * math.pi for chi_so in range(so_tieu_chi)]
        cac_goc += cac_goc[:1]
        gia_tri = gia_tri_tho + gia_tri_tho[:1]

        truc = self.fig.add_subplot(111, polar=True)
        truc.set_theta_offset(math.pi / 2)
        truc.set_theta_direction(-1)

        truc.set_xticks(cac_goc[:-1])
        truc.set_xticklabels(nhan, fontsize=8.5, color=CHART_TEXT_MUTED)
        truc.tick_params(axis="x", pad=15)

        truc.set_rlabel_position(30)
        truc.set_yticks([20, 40, 60, 80, 100])
        truc.set_yticklabels(
            ["20", "40", "60", "80", "100"],
            fontsize=7.5,
            color=CHART_TEXT_MUTED,
            alpha=0.85,
        )
        truc.set_ylim(0, 100)

        truc.plot(cac_goc, gia_tri, color=CHART_ACCENT, linewidth=2, linestyle="solid")
        truc.fill(cac_goc, gia_tri, color=CHART_ACCENT, alpha=0.15)
        truc.set_title(f"Đa giác {so_tieu_chi} tiêu chí kiểm định", pad=6)

        self.fig.subplots_adjust(top=0.78, bottom=0.14, left=0.14, right=0.86)
        self.canvas.draw()

    def ve_bieu_do_top_tep_rui_ro(self, top_files: list[dict[str, Any]]) -> None:
        """Vẽ biểu đồ cột ngang cho Top 5 tệp tin rủi ro cao nhất."""
        self.fig.clear()
        if not top_files:
            self.ve_trang_thai_trong("Chưa có thống kê tệp tin rủi ro")
            return

        tep_sap_xep = sorted(
            top_files,
            key=lambda muc: int(muc.get("total_issues", 0) or 0),
            reverse=True,
        )
        top_5 = tep_sap_xep[:5]
        danh_sach_ten: list[str] = []
        danh_sach_so_loi: list[int] = []

        for muc in top_5:
            ten_tho = str(muc.get("file", "unknown")).replace("\\", "/")
            ten_ngan = ten_tho if len(ten_tho) <= 28 else f"...{ten_tho[-25:]}"
            danh_sach_ten.append(ten_ngan)
            danh_sach_so_loi.append(int(muc.get("total_issues", 0) or 0))

        truc = self.fig.add_subplot(111)
        vi_tri_y = list(range(len(danh_sach_ten)))
        cac_cot = truc.barh(
            vi_tri_y, danh_sach_so_loi, color=CHART_ACCENT, height=0.55, edgecolor="none"
        )
        truc.set_yticks(vi_tri_y)
        truc.set_yticklabels(danh_sach_ten, fontsize=9, color=CHART_TEXT_MUTED)
        truc.invert_yaxis()
        truc.set_xlabel("Số lượng lỗi", fontsize=9, color=CHART_TEXT_MUTED)
        truc.set_title("Top 5 tệp tin rủi ro cao nhất", pad=10)

        gia_tri_toi_da = max(danh_sach_so_loi) if danh_sach_so_loi else 10
        truc.set_xlim(0, max(gia_tri_toi_da * 1.25, 10))
        truc.bar_label(cac_cot, padding=6, fontsize=9, color=CHART_TEXT_MUTED)

        self.fig.subplots_adjust(left=0.25, right=0.96, top=0.84, bottom=0.18)
        self.canvas.draw()

    def luu_anh_bieu_do(self, file_path: str) -> bool:
        """Xuất đồ thị hiện tại ra tệp tin ảnh PNG độ phân giải cao."""
        try:
            self.fig.savefig(file_path, dpi=300, bbox_inches="tight")
            return True
        except Exception as ngoai_le:  # pylint: disable=broad-exception-caught
            logger.error("Lỗi khi lưu biểu đồ ra tệp: %s", ngoai_le)
            return False

    def xuat_anh_base64_png(self) -> str:
        """Trích xuất ảnh PNG base64 của biểu đồ hiện tại."""
        try:
            bo_dem = io.BytesIO()
            self.fig.savefig(bo_dem, format="png", dpi=150, bbox_inches="tight")
            bo_dem.seek(0)
            return base64.b64encode(bo_dem.read()).decode("utf-8")
        except Exception as ngoai_le:  # pylint: disable=broad-exception-caught
            logger.error("Lỗi khi xuất ảnh biểu đồ sang base64: %s", ngoai_le)
            return ""

    def chuyen_sang_anh_base64(self) -> str:
        """Bí danh cho export_base64_png hỗ trợ tạo báo cáo HTML."""
        return self.xuat_anh_base64_png()
