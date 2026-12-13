"""Package các thành phần giao diện dùng chung (Components) cho Desktop PyQt6."""

from frontend.ui.components.chart_canvas import AnalysisChartCanvas
from frontend.ui.components.empty_state import EmptyState
from frontend.ui.components.grade_label import GradeLabel
from frontend.ui.components.inline_notice import InlineNotice
from frontend.ui.components.page_header import PageHeader
from frontend.ui.components.panel import Panel
from frontend.ui.components.pill_badge_delegate import PillBadgeDelegate
from frontend.ui.components.score_bar import ScoreBar
from frontend.ui.components.severity_badge import SeverityBadge
from frontend.ui.components.status_dot import StatusDot
from frontend.ui.components.table_utils import chuan_hoa_giao_dien_bang

__all__ = [
    "AnalysisChartCanvas",
    "EmptyState",
    "GradeLabel",
    "InlineNotice",
    "PageHeader",
    "Panel",
    "PillBadgeDelegate",
    "ScoreBar",
    "SeverityBadge",
    "StatusDot",
    "chuan_hoa_giao_dien_bang",
]
