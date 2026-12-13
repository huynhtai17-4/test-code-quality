"""Quản lý cấu hình và header/cookie kết nối cho DeepSeek Web Proxy."""

from __future__ import annotations

import json
import logging
import shutil
from pathlib import Path
from typing import Any

log = logging.getLogger("deepseek")
CONFIG_PATH = Path(__file__).parent / "config.json"
EXAMPLE_PATH = Path(__file__).parent / "config.example.json"


def nap_cau_hinh_deepseek() -> dict[str, Any]:
    """Đọc file cấu hình DeepSeek (tự sao chép từ file mẫu nếu chưa tồn tại)."""
    if not CONFIG_PATH.exists() and EXAMPLE_PATH.exists():
        shutil.copy(EXAMPLE_PATH, CONFIG_PATH)
    if not CONFIG_PATH.exists():
        raise FileNotFoundError(f"Không tìm thấy file cấu hình: {CONFIG_PATH}")
    with open(CONFIG_PATH, "r", encoding="utf-8") as file_obj:
        return json.load(file_obj)


def luu_cau_hinh_deepseek(cfg: dict[str, Any]) -> None:
    """Lưu cấu hình DeepSeek xuống đĩa theo định dạng JSON UTF-8."""
    with open(CONFIG_PATH, "w", encoding="utf-8") as file_obj:
        json.dump(cfg, file_obj, indent=2, ensure_ascii=False)


def cap_nhat_trong_so(new_data: dict[str, Any]) -> dict[str, Any]:
    """Hợp nhất dữ liệu cấu hình mới vào config.json và lưu lại."""
    cfg = nap_cau_hinh_deepseek()
    for key, value in new_data.items():
        if isinstance(value, dict) and isinstance(cfg.get(key), dict):
            cfg[key].update(value)
        else:
            cfg[key] = value
    luu_cau_hinh_deepseek(cfg)
    return cfg


def tao_headers_http(
    cfg: dict[str, Any],
    pow_token: str | None = None,
) -> dict[str, str]:
    """Tạo bộ HTTP headers giả lập trình duyệt gửi tới DeepSeek Web API."""
    device = cfg.get("device", {})
    headers = {
        "authority": "chat.deepseek.com",
        "accept": "*/*",
        "accept-language": "en-US,en;q=0.9,vi;q=0.8",
        "authorization": f"Bearer {cfg.get('auth_token', '')}",
        "content-type": "application/json",
        "origin": "https://chat.deepseek.com",
        "referer": "https://chat.deepseek.com/",
        "sec-ch-ua": '"Google Chrome";v="131", "Chromium";v="131", "Not_A Brand";v="24"',
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": '"Windows"',
        "sec-fetch-dest": "empty",
        "sec-fetch-mode": "cors",
        "sec-fetch-site": "same-origin",
        "user-agent": device.get(
            "user_agent",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        ),
        "x-client-platform": "web",
        "x-client-version": "2.7.0",
        "x-device-id": device.get("x_device_id", ""),
        "x-hif-leim": device.get("x_hif_leim", ""),
    }
    if pow_token:
        headers["x-ds-pow-response"] = pow_token
    return headers


def lay_cookies_http(cfg: dict[str, Any]) -> dict[str, Any]:
    """Trích xuất từ điển cookies xác thực từ cấu hình."""
    return cfg.get("cookies", {})
