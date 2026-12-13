"""Package tạo báo cáo kiểm định mã nguồn."""

from frontend.reports.report_generator import build_html_report_content
from frontend.utils.score_utils import (
    compute_dual_scores,
    get_grade_for_score,
    get_score_color,
)

__all__ = [
    "build_html_report_content",
    "compute_dual_scores",
    "get_grade_for_score",
    "get_score_color",
]
