"""Handlers package initialization."""

from .analysis_handler import xu_ly_chay_phan_tich
from .config_handler import (
    xu_ly_lay_cau_hinh,
    xu_ly_cap_nhat_cau_hinh_ai,
    xu_ly_cap_nhat_cau_hinh,
)
from .history_handler import xu_ly_xoa_phien_quet, xu_ly_lich_su_quet
from .issue_handler import (
    xu_ly_kiem_tra_ai,
    xu_ly_them_loi,
    xu_ly_xoa_loi,
    xu_ly_giai_thich_loi_ai,
    xu_ly_danh_sach_loi,
    xu_ly_cap_nhat_trang_thai_loi,
)
from .project_handler import (
    xu_ly_tao_du_an,
    xu_ly_xoa_du_an,
    xu_ly_chi_tiet_du_an,
    xu_ly_danh_sach_du_an,
    xu_ly_cap_nhat_du_an,
)

__all__ = [
    # Analysis Handler
    "xu_ly_chay_phan_tich",
    # Project Handlers
    "xu_ly_tao_du_an",
    "xu_ly_danh_sach_du_an",
    "xu_ly_chi_tiet_du_an",
    "xu_ly_cap_nhat_du_an",
    "xu_ly_xoa_du_an",
    # Issue Handlers
    "xu_ly_danh_sach_loi",
    "xu_ly_cap_nhat_trang_thai_loi",
    "xu_ly_xoa_loi",
    "xu_ly_them_loi",
    "xu_ly_giai_thich_loi_ai",
    "xu_ly_kiem_tra_ai",
    # History Handlers
    "xu_ly_lich_su_quet",
    "xu_ly_xoa_phien_quet",
    # Config Handlers
    "xu_ly_lay_cau_hinh",
    "xu_ly_cap_nhat_cau_hinh",
    "xu_ly_cap_nhat_cau_hinh_ai",
]
