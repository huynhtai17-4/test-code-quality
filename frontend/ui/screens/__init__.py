"""Gói xuất 5 màn hình nghiệp vụ chính của tầng giao diện."""

from frontend.ui.screens.analysis.analysis_screen import AnalysisScreen, AnalysisView
from frontend.ui.screens.history.history_screen import HistoryScreen, HistoryView
from frontend.ui.screens.issues.issues_screen import IssuesScreen, IssuesView
from frontend.ui.screens.projects.projects_screen import ProjectsScreen, ProjectsView
from frontend.ui.screens.settings.settings_screen import SettingsScreen, SettingsView

__all__ = [
    "ProjectsView",
    "AnalysisView",
    "IssuesView",
    "HistoryView",
    "SettingsView",
    "ProjectsScreen",
    "AnalysisScreen",
    "IssuesScreen",
    "HistoryScreen",
    "SettingsScreen",
]
