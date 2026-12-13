"""Mô hình dữ liệu thuần (Data Model / DTO) cho đối tượng Dự án."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional


@dataclass
class Project:  # pylint: disable=too-many-instance-attributes
    """Đại diện một dự án mã nguồn lưu trong bảng projects."""

    id: Optional[int] = None
    name: str = ""
    path: str = ""
    description: Optional[str] = None
    language: str = "python"
    created_at: Optional[Any] = None
    updated_at: Optional[Any] = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Project":
        """Khởi tạo đối tượng Project từ bản ghi dict CSDL."""
        return cls(
            id=data.get("id"),
            name=str(data.get("name") or ""),
            path=str(data.get("path") or data.get("source_path") or ""),
            description=data.get("description"),
            language=str(data.get("language") or "python"),
            created_at=data.get("created_at"),
            updated_at=data.get("updated_at"),
        )
