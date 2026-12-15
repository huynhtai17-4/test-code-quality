"""Quản lý vòng đời phiên hội thoại (chat session) trên DeepSeek Web."""

from __future__ import annotations

import logging
from typing import Any

import httpx

try:
    from .config import lay_cookies_http, tao_headers_http, luu_cau_hinh_deepseek
except ImportError:
    from config import lay_cookies_http, tao_headers_http, luu_cau_hinh_deepseek  # pylint: disable=import-error

log = logging.getLogger("deepseek")


async def tao_phien_chat_moi(client: httpx.AsyncClient, cfg: dict[str, Any]) -> str:
    """Tạo một phiên trò chuyện mới trên chat.deepseek.com và lưu lại session_id."""
    duong_dan = "https://chat.deepseek.com/api/v0/chat_session/create"
    tieu_de_http = tao_headers_http(cfg)
    cookie_http = lay_cookies_http(cfg)

    phan_hoi = await client.post(
        duong_dan,
        json={"character_id": None},
        headers=tieu_de_http,
        cookies=cookie_http,
    )
    phan_hoi.raise_for_status()
    du_lieu = phan_hoi.json()

    du_lieu_nghiep_vu = du_lieu.get("data", {}).get("biz_data", {})
    ma_phien = du_lieu_nghiep_vu.get("id") or du_lieu_nghiep_vu.get("chat_session", {}).get("id")
    if not ma_phien:
        raise RuntimeError(f"Không thể tạo phiên chat mới: {du_lieu}")

    log.info("Đã tạo phiên chat mới: %s", ma_phien)
    cfg["chat_session_id"] = ma_phien
    luu_cau_hinh_deepseek(cfg)
    return str(ma_phien)


async def lay_hoac_tao_phien_chat(
    client: httpx.AsyncClient,
    cfg: dict[str, Any],
    force_new: bool = False,
) -> str:
    """Lấy phiên chat hiện tại hoặc tạo phiên mới nếu chưa có / force_new=True."""
    if not force_new and cfg.get("chat_session_id"):
        return str(cfg["chat_session_id"])
    return await tao_phien_chat_moi(client, cfg)
