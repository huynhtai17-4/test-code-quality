"""Công cụ dòng lệnh gửi câu hỏi trực tiếp tới DeepSeek Web Client."""

from __future__ import annotations

import asyncio
import sys

import httpx

try:
    from .client import gui_tin_nhan_deepseek
    from .config import nap_cau_hinh_deepseek
except ImportError:
    from client import gui_tin_nhan_deepseek  # pylint: disable=import-error
    from config import nap_cau_hinh_deepseek  # pylint: disable=import-error


async def main() -> None:
    """Đọc câu hỏi từ tham số dòng lệnh hoặc bàn phím rồi in phản hồi từ DeepSeek."""
    cau_hinh = nap_cau_hinh_deepseek()

    if len(sys.argv) > 1:
        cau_hoi = " ".join(sys.argv[1:])
    else:
        try:
            cau_hoi = input("\n👉 Nhập câu hỏi cho DeepSeek: ").strip()
        except (KeyboardInterrupt, EOFError):
            return

    if not cau_hoi:
        print("[-] Câu hỏi không được để trống!")
        return

    print(f'\n[*] Đang gửi câu hỏi tới DeepSeek: "{cau_hoi}"...')
    async with httpx.AsyncClient(timeout=60.0) as khach_http:
        try:
            cau_tra_loi = await gui_tin_nhan_deepseek(
                khach_http,
                cau_hinh,
                cau_hoi,
                thinking_enabled=True,
            )
            print("\n" + "=" * 55)
            print("🤖 PHẢN HỒI TỪ DEEPSEEK:")
            print("=" * 55)
            print(cau_tra_loi)
            print("=" * 55 + "\n")
        except Exception as loi:  # pylint: disable=broad-exception-caught
            print(f"[-] Lỗi: {loi}")


if __name__ == "__main__":
    asyncio.run(main())
