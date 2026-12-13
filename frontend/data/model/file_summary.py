"""Mô hình dữ liệu thuần (Data Model / DTO) cho thống kê theo từng tệp tin."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional


@dataclass
class FileSummary:  # pylint: disable=too-many-instance-attributes
    """Thống kê số lỗi và chỉ số độ phức tạp của một tệp tin mã nguồn."""

    file: str = ""
    total_issues: int = 0
    critical_count: int = 0
    high_count: int = 0
    medium_count: int = 0
    low_count: int = 0
    cc: Optional[float] = None
    mi: Optional[float] = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "FileSummary":
        """Khởi tạo đối tượng FileSummary từ dữ liệu JSON/dict của API."""
        return cls(
            file=str(data.get("file") or ""),
            total_issues=int(data.get("total_issues") or 0),
            critical_count=int(data.get("critical_count") or 0),
            high_count=int(data.get("high_count") or 0),
            medium_count=int(data.get("medium_count") or 0),
            low_count=int(data.get("low_count") or 0),
            cc=data.get("cc"),
            mi=data.get("mi"),
        )
