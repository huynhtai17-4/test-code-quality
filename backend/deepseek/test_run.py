"""Kịch bản kiểm tra nhanh luồng kết nối, giải PoW và nhận phản hồi DeepSeek."""

from __future__ import annotations

import asyncio
import time

import httpx

try:
    from .client import gui_tin_nhan_deepseek
    from .config import nap_cau_hinh_deepseek
except ImportError:
    from client import gui_tin_nhan_deepseek  # pylint: disable=import-error
    from config import nap_cau_hinh_deepseek  # pylint: disable=import-error


async def run_test() -> None:
    """Chạy một câu hỏi mẫu để kiểm thử toàn bộ luồng DeepSeek Client."""
    cfg = nap_cau_hinh_deepseek()
    print("=" * 60)
    print("🧪 BẮT ĐẦU TEST TOÀN DIỆN HỆ THỐNG DEEPSEEK CLIENT")
    print("=" * 60)
    print(f"[*] Token xác thực : {cfg.get('auth_token', '')[:12]}...")
    print(f"[*] Session hiện tại: {cfg.get('chat_session_id', 'Chưa có')}")

    question = (
        "Một tam giác vuông có 2 cạnh góc vuông là 3 và 4. "
        "Hỏi cạnh huyền bằng bao nhiêu? Trả lời thật ngắn gọn."
    )
    print(f'[*] Câu hỏi test    : "{question}"')
    print("[*] Đang gửi tới DeepSeek Web & giải PoW...")

    start_time = time.time()
    async with httpx.AsyncClient() as client:
        answer = await gui_tin_nhan_deepseek(client, cfg, question, thinking_enabled=True)
    elapsed = time.time() - start_time

    print("=" * 60)
    print(f"✅ THÀNH CÔNG! Thời gian phản hồi: {elapsed:.2f}s")
    print("=" * 60)
    print(f"Đáp án: {answer}")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(run_test())
