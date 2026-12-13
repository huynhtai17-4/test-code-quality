"""Tiện ích tính toán điểm số, xếp loại và ánh xạ mã màu chất lượng mã nguồn."""

from __future__ import annotations

from typing import Any

_GRADE_A = "#1E7A4C"
_GRADE_B = "#4C8A2E"
_GRADE_C = "#B38A00"
_GRADE_D = "#D9622B"
_GRADE_F = "#B42318"


def lay_mau_theo_diem(score: float) -> str:
    """Trả về mã màu chuẩn theo thang điểm (A-F)."""
    if score >= 90.0:
        return _GRADE_A
    if score >= 75.0:
        return _GRADE_B
    if score >= 60.0:
        return _GRADE_C
    if score >= 40.0:
        return _GRADE_D
    return _GRADE_F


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
        q_vals = [
            float(crit_scores[k])
            for k in ("complexity", "pylint", "health")
            if k in crit_scores
        ]
        q_score = (sum(q_vals) / len(q_vals)) if q_vals else fallback
    else:
        q_score = float(raw_q)

    if raw_s is None:
        s_vals = [
            float(crit_scores[k])
            for k in ("security", "dependency", "malware")
            if k in crit_scores
        ]
        s_score = (sum(s_vals) / len(s_vals)) if s_vals else fallback
    else:
        s_score = float(raw_s)

    return q_score, s_score
