"""Module phân tích chất lượng và bảo mật mã nguồn."""

from .aggregator import tong_hop_ket_qua_phan_tich
from .scanners.dependency_audit import kiem_tra_lo_hong_thu_vien
from .scanners.malware_ast import phan_tich_ma_doc, trich_xuat_doan_ma
from .scanners.project_health import phan_tich_suc_khoe_du_an
from .scanners.security_bandit import quet_bao_mat_bandit
from .scoring import (
    xay_dung_diem_6_tieu_chi,
    tinh_diem_tong_ket,
    tinh_diem_bao_mat,
    xep_loai_diem,
)
from .source_loader import (
    don_dep_thu_muc_tam,
    tai_kho_git,
    giai_nen_zip_an_toan,
    chuan_bi_ma_nguon,
)

__all__ = [
    "quet_bao_mat_bandit",
    "phan_tich_ma_doc",
    "trich_xuat_doan_ma",
    "kiem_tra_lo_hong_thu_vien",
    "phan_tich_suc_khoe_du_an",
    "tong_hop_ket_qua_phan_tich",
    "tinh_diem_bao_mat",
    "tinh_diem_tong_ket",
    "xep_loai_diem",
    "xay_dung_diem_6_tieu_chi",
    "giai_nen_zip_an_toan",
    "tai_kho_git",
    "chuan_bi_ma_nguon",
    "don_dep_thu_muc_tam",
]
