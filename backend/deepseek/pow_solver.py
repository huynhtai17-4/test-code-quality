"""Giải bài toán Proof-of-Work (DeepSeekHashV1) để lấy token xác thực yêu cầu."""

from __future__ import annotations

import base64
import json
import logging
from typing import Any

import httpx
from deepseek_pow.models.challenge import Challenge
from deepseek_pow.solvers.deepseek_hash_v1_solver import DeepSeekHashV1Solver

try:
    from .config import lay_cookies_http, tao_headers_http
except ImportError:
    from config import lay_cookies_http, tao_headers_http  # pylint: disable=import-error

log = logging.getLogger("deepseek")
solver = DeepSeekHashV1Solver()


async def giai_ma_xac_thuc_pow(
    client: httpx.AsyncClient,
    cfg: dict[str, Any],
    target_path: str = "/api/v0/chat/completion",
) -> str:
    """Tạo và giải PoW Challenge cho đường dẫn API chỉ định."""
    phan_hoi = await client.post(
        "https://chat.deepseek.com/api/v0/chat/create_pow_challenge",
        json={"target_path": target_path},
        headers=tao_headers_http(cfg),
        cookies=lay_cookies_http(cfg),
    )
    phan_hoi.raise_for_status()
    du_lieu = phan_hoi.json()

    thu_thach_tho = du_lieu.get("data", {}).get("biz_data", {}).get("challenge")
    if not thu_thach_tho:
        raise RuntimeError(f"DeepSeek PoW Error: Không nhận được challenge ({du_lieu})")

    thuat_toan = thu_thach_tho.get("algorithm")
    if thuat_toan != "DeepSeekHashV1":
        raise RuntimeError(f"Thuật toán PoW không hỗ trợ: {thuat_toan}")

    doi_tuong_thu_thach = Challenge(
        algorithm=thuat_toan,
        challenge=thu_thach_tho["challenge"],
        salt=thu_thach_tho["salt"],
        signature=thu_thach_tho["signature"],
        difficulty=thu_thach_tho["difficulty"],
        expire_at=thu_thach_tho["expire_at"],
    )

    du_lieu_pow = {
        "algorithm": thuat_toan,
        "challenge": thu_thach_tho["challenge"],
        "salt": thu_thach_tho["salt"],
        "answer": int(solver.solve(doi_tuong_thu_thach).answer),
        "signature": thu_thach_tho["signature"],
        "target_path": target_path,
    }

    chuoi_json_gon = json.dumps(du_lieu_pow, separators=(",", ":"), ensure_ascii=False)
    return base64.b64encode(chuoi_json_gon.encode("utf-8")).decode("ascii")
