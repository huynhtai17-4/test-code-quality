"""Mô hình dữ liệu thuần (Data Model / DTO) cho cấu hình trọng số tiêu chí."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional


@dataclass
class ScoringConfig:
    """Cấu hình trọng số cho một tiêu chí chấm điểm chất lượng mã nguồn."""

    id: Optional[int] = None
    metric_key: str = ""
    metric_name: str = ""
    weight: float = 0.0
    description: Optional[str] = None
    is_active: bool = True

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ScoringConfig":
        """Khởi tạo đối tượng ScoringConfig từ dữ liệu JSON/dict của API."""
        return cls(
            id=data.get("id"),
            metric_key=str(data.get("metric_key") or ""),
            metric_name=str(data.get("metric_name") or ""),
            weight=float(data.get("weight") or 0.0),
            description=data.get("description"),
            is_active=bool(data.get("is_active", True)),
        )
