"""Tiện ích chuẩn hóa trích đoạn mã nguồn (code snippet) có đánh số dòng."""

from __future__ import annotations

import re
from typing import Any


def chuan_bi_cac_dong_ma(snippet_raw: Any, target_line: int) -> list[tuple[int, str]]:
    """
    Chuẩn hóa code snippet thành danh sách các cặp (số dòng, nội dung hiển thị).

    Hỗ trợ đầu vào dạng chuỗi nhiều dòng, danh sách cặp (line_no, code),
    danh sách chuỗi có sẵn tiền tố `42 | code`, hoặc dict chứa khóa `"lines"`.
    """
    if isinstance(snippet_raw, str):
        cac_dong_tho: list[Any] = snippet_raw.splitlines()
    elif isinstance(snippet_raw, (list, tuple)):
        cac_dong_tho = list(snippet_raw)
    elif isinstance(snippet_raw, dict):
        gia_tri_cac_dong = snippet_raw.get("lines", [])
        cac_dong_tho = (
            gia_tri_cac_dong.splitlines()
            if isinstance(gia_tri_cac_dong, str)
            else list(gia_tri_cac_dong)
        )
    else:
        cac_dong_tho = []

    ket_qua: list[tuple[int, str]] = []
    dong_bat_dau = max(1, target_line - 3) if target_line > 0 else 1

    for chi_so, muc in enumerate(cac_dong_tho):
        if isinstance(muc, (list, tuple)) and len(muc) == 2:
            try:
                so_dong = int(muc[0])
                noi_dung = str(muc[1])
                ket_qua.append((so_dong, f"{so_dong} | {noi_dung}"))
                continue
            except (ValueError, TypeError):
                pass
        chuoi_dong = str(muc)
        khop = re.match(r"^\s*(\d+)\s*[|:]\s*(.*)$", chuoi_dong)
        if khop:
            so_dong = int(khop.group(1))
            noi_dung_dong = khop.group(2)
            ket_qua.append((so_dong, f"{so_dong} | {noi_dung_dong}"))
        else:
            so_dong = dong_bat_dau + chi_so
            ket_qua.append((so_dong, f"{so_dong} | {chuoi_dong}"))
    return ket_qua
