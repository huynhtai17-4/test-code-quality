"""Package tiện ích dùng chung cho tầng giao diện và báo cáo Frontend."""

from frontend.utils.score_utils import (
    compute_dual_scores,
    get_grade_for_score,
    get_score_color,
)
from frontend.utils.snippet_utils import prepare_snippet_lines

__all__ = [
    "compute_dual_scores",
    "get_grade_for_score",
    "get_score_color",
    "prepare_snippet_lines",
]
