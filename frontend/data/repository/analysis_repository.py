"""Repository quản lý nghiệp vụ chạy phân tích, trích xuất lỗi và xuất báo cáo."""

from __future__ import annotations

import logging
from typing import Any

from frontend.data.api import api_service

logger = logging.getLogger(__name__)


class AnalysisRepository:
    """Bọc các lời gọi API phân tích mã nguồn và thao tác lưu tệp báo cáo HTML."""

    def chay_phan_tich_ma_nguon(
        self,
        project_id: int,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Khởi động phiên phân tích chất lượng mã nguồn cho dự án."""
        return api_service.chay_phan_tich_ma_nguon(project_id=project_id, timeout=timeout)

    def lay_danh_sach_loi(
        self,
        session_id: int,
        status: str | None = None,
        severity: str | None = None,
        tool: str | None = None,
    ) -> dict[str, Any]:
        """Lấy danh sách lỗi phát hiện được trong một phiên phân tích."""
        return api_service.lay_danh_sach_loi(
            session_id=session_id,
            status=status,
            severity=severity,
            tool=tool,
        )

    def luu_tep_bao_cao_html(self, file_path: str, html_content: str) -> None:
        """Ghi nội dung báo cáo HTML xuống đường dẫn tệp tin chỉ định."""
        with open(file_path, "w", encoding="utf-8") as report_file:
            report_file.write(html_content)

    @staticmethod
    def gom_loi_nghiem_trong_va_cao(
        session_id: int | None,
        data: dict[str, Any],
    ) -> list[dict[str, Any]]:
        """Lọc và trả về danh sách lỗi mức Critical và High từ dữ liệu hoặc API."""
        raw_issues = data.get("issues")
        if not raw_issues and session_id:
            try:
                res = api_service.lay_danh_sach_loi(int(session_id))
                if isinstance(res, dict) and res.get("status") == "ok":
                    raw_issues = res.get("data", [])
            except Exception as exc:  # pylint: disable=broad-exception-caught
                logger.debug("Không thể lấy danh sách issues từ API: %s", exc)

        crit_high: list[dict[str, Any]] = []
        if isinstance(raw_issues, list):
            for item in raw_issues:
                sev = str(item.get("severity") or "").capitalize()
                if sev in ("Critical", "High"):
                    crit_high.append(item)
        return crit_high
