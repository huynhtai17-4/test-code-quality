"""Package chứa 8 bộ quét mã nguồn tĩnh và bảo mật đa ngôn ngữ."""

from .dependency_audit import kiem_tra_lo_hong_thu_vien
from .lint_flake8 import kiem_tra_chuan_flake8
from .lint_pylint import kiem_tra_chuan_pylint
from .malware_ast import phan_tich_ma_doc, trich_xuat_doan_ma
from .metrics_radon import phan_tich_chi_so_thu_muc
from .multi_lang_scanner import phan_tich_da_ngon_ngu
from .project_health import phan_tich_suc_khoe_du_an
from .security_bandit import quet_bao_mat_bandit

__all__ = [
    "quet_bao_mat_bandit",
    "phan_tich_chi_so_thu_muc",
    "kiem_tra_chuan_flake8",
    "phan_tich_ma_doc",
    "phan_tich_da_ngon_ngu",
    "phan_tich_suc_khoe_du_an",
    "kiem_tra_chuan_pylint",
    "kiem_tra_lo_hong_thu_vien",
    "trich_xuat_doan_ma",
]
