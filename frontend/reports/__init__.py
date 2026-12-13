"""Package tạo báo cáo kiểm định mã nguồn."""

from frontend.reports.report_generator import tao_noi_dung_bao_cao_html
from frontend.utils.score_utils import (
    tinh_hai_diem_thanh_phan,
    xep_loai_theo_diem,
    lay_mau_theo_diem,
)

__all__ = [
    "tao_noi_dung_bao_cao_html",
    "tinh_hai_diem_thanh_phan",
    "xep_loai_theo_diem",
    "lay_mau_theo_diem",
]
