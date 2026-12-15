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


def _kiem_tra_server_ban(goi_tin: dict[str, Any]) -> bool:
    """Kiểm tra gói tin JSON trong luồng SSE có báo máy chủ bận hoặc lỗi giới hạn không."""
    ma_trang_thai = goi_tin.get("code")
    if isinstance(ma_trang_thai, int) and ma_trang_thai != 0:
        chuoi_loi = f"{goi_tin.get('msg', '')} {goi_tin.get('message', '')}".lower()
        if "busy" in chuoi_loi or ma_trang_thai in (429, 503):
            return True
    gia_tri_loi = goi_tin.get("error")
    if gia_tri_loi and "busy" in str(gia_tri_loi).lower():
        return True
    return False


def _tach_chuoi_phan_hoi_sse(
    goi_tin: dict[str, Any],
    dang_trong_phan_hoi: bool,
) -> tuple[bool, list[str], bool]:
    """Bóc tách nội dung văn bản từ một chunk JSON SSE và phát hiện trạng thái bận."""
    if _kiem_tra_server_ban(goi_tin):
        return dang_trong_phan_hoi, [], True

    cac_phan: list[str] = []
    gia_tri = goi_tin.get("v")

    if isinstance(gia_tri, dict) and "response" in gia_tri:
        cac_manh = gia_tri["response"].get("fragments", [])
        for manh in cac_manh:
            if isinstance(manh, dict) and manh.get("type") == "RESPONSE":
                dang_trong_phan_hoi = True
                if manh.get("content"):
                    cac_phan.append(str(manh["content"]))
        return dang_trong_phan_hoi, cac_phan, False

    if goi_tin.get("p") == "response/fragments" and isinstance(gia_tri, list):
        for manh in gia_tri:
            if isinstance(manh, dict) and manh.get("type") == "RESPONSE":
                dang_trong_phan_hoi = True
                if manh.get("content"):
                    cac_phan.append(str(manh["content"]))
        return dang_trong_phan_hoi, cac_phan, False

    if dang_trong_phan_hoi and isinstance(gia_tri, str):
        if goi_tin.get("o") != "SET" and goi_tin.get("p") != "response/status":
            cac_phan.append(gia_tri)

    return dang_trong_phan_hoi, cac_phan, False


async def _doc_luong_sse(phan_hoi: httpx.Response) -> tuple[str, bool]:
    """Đọc luồng SSE theo từng dòng và trả về (nội_dung_phản_hồi, máy_chủ_bận)."""
    phan_hoi_day_du: list[str] = []
    dang_trong_phan_hoi = False

    async for dong in phan_hoi.aiter_lines():
        if not dong.startswith("data:"):
            if not phan_hoi_day_du and "busy" in dong.lower():
                return "", True
            continue

        chuoi_du_lieu = dong[5:].strip()
        if chuoi_du_lieu == "[DONE]":
            break

        try:
            goi_tin = json.loads(chuoi_du_lieu)
        except json.JSONDecodeError:
            if not phan_hoi_day_du and "busy" in chuoi_du_lieu.lower():
                return "", True
            continue

        if not isinstance(goi_tin, dict):
            continue

        dang_trong_phan_hoi, cac_phan, may_chu_ban = _tach_chuoi_phan_hoi_sse(
            goi_tin,
            dang_trong_phan_hoi,
        )
        if may_chu_ban:
            return "", True
        if cac_phan:
            phan_hoi_day_du.extend(cac_phan)

    return "".join(phan_hoi_day_du).strip(), False


async def _thu_lai_voi_phien_moi(
    khach_http: httpx.AsyncClient,
    cau_hinh: dict[str, Any],
    giay_cho: float,
    ly_do: str,
) -> str:
    """Ghi log cảnh báo, chờ backoff và tạo phiên hội thoại mới trước khi thử lại."""
    log.warning("%s – thử lại sau %.1fs...", ly_do, giay_cho)
    await asyncio.sleep(giay_cho)
    return await lay_hoac_tao_phien_chat(khach_http, cau_hinh, force_new=True)


async def gui_tin_nhan_deepseek(
    client: httpx.AsyncClient,
    cfg: dict[str, Any],
    prompt: str,
    thinking_enabled: bool = True,
    force_new_session: bool = False,
    max_retries: int = 3,
) -> str:
    """Gửi câu hỏi tới DeepSeek Web và đọc câu trả lời trực tiếp từ luồng SSE."""
    ma_phien = await lay_hoac_tao_phien_chat(client, cfg, force_new=force_new_session)

    for lan_thu in range(max_retries):
        try:
            ma_xac_thuc_pow = await giai_ma_xac_thuc_pow(client, cfg)
            du_lieu_gui = {
                "chat_session_id": ma_phien,
                "parent_message_id": None,
                "prompt": prompt,
                "ref_file_ids": [],
                "thinking_enabled": thinking_enabled,
                "search_enabled": False,
            }

            async with client.stream(
                "POST",
                COMPLETION_URL,
                json=du_lieu_gui,
                headers=tao_headers_http(cfg, ma_xac_thuc_pow),
                cookies=lay_cookies_http(cfg),
                timeout=120.0,
            ) as phan_hoi:
                if phan_hoi.status_code in (429, 503):
                    ma_phien = await _thu_lai_voi_phien_moi(
                        client,
                        cfg,
                        float(2 ** lan_thu + 1),
                        f"DeepSeek bị giới hạn / bận (HTTP {phan_hoi.status_code})",
                    )
                    continue

                if phan_hoi.status_code != 200:
                    noi_dung_loi = (await phan_hoi.aread()).decode("utf-8", errors="ignore")
                    if "busy" in noi_dung_loi.lower():
                        ma_phien = await _thu_lai_voi_phien_moi(
                            client,
                            cfg,
                            float(2 ** lan_thu + 1),
                            f"DeepSeek báo bận (HTTP {phan_hoi.status_code})",
                        )
                        continue
                    phan_hoi.raise_for_status()

                noi_dung_ket_qua, may_chu_ban = await _doc_luong_sse(phan_hoi)
                if may_chu_ban:
                    ma_phien = await _thu_lai_voi_phien_moi(
                        client,
                        cfg,
                        float(2 ** lan_thu + 1),
                        "DeepSeek báo bận trong luồng SSE",
                    )
                    continue

                if noi_dung_ket_qua:
                    return noi_dung_ket_qua

                ma_phien = await _thu_lai_voi_phien_moi(
                    client,
                    cfg,
                    2.0,
                    f"Chưa nhận được phản hồi (lần {lan_thu + 1}/{max_retries})",
                )

        except httpx.HTTPStatusError as loi:
            if loi.response.status_code in (401, 403):
                log.error(
                    "HTTP error %d: Auth token hoặc cookies đã hết hạn!",
                    loi.response.status_code,
                )
                raise RuntimeError(
                    "Auth token hoặc cookies đã hết hạn! Vui lòng cập nhật config.json"
                ) from loi
            if lan_thu == max_retries - 1:
                log.error("HTTP error %d: %s", loi.response.status_code, loi)
                raise
            log.warning(
                "Lỗi HTTP %d, đang thử lại lần %d/%d...",
                loi.response.status_code,
                lan_thu + 2,
                max_retries,
            )
            await asyncio.sleep(2 ** lan_thu)
        except Exception as loi:  # pylint: disable=broad-exception-caught
            if lan_thu == max_retries - 1:
                log.error("Lỗi gửi câu hỏi sau %d lần thử: %s", max_retries, loi)
                raise
            log.warning(
                "Gặp gián đoạn mạng (%s), đang kết nối lại (lần %d/%d)...",
                loi,
                lan_thu + 2,
                max_retries,
            )
            await asyncio.sleep(2 ** lan_thu)

    raise RuntimeError("Không thể nhận câu trả lời sau số lần thử tối đa.")
