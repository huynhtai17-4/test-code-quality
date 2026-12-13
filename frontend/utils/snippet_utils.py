"""Tiện ích chuẩn hóa trích đoạn mã nguồn (code snippet) có đánh số dòng."""

from __future__ import annotations

import re
from typing import Any


def prepare_snippet_lines(snippet_raw: Any, target_line: int) -> list[tuple[int, str]]:
    """
    Chuẩn hóa code snippet thành danh sách các cặp (số dòng, nội dung hiển thị).

    Hỗ trợ đầu vào dạng chuỗi nhiều dòng, danh sách cặp (line_no, code),
    danh sách chuỗi có sẵn tiền tố `42 | code`, hoặc dict chứa khóa `"lines"`.
    """
    if isinstance(snippet_raw, str):
        raw_lines: list[Any] = snippet_raw.splitlines()
    elif isinstance(snippet_raw, (list, tuple)):
        raw_lines = list(snippet_raw)
    elif isinstance(snippet_raw, dict):
        lines_val = snippet_raw.get("lines", [])
        raw_lines = lines_val.splitlines() if isinstance(lines_val, str) else list(lines_val)
    else:
        raw_lines = []

    result: list[tuple[int, str]] = []
    start_line = max(1, target_line - 3) if target_line > 0 else 1

    for idx, item in enumerate(raw_lines):
        if isinstance(item, (list, tuple)) and len(item) == 2:
            try:
                line_no = int(item[0])
                text = str(item[1])
                result.append((line_no, f"{line_no} | {text}"))
                continue
            except (ValueError, TypeError):
                pass
        line_str = str(item)
        match = re.match(r"^\s*(\d+)\s*[|:]\s*(.*)$", line_str)
        if match:
            line_no = int(match.group(1))
            content = match.group(2)
            result.append((line_no, f"{line_no} | {content}"))
        else:
            line_no = start_line + idx
            result.append((line_no, f"{line_no} | {line_str}"))
    return result
