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
    url = "https://chat.deepseek.com/api/v0/chat_session/create"
    headers = tao_headers_http(cfg)
    cookies = lay_cookies_http(cfg)

    res = await client.post(
        url,
        json={"character_id": None},
        headers=headers,
        cookies=cookies,
    )
    res.raise_for_status()
    data = res.json()

    biz = data.get("data", {}).get("biz_data", {})
    session_id = biz.get("id") or biz.get("chat_session", {}).get("id")
    if not session_id:
        raise RuntimeError(f"Không thể tạo phiên chat mới: {data}")

    log.info("Đã tạo phiên chat mới: %s", session_id)
    cfg["chat_session_id"] = session_id
    luu_cau_hinh_deepseek(cfg)
    return str(session_id)


async def lay_hoac_tao_phien_chat(
    client: httpx.AsyncClient,
    cfg: dict[str, Any],
    force_new: bool = False,
) -> str:
    """Lấy phiên chat hiện tại hoặc tạo phiên mới nếu chưa có / force_new=True."""
    if not force_new and cfg.get("chat_session_id"):
        return str(cfg["chat_session_id"])
    return await tao_phien_chat_moi(client, cfg)
