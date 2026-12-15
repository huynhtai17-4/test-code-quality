"""Tiện ích tính toán điểm số, xếp loại và ánh xạ mã màu chất lượng mã nguồn."""

from __future__ import annotations

from typing import Any

_MAU_XEP_LOAI_A = "#1E7A4C"
_MAU_XEP_LOAI_B = "#4C8A2E"
_MAU_XEP_LOAI_C = "#B38A00"
_MAU_XEP_LOAI_D = "#D9622B"
_MAU_XEP_LOAI_F = "#B42318"


def lay_mau_theo_diem(score: float) -> str:
    """Trả về mã màu chuẩn theo thang điểm (A-F)."""
    if score >= 90.0:
        return _MAU_XEP_LOAI_A
    if score >= 75.0:
        return _MAU_XEP_LOAI_B
    if score >= 60.0:
        return _MAU_XEP_LOAI_C
    if score >= 40.0:
        return _MAU_XEP_LOAI_D
    return _MAU_XEP_LOAI_F


def xep_loai_theo_diem(score: float) -> str:
    """Xếp loại ký tự A, B, C, D, F theo điểm số."""
    if score >= 90.0:
        return "A"
    if score >= 75.0:
        return "B"
    if score >= 60.0:
        return "C"
    if score >= 40.0:
        return "D"
    return "F"


def tinh_hai_diem_thanh_phan(
    crit_scores: dict[str, float],
    raw_q: Any,
    raw_s: Any,
    fallback: float,
) -> tuple[float, float]:
    """Tính toán hoặc trích xuất fallback cho cặp chỉ số chất lượng và bảo mật."""
    if raw_q is None:
        ds_diem_chat_luong = [
            float(crit_scores[khoa])
            for khoa in ("complexity", "pylint", "health")
            if khoa in crit_scores
        ]
        diem_chat_luong = (
            sum(ds_diem_chat_luong) / len(ds_diem_chat_luong)
            if ds_diem_chat_luong
            else fallback
        )
    else:
        diem_chat_luong = float(raw_q)

    if raw_s is None:
        ds_diem_bao_mat = [
            float(crit_scores[khoa])
            for khoa in ("security", "dependency", "malware")
            if khoa in crit_scores
        ]
        diem_bao_mat = (
            sum(ds_diem_bao_mat) / len(ds_diem_bao_mat)
            if ds_diem_bao_mat
            else fallback
        )
    else:
        diem_bao_mat = float(raw_s)

    return diem_chat_luong, diem_bao_mat
