"""Module phân tích mã nguồn đa ngôn ngữ (chỉ số CC/MI, phong cách và bảo mật tĩnh)."""

from __future__ import annotations

import math
import os
import re
from pathlib import Path
from typing import Any

from backend.analyzer.scanners.malware_utils import trich_xuat_doan_ma
from backend.analyzer.scanners.multi_lang_rules import (
    DEBUG_PATTERN,
    IGNORED_DIRS,
    LANGUAGE_MAP,
    SECURITY_RULES,
    kiem_tra_dong_dai_hop_le,
    la_dong_comment_hoac_trong,
    la_gia_tri_secret_gia,
)

_RE_BLOCK_COMMENT = re.compile(r"/\*[\s\S]*?\*/|<!--[\s\S]*?-->")
_RE_LINE_COMMENT = re.compile(r"(?:^|(?<=\s))(?://|#)[^\n]*", re.MULTILINE)
_RE_STRING_LITERAL = re.compile(r"\"(?:\\.|[^\"\\\n])*\"|'(?:\\.|[^'\\\n])*'|`(?:\\.|[^`\\\n])*`")
_RE_CC_TOKENS = re.compile(r"\b(?:else\s+if|if|for|while|case|catch)\b|&&|\|\|")
_RE_TERNARY = re.compile(r"\s\?\s+[^:\n]{1,80}:(?!:)")
_RE_FUNC_HEADER = re.compile(
    r"^\s*(?:(?:export|public|private|protected|internal|override|suspend|async|static)\s+)*"
    r"(?:(?:fun|function|def|func)\b"
    r"|(?!if\b|for\b|while\b|switch\b|catch\b|when\b)[A-Za-z_][A-Za-z0-9_]*\s*\([^)]*\)\s*(?:\{|=>))"
)

_NGON_NGU_KHONG_TERNARY = frozenset({"SQL", "CSS", "SCSS", "HTML"})
_TRONG_SO_PHAT_STYLE = {"Critical": 12.0, "High": 8.0, "Medium": 4.0, "Low": 1.5}
_MAX_LONG_LINE_PER_FILE = 3
_MAX_DEBUG_PER_FILE = 3


def _ket_qua_rong(status: str = "ok", message: str = "") -> dict[str, Any]:
    """Tạo cấu trúc kết quả mặc định khi không có tệp đa ngôn ngữ hoặc có lỗi đường dẫn."""
    ket_qua: dict[str, Any] = {
        "status": status,
        "languages": {},
        "total_files": 0,
        "total_loc": 0,
        "avg_maintainability": 100.0,
        "avg_complexity": 1.0,
        "style_score": 100.0,
        "files": [],
        "style_issues": [],
        "security_issues": [],
        "issues": [],
    }
    if message:
        ket_qua["message"] = message
    return ket_qua


_MINIFIED_SUFFIXES = (".min.js", ".min.css", ".min.mjs", ".bundle.js", ".chunk.js")


def _la_tep_minified(ten_tep: str) -> bool:
    """Kiểm tra nhanh tệp đã được nén/gộp (minified/bundled) để tránh nhiễu."""
    return ten_tep.lower().endswith(_MINIFIED_SUFFIXES)


def _tim_cac_tep_da_ngon_ngu(muc_tieu: Path) -> list[Path]:
    """Tìm tất cả tệp mã nguồn không phải Python được hỗ trợ trong mục tiêu."""
    if muc_tieu.is_file():
        if _la_tep_minified(muc_tieu.name):
            return []
        return [muc_tieu] if muc_tieu.suffix.lower() in LANGUAGE_MAP else []

    ds_tep: list[Path] = []
    for thu_muc_goc, cac_thu_muc, cac_tep in os.walk(muc_tieu):
        cac_thu_muc[:] = sorted(
            thu_muc for thu_muc in cac_thu_muc if thu_muc not in IGNORED_DIRS
        )
        for ten_tep in sorted(cac_tep):
            if _la_tep_minified(ten_tep):
                continue
            duong_dan = Path(thu_muc_goc) / ten_tep
            if duong_dan.suffix.lower() in LANGUAGE_MAP:
                ds_tep.append(duong_dan)
    return ds_tep


def _uoc_luong_do_phuc_tap_cc(ma_nguon: str, ngon_ngu: str) -> int:
    """Ước lượng Cyclomatic Complexity dựa trên nhánh điều khiển và toán tử logic."""
    ma_sach = _RE_BLOCK_COMMENT.sub(" ", ma_nguon)
    ma_sach = _RE_STRING_LITERAL.sub('""', ma_sach)
    ma_sach = _RE_LINE_COMMENT.sub(" ", ma_sach)

    so_nhanh = len(_RE_CC_TOKENS.findall(ma_sach))
    if ngon_ngu not in _NGON_NGU_KHONG_TERNARY:
        so_nhanh += len(_RE_TERNARY.findall(ma_sach))
    return 1 + so_nhanh


def _tinh_chi_so_bao_tri_mi(loc: int, cc: int) -> float:
    """Tính chỉ số bảo trì Maintainability Index (0..100) cho tệp đa ngôn ngữ."""
    if loc <= 0:
        return 100.0
    the_tich_uoc_luong = max(1.0, float(loc) * 5.0)
    diem_tho = (
        171.0
        - 5.2 * math.log(the_tich_uoc_luong)
        - 0.23 * float(cc)
        - 16.2 * math.log(float(loc))
    ) * (100.0 / 171.0)
    return round(max(0.0, min(100.0, diem_tho)), 2)


def _tao_issue(
    duong_dan_tep: Path,
    tep_tuong_doi: str,
    so_dong: int,
    muc_do: str,
    category: str,
    rule_code: str,
    thong_bao: str,
    remediation: str,
) -> dict[str, Any]:
    """Tạo bản ghi issue chuẩn cho bộ quét đa ngôn ngữ."""
    doan_ma = trich_xuat_doan_ma(duong_dan_tep, so_dong) if so_dong > 0 else ""
    return {
        "tool": "multi_lang",
        "category": category,
        "file": tep_tuong_doi,
        "line": so_dong,
        "severity": muc_do,
        "test_id": rule_code,
        "rule_code": rule_code,
        "message": thong_bao,
        "remediation": remediation,
        "code_snippet": doan_ma,
    }


def _tim_dong_phuc_tap_tieu_bieu(cac_dong: list[str]) -> int:
    """Tìm dòng hàm hoặc câu lệnh rẽ nhánh tiêu biểu thay vì trỏ vào dòng import/package đầu tệp."""
    dong_nhanh_dau = 0
    for chi_so, dong in enumerate(cac_dong, start=1):
        if la_dong_comment_hoac_trong(dong):
            continue
        sach = dong.strip()
        if sach.startswith(("import ", "package ", "from ", "using ", "#include")):
            continue
        if _RE_CC_TOKENS.search(dong):
            if dong_nhanh_dau == 0:
                dong_nhanh_dau = chi_so
            for lui in range(chi_so, max(0, chi_so - 8), -1):
                if _RE_FUNC_HEADER.search(cac_dong[lui - 1]):
                    return lui
            return dong_nhanh_dau
    return dong_nhanh_dau or 1


def _quet_loi_style_va_do_phuc_tap(
    duong_dan_tep: Path,
    tep_tuong_doi: str,
    cac_dong: list[str],
    loc: int,
    cc: int,
) -> list[dict[str, Any]]:
    """Phát hiện các vấn đề độ phức tạp cao và phong cách lập trình trong một tệp."""
    ket_qua: list[dict[str, Any]] = []

    if cc >= 35:
        muc_do_cc = "High" if cc >= 60 else "Medium"
        dong_cc = _tim_dong_phuc_tap_tieu_bieu(cac_dong)
        ket_qua.append(
            _tao_issue(
                duong_dan_tep,
                tep_tuong_doi,
                dong_cc,
                muc_do_cc,
                "complexity",
                "ML_CC_HIGH",
                f"Tệp '{tep_tuong_doi}' có tổng độ phức tạp điều khiển cao (CC ước lượng = {cc}).",
                "Chia nhỏ các hàm xử lý dài, giảm lồng nhánh if/else và tách helper đơn nhiệm.",
            )
        )

    if loc > 400:
        muc_do_file = "Medium" if loc > 600 else "Low"
        ket_qua.append(
            _tao_issue(
                duong_dan_tep,
                tep_tuong_doi,
                1,
                muc_do_file,
                "code_style",
                "ML_STYLE_LONG_FILE",
                f"Tệp '{tep_tuong_doi}' quá dài ({loc} dòng mã không trống > 400).",
                "Tách module theo trách nhiệm riêng biệt để dễ đọc, kiểm thử và bảo trì.",
            )
        )

    dem_dong_dai = 0
    dem_debug = 0
    for chi_so, dong in enumerate(cac_dong, start=1):
        if dem_dong_dai < _MAX_LONG_LINE_PER_FILE and kiem_tra_dong_dai_hop_le(dong):
            dem_dong_dai += 1
            ket_qua.append(
                _tao_issue(
                    duong_dan_tep,
                    tep_tuong_doi,
                    chi_so,
                    "Low",
                    "code_style",
                    "ML_STYLE_LONG_LINE",
                    f"Dòng mã dài {len(dong)} ký tự (vượt ngưỡng khuyến nghị 120 ký tự).",
                    "Ngắt dòng hoặc tách biểu thức phức tạp thành biến trung gian cho dễ đọc.",
                )
            )

        if dem_debug < _MAX_DEBUG_PER_FILE and not la_dong_comment_hoac_trong(dong):
            if DEBUG_PATTERN.search(dong):
                dem_debug += 1
                ket_qua.append(
                    _tao_issue(
                        duong_dan_tep,
                        tep_tuong_doi,
                        chi_so,
                        "Low",
                        "code_style",
                        "ML_STYLE_DEBUG",
                        "Phát hiện câu lệnh debug (console.log / debugger / var_dump / alert) còn sót lại.",
                        "Xóa bỏ lệnh debug trước khi đưa mã nguồn lên môi trường production.",
                    )
                )

    return ket_qua


def _quet_loi_bao_mat_tep(
    duong_dan_tep: Path,
    tep_tuong_doi: str,
    ngon_ngu: str,
    cac_dong: list[str],
) -> list[dict[str, Any]]:
    """Áp dụng tập luật bảo mật đa ngôn ngữ cho từng dòng của tệp."""
    ket_qua: list[dict[str, Any]] = []
    dem_theo_luat: dict[str, int] = {}

    for chi_so, dong in enumerate(cac_dong, start=1):
        if la_dong_comment_hoac_trong(dong) or len(dong) > 2000:
            continue
        for luat in SECURITY_RULES:
            if luat.languages is not None and ngon_ngu not in luat.languages:
                continue
            if dem_theo_luat.get(luat.rule_code, 0) >= luat.max_per_file:
                continue
            if not luat.pattern.search(dong):
                continue
            if luat.rule_code == "ML_SEC_SECRET" and la_gia_tri_secret_gia(dong):
                continue

            dem_theo_luat[luat.rule_code] = dem_theo_luat.get(luat.rule_code, 0) + 1
            ket_qua.append(
                _tao_issue(
                    duong_dan_tep,
                    tep_tuong_doi,
                    chi_so,
                    luat.severity,
                    "security",
                    luat.rule_code,
                    luat.message,
                    luat.remediation,
                )
            )
    return ket_qua


def _tinh_diem_style(style_issues: list[dict[str, Any]], total_files: int) -> float:
    """Tính điểm quy chuẩn mã nguồn (0..100) cho các tệp đa ngôn ngữ."""
    if total_files <= 0 or not style_issues:
        return 100.0
    tong_phat = sum(
        _TRONG_SO_PHAT_STYLE.get(str(loi.get("severity", "Low")), 1.5)
        for loi in style_issues
    )
    phat_trung_binh = tong_phat / float(total_files)
    return round(max(0.0, min(100.0, 100.0 - phat_trung_binh * 2.5)), 2)


def _phan_tich_mot_tep_da_ngon_ngu(
    duong_dan_tep: Path,
    thu_muc_goc: Path,
) -> tuple[dict[str, Any], list[dict[str, Any]], list[dict[str, Any]]]:
    """Đo chỉ số và quét lỗi style/security cho một tệp đa ngôn ngữ."""
    if duong_dan_tep == thu_muc_goc:
        tep_tuong_doi = duong_dan_tep.name
    else:
        tep_tuong_doi = str(duong_dan_tep.relative_to(thu_muc_goc)).replace("\\", "/")

    ngon_ngu = LANGUAGE_MAP[duong_dan_tep.suffix.lower()]
    try:
        ma_nguon = duong_dan_tep.read_text(encoding="utf-8", errors="replace")
    except OSError:
        thong_tin = {
            "file": tep_tuong_doi,
            "language": ngon_ngu,
            "loc": 0,
            "cc": 1.0,
            "complexity": 1.0,
            "mi": 100.0,
            "maintainability_index": 100.0,
        }
        return thong_tin, [], []

    cac_dong = ma_nguon.splitlines()
    loc = sum(1 for dong in cac_dong if dong.strip())
    cc = _uoc_luong_do_phuc_tap_cc(ma_nguon, ngon_ngu)
    mi = _tinh_chi_so_bao_tri_mi(loc, cc)

    thong_tin_tep = {
        "file": tep_tuong_doi,
        "language": ngon_ngu,
        "loc": loc,
        "cc": float(cc),
        "complexity": float(cc),
        "mi": mi,
        "maintainability_index": mi,
    }
    loi_style = _quet_loi_style_va_do_phuc_tap(duong_dan_tep, tep_tuong_doi, cac_dong, loc, cc)
    loi_bao_mat = _quet_loi_bao_mat_tep(duong_dan_tep, tep_tuong_doi, ngon_ngu, cac_dong)
    return thong_tin_tep, loi_style, loi_bao_mat


def phan_tich_da_ngon_ngu(target_path: str | Path) -> dict[str, Any]:
    """Phân tích tĩnh cho các ngôn ngữ ngoài Python (JS/TS, Web, PHP, Java, C/C++, Go...).

    Args:
        target_path: Đường dẫn thư mục dự án hoặc tệp nguồn cần phân tích.

    Returns:
        dict chuẩn hóa chứa thống kê ngôn ngữ, chỉ số MI/CC/style và danh sách vấn đề.
    """
    muc_tieu = Path(target_path).resolve()
    if not muc_tieu.exists():
        return _ket_qua_rong(status="error", message=f"Đường dẫn không tồn tại: {target_path}")

    cac_tep = _tim_cac_tep_da_ngon_ngu(muc_tieu)
    if not cac_tep:
        return _ket_qua_rong()

    thu_muc_goc = muc_tieu if muc_tieu.is_dir() else muc_tieu.parent
    ds_tep: list[dict[str, Any]] = []
    ngon_ngu_map: dict[str, int] = {}
    loi_style: list[dict[str, Any]] = []
    loi_bao_mat: list[dict[str, Any]] = []

    for tep in cac_tep:
        thong_tin, style_tep, bao_mat_tep = _phan_tich_mot_tep_da_ngon_ngu(tep, thu_muc_goc)
        ds_tep.append(thong_tin)
        ngon_ngu = thong_tin["language"]
        ngon_ngu_map[ngon_ngu] = ngon_ngu_map.get(ngon_ngu, 0) + 1
        loi_style.extend(style_tep)
        loi_bao_mat.extend(bao_mat_tep)

    tong_tep = len(ds_tep)
    return {
        "status": "ok",
        "languages": ngon_ngu_map,
        "total_files": tong_tep,
        "total_loc": sum(int(tep["loc"]) for tep in ds_tep),
        "avg_maintainability": round(sum(float(tep["mi"]) for tep in ds_tep) / tong_tep, 2),
        "avg_complexity": round(sum(float(tep["cc"]) for tep in ds_tep) / tong_tep, 2),
        "style_score": _tinh_diem_style(loi_style, tong_tep),
        "files": ds_tep,
        "style_issues": loi_style,
        "security_issues": loi_bao_mat,
        "issues": loi_bao_mat + loi_style,
    }


__all__ = ["phan_tich_da_ngon_ngu"]
