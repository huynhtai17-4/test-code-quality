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
    res = await client.post(
        "https://chat.deepseek.com/api/v0/chat/create_pow_challenge",
        json={"target_path": target_path},
        headers=tao_headers_http(cfg),
        cookies=lay_cookies_http(cfg),
    )
    res.raise_for_status()
    data = res.json()

    raw_challenge = data.get("data", {}).get("biz_data", {}).get("challenge")
    if not raw_challenge:
        raise RuntimeError(f"DeepSeek PoW Error: Không nhận được challenge ({data})")

    algorithm = raw_challenge.get("algorithm")
    if algorithm != "DeepSeekHashV1":
        raise RuntimeError(f"Thuật toán PoW không hỗ trợ: {algorithm}")

    challenge_obj = Challenge(
        algorithm=algorithm,
        challenge=raw_challenge["challenge"],
        salt=raw_challenge["salt"],
        signature=raw_challenge["signature"],
        difficulty=raw_challenge["difficulty"],
        expire_at=raw_challenge["expire_at"],
    )

    pow_obj = {
        "algorithm": algorithm,
        "challenge": raw_challenge["challenge"],
        "salt": raw_challenge["salt"],
        "answer": int(solver.solve(challenge_obj).answer),
        "signature": raw_challenge["signature"],
        "target_path": target_path,
    }

    compact_json = json.dumps(pow_obj, separators=(",", ":"), ensure_ascii=False)
    return base64.b64encode(compact_json.encode("utf-8")).decode("ascii")
