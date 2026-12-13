"""Mô hình dữ liệu thuần (Data Model / DTO) cho một lỗi mã nguồn phát hiện."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional


@dataclass
class Issue:  # pylint: disable=too-many-instance-attributes
    """Đại diện một cảnh báo chất lượng, bảo mật hoặc mã độc từ bộ phân tích."""

    id: Optional[int] = None
    session_id: int = 0
    tool: str = "manual"
    rule_code: Optional[str] = None
    severity: str = "medium"
    category: str = "quality"
    file_path: str = "."
    line_number: Optional[int] = None
    column_number: Optional[int] = None
    message: str = ""
    code_snippet: Optional[str] = None
    remediation: Optional[str] = None
    status: str = "open"
    note: Optional[str] = None
    ai_analysis: Optional[str] = None
    ai_triage: Optional[str] = None
    ai_patch: Optional[str] = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Issue":
        """Khởi tạo đối tượng Issue từ dữ liệu JSON/dict của API."""
        return cls(
            id=data.get("id") or data.get("issue_id"),
            session_id=int(data.get("session_id") or 0),
            tool=str(data.get("tool") or "manual"),
            rule_code=data.get("rule_code") or data.get("test_id"),
            severity=str(data.get("severity") or "medium"),
            category=str(data.get("category") or "quality"),
            file_path=str(data.get("file_path") or data.get("file") or "."),
            line_number=data.get("line_number") if data.get("line_number") is not None else data.get("line"),
            column_number=data.get("column_number"),
            message=str(data.get("message") or ""),
            code_snippet=data.get("code_snippet"),
            remediation=data.get("remediation"),
            status=str(data.get("status") or "open"),
            note=data.get("note"),
            ai_analysis=data.get("ai_analysis"),
            ai_triage=data.get("ai_triage"),
            ai_patch=data.get("ai_patch"),
        )
