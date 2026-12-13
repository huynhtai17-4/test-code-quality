"""Gói màn hình Phân tích chất lượng mã nguồn và các component con."""

from frontend.ui.screens.analysis.analysis_screen import AnalysisScreen, AnalysisView
from frontend.ui.screens.analysis.charts_tab import AnalysisChartsTab
from frontend.ui.screens.analysis.files_tab import AnalysisFilesTab
from frontend.ui.screens.analysis.overview_tab import AnalysisOverviewTab
from frontend.ui.screens.analysis.report_helper import (
    ghep_noi_bao_cao_html,
    trich_xuat_chi_so_phien,
)
from frontend.ui.screens.analysis.scanning_block import AnalysisScanningBlock
from frontend.ui.screens.analysis.score_block import AnalysisScoreBlock

__all__ = [
    "AnalysisView",
    "AnalysisScreen",
    "AnalysisScoreBlock",
    "AnalysisScanningBlock",
    "AnalysisOverviewTab",
    "AnalysisFilesTab",
    "AnalysisChartsTab",
    "ghep_noi_bao_cao_html",
    "trich_xuat_chi_so_phien",
]
