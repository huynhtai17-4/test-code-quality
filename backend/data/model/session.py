"""Mô hình dữ liệu thuần (Data Model / DTO) cho phiên phân tích."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional


@dataclass
class AnalysisSession:  # pylint: disable=too-many-instance-attributes
    """Đại diện một phiên phân tích trong bảng analysis_sessions."""

    id: Optional[int] = None
    project_id: int = 0
    status: str = "pending"
    total_files: int = 0
    total_loc: int = 0
    total_issues: int = 0
    maintainability_index: Optional[float] = None # Khả năng bảo trì
    cyclomatic_complexity: Optional[float] = None # Độ phức tạp
    pylint_score: Optional[float] = None          # Điểm chất lượng mã
    security_issues_count: int = 0                # Số lỗ hổng bảo mật
    total_score: Optional[float] = None
    grade: Optional[str] = None
    summary: Optional[str] = None
    started_at: Optional[Any] = None
    completed_at: Optional[Any] = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "AnalysisSession":
        """Khởi tạo đối tượng AnalysisSession từ bản ghi dict CSDL."""
        return cls(
            id=data.get("id"),
            project_id=int(data.get("project_id") or 0),
            status=str(data.get("status") or "pending"),
            total_files=int(data.get("total_files") or 0),
            total_loc=int(data.get("total_loc") or 0),
            total_issues=int(data.get("total_issues") or 0),
            maintainability_index=data.get("maintainability_index"),
            cyclomatic_complexity=data.get("cyclomatic_complexity"),
            pylint_score=data.get("pylint_score"),
            security_issues_count=int(data.get("security_issues_count") or 0),
            total_score=data.get("total_score"),
            grade=data.get("grade"),
            summary=data.get("summary"),
            started_at=data.get("started_at"),
            completed_at=data.get("completed_at"),
        )
