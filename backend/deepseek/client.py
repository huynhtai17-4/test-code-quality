"""Client gọi DeepSeek Web Chat Completion và đọc phản hồi qua luồng SSE."""

from __future__ import annotations

import asyncio
import json
import logging
from typing import Any

import httpx

try:
    from .config import lay_cookies_http, tao_headers_http
    from .pow_solver import giai_ma_xac_thuc_pow
    from .session import lay_hoac_tao_phien_chat
except ImportError:
    from config import lay_cookies_http, tao_headers_http  # pylint: disable=import-error
    from pow_solver import giai_ma_xac_thuc_pow  # pylint: disable=import-error
    from session import lay_hoac_tao_phien_chat  # pylint: disable=import-error

log = logging.getLogger("deepseek")
COMPLETION_URL = "https://chat.deepseek.com/api/v0/chat/completion"


def _kiem_tra_server_ban(msg: dict[str, Any]) -> bool:
    """Kiểm tra gói tin JSON trong luồng SSE có báo máy chủ bận hoặc lỗi giới hạn không."""
    code = msg.get("code")
    if isinstance(code, int) and code != 0:
        err_text = f"{msg.get('msg', '')} {msg.get('message', '')}".lower()
        if "busy" in err_text or code in (429, 503):
            return True
    error_val = msg.get("error")
    if error_val and "busy" in str(error_val).lower():
        return True
    return False


def _tach_chuoi_phan_hoi_sse(
    msg: dict[str, Any],
    is_in_response: bool,
) -> tuple[bool, list[str], bool]:
    """Bóc tách nội dung văn bản từ một chunk JSON SSE và phát hiện trạng thái bận."""
    if _kiem_tra_server_ban(msg):
        return is_in_response, [], True

    parts: list[str] = []
    value = msg.get("v")

    if isinstance(value, dict) and "response" in value:
        fragments = value["response"].get("fragments", [])
        for fragment in fragments:
            if isinstance(fragment, dict) and fragment.get("type") == "RESPONSE":
                is_in_response = True
                if fragment.get("content"):
                    parts.append(str(fragment["content"]))
        return is_in_response, parts, False

    if msg.get("p") == "response/fragments" and isinstance(value, list):
        for fragment in value:
            if isinstance(fragment, dict) and fragment.get("type") == "RESPONSE":
                is_in_response = True
                if fragment.get("content"):
                    parts.append(str(fragment["content"]))
        return is_in_response, parts, False

    if is_in_response and isinstance(value, str):
        if msg.get("o") != "SET" and msg.get("p") != "response/status":
            parts.append(value)

    return is_in_response, parts, False


async def _doc_luong_sse(resp: httpx.Response) -> tuple[str, bool]:
    """Đọc luồng SSE theo từng dòng và trả về (nội_dung_phản_hồi, máy_chủ_bận)."""
    full_response: list[str] = []
    is_in_response = False

    async for line in resp.aiter_lines():
        if not line.startswith("data:"):
            if not full_response and "busy" in line.lower():
                return "", True
            continue

        data_str = line[5:].strip()
        if data_str == "[DONE]":
            break

        try:
            msg = json.loads(data_str)
        except json.JSONDecodeError:
            if not full_response and "busy" in data_str.lower():
                return "", True
            continue

        if not isinstance(msg, dict):
            continue

        is_in_response, parts, is_busy = _tach_chuoi_phan_hoi_sse(msg, is_in_response)
        if is_busy:
            return "", True
        if parts:
            full_response.extend(parts)

    return "".join(full_response).strip(), False


async def _thu_lai_voi_phien_moi(
    client: httpx.AsyncClient,
    cfg: dict[str, Any],
    wait_seconds: float,
    reason: str,
) -> str:
    """Ghi log cảnh báo, chờ backoff và tạo phiên hội thoại mới trước khi thử lại."""
    log.warning("%s – thử lại sau %.1fs...", reason, wait_seconds)
    await asyncio.sleep(wait_seconds)
    return await lay_hoac_tao_phien_chat(client, cfg, force_new=True)


async def gui_tin_nhan_deepseek(
    client: httpx.AsyncClient,
    cfg: dict[str, Any],
    prompt: str,
    thinking_enabled: bool = True,
    force_new_session: bool = False,
    max_retries: int = 3,
) -> str:
    """Gửi câu hỏi tới DeepSeek Web và đọc câu trả lời trực tiếp từ luồng SSE."""
    session_id = await lay_hoac_tao_phien_chat(client, cfg, force_new=force_new_session)

    for attempt in range(max_retries):
        try:
            pow_token = await giai_ma_xac_thuc_pow(client, cfg)
            payload = {
                "chat_session_id": session_id,
                "parent_message_id": None,
                "prompt": prompt,
                "ref_file_ids": [],
                "thinking_enabled": thinking_enabled,
                "search_enabled": False,
            }

            async with client.stream(
                "POST",
                COMPLETION_URL,
                json=payload,
                headers=tao_headers_http(cfg, pow_token),
                cookies=lay_cookies_http(cfg),
                timeout=120.0,
            ) as resp:
                if resp.status_code in (429, 503):
                    session_id = await _thu_lai_voi_phien_moi(
                        client,
                        cfg,
                        float(2 ** attempt + 1),
                        f"DeepSeek bị giới hạn / bận (HTTP {resp.status_code})",
                    )
                    continue

                if resp.status_code != 200:
                    err_body = (await resp.aread()).decode("utf-8", errors="ignore")
                    if "busy" in err_body.lower():
                        session_id = await _thu_lai_voi_phien_moi(
                            client,
                            cfg,
                            float(2 ** attempt + 1),
                            f"DeepSeek báo bận (HTTP {resp.status_code})",
                        )
                        continue
                    resp.raise_for_status()

                result_text, is_busy = await _doc_luong_sse(resp)
                if is_busy:
                    session_id = await _thu_lai_voi_phien_moi(
                        client,
                        cfg,
                        float(2 ** attempt + 1),
                        "DeepSeek báo bận trong luồng SSE",
                    )
                    continue

                if result_text:
                    return result_text

                session_id = await _thu_lai_voi_phien_moi(
                    client,
                    cfg,
                    2.0,
                    f"Chưa nhận được phản hồi (lần {attempt + 1}/{max_retries})",
                )

        except httpx.HTTPStatusError as exc:
            if exc.response.status_code in (401, 403):
                log.error(
                    "HTTP error %d: Auth token hoặc cookies đã hết hạn!",
                    exc.response.status_code,
                )
                raise RuntimeError(
                    "Auth token hoặc cookies đã hết hạn! Vui lòng cập nhật config.json"
                ) from exc
            if attempt == max_retries - 1:
                log.error("HTTP error %d: %s", exc.response.status_code, exc)
                raise
            log.warning(
                "Lỗi HTTP %d, đang thử lại lần %d/%d...",
                exc.response.status_code,
                attempt + 2,
                max_retries,
            )
            await asyncio.sleep(2 ** attempt)
        except Exception as exc:  # pylint: disable=broad-exception-caught
            if attempt == max_retries - 1:
                log.error("Lỗi gửi câu hỏi sau %d lần thử: %s", max_retries, exc)
                raise
            log.warning(
                "Gặp gián đoạn mạng (%s), đang kết nối lại (lần %d/%d)...",
                exc,
                attempt + 2,
                max_retries,
            )
            await asyncio.sleep(2 ** attempt)

    raise RuntimeError("Không thể nhận câu trả lời sau số lần thử tối đa.")
