"""Công cụ dòng lệnh gửi câu hỏi trực tiếp tới DeepSeek Web Client."""

from __future__ import annotations

import asyncio
import sys

import httpx

try:
    from .client import chat_completion
    from .config import load_config
except ImportError:
    from client import chat_completion  # pylint: disable=import-error
    from config import load_config  # pylint: disable=import-error


async def main() -> None:
    """Đọc câu hỏi từ tham số dòng lệnh hoặc bàn phím rồi in phản hồi từ DeepSeek."""
    cfg = load_config()

    if len(sys.argv) > 1:
        question = " ".join(sys.argv[1:])
    else:
        try:
            question = input("\n👉 Nhập câu hỏi cho DeepSeek: ").strip()
        except (KeyboardInterrupt, EOFError):
            return

    if not question:
        print("[-] Câu hỏi không được để trống!")
        return

    print(f'\n[*] Đang gửi câu hỏi tới DeepSeek: "{question}"...')
    async with httpx.AsyncClient(timeout=60.0) as client:
        try:
            answer = await chat_completion(client, cfg, question, thinking_enabled=True)
            print("\n" + "=" * 55)
            print("🤖 PHẢN HỒI TỪ DEEPSEEK:")
            print("=" * 55)
            print(answer)
            print("=" * 55 + "\n")
        except Exception as exc:  # pylint: disable=broad-exception-caught
            print(f"[-] Lỗi: {exc}")


if __name__ == "__main__":
    asyncio.run(main())
