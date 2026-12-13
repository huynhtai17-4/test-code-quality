"""Canvas tích hợp Matplotlib hiển thị các loại biểu đồ trực quan."""

import base64
import io
import logging
import math
from typing import Any

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from PyQt6.QtWidgets import QVBoxLayout, QWidget  # pylint: disable=no-name-in-module

from frontend.ui.theme.chart_style import (
    CHART_ACCENT,
    CHART_SEVERITY_COLORS,
    CHART_TEXT_MUTED,
    CRITERIA_LABELS,
    ap_dung_giao_dien_bieu_do,
)

logger = logging.getLogger(__name__)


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
        self.canvas = FigureCanvasQTAgg(self.fig)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.canvas)

        self.ve_trang_thai_trong("Chưa có dữ liệu biểu đồ")

    def ve_trang_thai_trong(self, message: str = "Chưa có dữ liệu biểu đồ") -> None:
        """Hiển thị dòng chữ thông báo giữa canvas khi chưa có dữ liệu."""
        self.fig.clear()
        ax = self.fig.add_subplot(111)
        ax.axis("off")
        ax.text(
            0.5,
            0.5,
            message,
            ha="center",
            va="center",
            color=CHART_TEXT_MUTED,
            fontsize=11,
            transform=ax.transAxes,
        )
        self.canvas.draw()

    def ve_bieu_do_tron_muc_do_loi(self, distribution: dict[str, int]) -> None:
        """Vẽ biểu đồ hình vành khuyên (Donut) phân bố 4 mức độ nghiêm trọng của lỗi."""
        self.fig.clear()
        dist = distribution or {}
        spec = (
            ("Critical", "Nghiêm trọng"),
            ("High", "Cao"),
            ("Medium", "Trung bình"),
            ("Low", "Thấp"),
        )
        raw_items = [
            (lvl, lbl_vi, int(dist.get(lvl) or dist.get(lvl.lower()) or 0))
            for lvl, lbl_vi in spec
        ]
        total = sum(cnt for _, _, cnt in raw_items)
        if total <= 0:
            self.ve_trang_thai_trong("Chưa ghi nhận lỗi nào trong dự án")
            return

        active = [(lvl, lbl, cnt) for lvl, lbl, cnt in raw_items if cnt > 0]
        ax = self.fig.add_subplot(111)
        ax.pie(
            [cnt for _, _, cnt in active],
            labels=[f"{lbl}\n{cnt} ({(cnt / total) * 100:.1f}%)" for _, lbl, cnt in active],
            colors=[CHART_SEVERITY_COLORS[lvl] for lvl, _, _ in active],
            startangle=140,
            wedgeprops={"width": 0.45, "edgecolor": "#FFFFFF", "linewidth": 1.5},
            textprops={"color": CHART_TEXT_MUTED, "fontsize": 9},
        )
        ax.set_title("Phân bố mức độ lỗi", pad=12)
        try:
            self.fig.tight_layout()
        except Exception as exc:  # pylint: disable=broad-exception-caught
            logger.debug("Bỏ qua lỗi căn chỉnh layout biểu đồ tròn: %s", exc)
        self.canvas.draw()

    def ve_bieu_do_radar_tieu_chi(self, criteria_scores: dict[str, float]) -> None:
        """Vẽ biểu đồ Radar đa giác 5-6 tiêu chí đánh giá chất lượng (thang điểm 0–100)."""
        self.fig.clear()
        if not criteria_scores:
            self.ve_trang_thai_trong("Chưa có điểm tiêu chí")
            return

        all_keys = ("complexity", "security", "pylint", "health", "dependency", "malware")
        keys = all_keys if "malware" in criteria_scores else all_keys[:-1]

        labels = [CRITERIA_LABELS.get(k, k) for k in keys]
        raw_vals = [float(criteria_scores.get(k, 0.0)) for k in keys]

        num_vars = len(keys)
        angles = [n / float(num_vars) * 2 * math.pi for n in range(num_vars)]
        angles += angles[:1]
        values = raw_vals + raw_vals[:1]

        ax = self.fig.add_subplot(111, polar=True)
        ax.set_theta_offset(math.pi / 2)
        ax.set_theta_direction(-1)

        ax.set_xticks(angles[:-1])
        ax.set_xticklabels(labels, fontsize=9, color=CHART_TEXT_MUTED)

        ax.set_rlabel_position(0)
        ax.set_yticks([20, 40, 60, 80, 100])
        ax.set_yticklabels(["20", "40", "60", "80", "100"], fontsize=8, color=CHART_TEXT_MUTED)
        ax.set_ylim(0, 100)

        ax.plot(angles, values, color=CHART_ACCENT, linewidth=2, linestyle="solid")
        ax.fill(angles, values, color=CHART_ACCENT, alpha=0.15)
        ax.set_title(f"Đa giác {num_vars} tiêu chí kiểm định", pad=14)

        try:
            self.fig.tight_layout()
        except Exception as exc:  # pylint: disable=broad-exception-caught
            logger.debug("Bỏ qua lỗi căn chỉnh layout biểu đồ radar: %s", exc)
        self.canvas.draw()

    def ve_bieu_do_top_tep_rui_ro(self, top_files: list[dict[str, Any]]) -> None:
        """Vẽ biểu đồ cột ngang cho Top 5 tệp tin rủi ro cao nhất."""
        self.fig.clear()
        if not top_files:
            self.ve_trang_thai_trong("Chưa có thống kê tệp tin rủi ro")
            return

        top5 = top_files[:5]
        names: list[str] = []
        counts: list[int] = []

        for item in top5:
            raw_name = str(item.get("file", "unknown")).replace("\\", "/")
            short_name = raw_name if len(raw_name) <= 24 else f"...{raw_name[-21:]}"
            names.append(short_name)
            counts.append(int(item.get("total_issues", 0)))

        ax = self.fig.add_subplot(111)
        y_pos = list(range(len(names)))
        bars = ax.barh(y_pos, counts, color=CHART_ACCENT, height=0.55, edgecolor="none")
        ax.set_yticks(y_pos)
        ax.set_yticklabels(names, fontsize=9, color=CHART_TEXT_MUTED)
        ax.invert_yaxis()
        ax.set_xlabel("Số lượng lỗi", fontsize=9, color=CHART_TEXT_MUTED)
        ax.set_title("Top 5 tệp tin rủi ro cao nhất", pad=10)

        max_val = max(counts) if counts else 10
        ax.set_xlim(0, max(max_val * 1.25, 10))
        ax.bar_label(bars, padding=6, fontsize=9, color=CHART_TEXT_MUTED)

        try:
            self.fig.tight_layout()
        except Exception as exc:  # pylint: disable=broad-exception-caught
            logger.debug("Bỏ qua lỗi căn chỉnh layout biểu đồ cột: %s", exc)
        self.canvas.draw()

    def luu_anh_bieu_do(self, file_path: str) -> bool:
        """Xuất đồ thị hiện tại ra tệp tin ảnh PNG độ phân giải cao."""
        try:
            self.fig.savefig(file_path, dpi=300, bbox_inches="tight")
            return True
        except Exception as exc:  # pylint: disable=broad-exception-caught
            logger.error("Lỗi khi lưu biểu đồ ra tệp: %s", exc)
            return False

    def xuat_anh_base64_png(self) -> str:
        """Trích xuất ảnh PNG base64 của biểu đồ hiện tại."""
        try:
            buf = io.BytesIO()
            self.fig.savefig(buf, format="png", dpi=150, bbox_inches="tight")
            buf.seek(0)
            return base64.b64encode(buf.read()).decode("utf-8")
        except Exception as exc:  # pylint: disable=broad-exception-caught
            logger.error("Lỗi khi xuất ảnh biểu đồ sang base64: %s", exc)
            return ""

    def chuyen_sang_anh_base64(self) -> str:
        """Bí danh cho export_base64_png hỗ trợ tạo báo cáo HTML."""
        return self.xuat_anh_base64_png()
