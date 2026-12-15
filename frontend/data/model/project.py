"""Mô hình dữ liệu thuần (Data Model / DTO) cho đối tượng Dự án."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional


@dataclass
class Project:  # pylint: disable=too-many-instance-attributes
    """Đại diện một dự án mã nguồn được đăng ký phân tích."""

    id: Optional[int] = None
    name: str = ""
    path: str = ""
    description: Optional[str] = None
    language: str = "python"
    source_type: str = "local"
    latest_session: Optional[dict[str, Any]] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Project":
        """Khởi tạo đối tượng Project từ dữ liệu JSON/dict của API."""
        phien_moi_nhat = data.get("latest_session")
        return cls(
            id=data.get("id"),
            name=str(data.get("name") or ""),
            path=str(data.get("path") or data.get("source_path") or ""),
            description=data.get("description"),
            language=str(data.get("language") or "python"),
            source_type=str(data.get("source_type") or "local"),
            latest_session=phien_moi_nhat if isinstance(phien_moi_nhat, dict) else None,
            created_at=data.get("created_at"),
            updated_at=data.get("updated_at"),
        )
