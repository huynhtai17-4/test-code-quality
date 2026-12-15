"""Mô hình dữ liệu thuần (Data Model / DTO) cho phiên phân tích mã nguồn."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class AnalysisSession:  # pylint: disable=too-many-instance-attributes
    """Đại diện một phiên quét và chấm điểm chất lượng mã nguồn."""

    id: Optional[int] = None
    project_id: int = 0
    status: str = "pending"
    total_files: int = 0
    total_loc: int = 0
    total_issues: int = 0
    maintainability_index: Optional[float] = None
    cyclomatic_complexity: Optional[float] = None
    pylint_score: Optional[float] = None
    security_issues_count: int = 0
    total_score: Optional[float] = None
    grade: Optional[str] = None
    summary: dict[str, Any] = field(default_factory=dict)
    started_at: Optional[str] = None
    completed_at: Optional[str] = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "AnalysisSession":
        """Khởi tạo đối tượng AnalysisSession từ dữ liệu JSON/dict của API."""
        tom_tat_tho = data.get("summary")
        return cls(
            id=data.get("id") or data.get("session_id"),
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
            summary=tom_tat_tho if isinstance(tom_tat_tho, dict) else {},
            started_at=data.get("started_at"),
            completed_at=data.get("completed_at"),
        )
