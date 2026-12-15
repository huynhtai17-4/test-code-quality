#!/usr/bin/env python3
"""
DeepSeek Web Proxy Server (FastAPI).

Cung cấp API HTTP cục bộ tại http://127.0.0.1:8001 phục vụ ứng dụng gọi DeepSeek.
"""

from __future__ import annotations

import logging
from typing import Optional

import httpx
import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

try:
    from .client import gui_tin_nhan_deepseek
    from .config import nap_cau_hinh_deepseek
except ImportError:
    from client import gui_tin_nhan_deepseek  # pylint: disable=import-error
    from config import nap_cau_hinh_deepseek  # pylint: disable=import-error

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
log = logging.getLogger("deepseek")

app = FastAPI(title="DeepSeek Web Proxy", version="2.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    """Lược đồ dữ liệu yêu cầu gửi tới endpoint /chat."""

    message: str = Field(..., min_length=1, description="Nội dung câu hỏi")
    system_prompt: Optional[str] = Field(None, description="Prompt hệ thống (tùy chọn)")
    thinking_enabled: bool = Field(True, description="Bật chế độ suy luận DeepSeek-R1")
    new_chat: bool = Field(False, description="Tạo một đoạn chat mới riêng biệt")
    model: Optional[str] = Field(None, description="Tên mô hình AI tùy chọn")


class ChatResponse(BaseModel):
    """Lược đồ dữ liệu phản hồi từ endpoint /chat."""

    response: str


@app.post("/chat", response_model=ChatResponse)
async def chat_endpoint(req: ChatRequest) -> ChatResponse:
    """Xử lý yêu cầu chat và chuyển tiếp tới DeepSeek Web."""
    try:
        cau_hinh = nap_cau_hinh_deepseek()
        noi_dung_hoi = req.message
        if req.system_prompt:
            noi_dung_hoi = f"{req.system_prompt}\n\n{req.message}"

        async with httpx.AsyncClient(follow_redirects=True, timeout=60.0) as khach_http:
            cau_tra_loi = await gui_tin_nhan_deepseek(
                client=khach_http,
                cfg=cau_hinh,
                prompt=noi_dung_hoi,
                thinking_enabled=req.thinking_enabled,
                force_new_session=req.new_chat,
            )
        return ChatResponse(response=cau_tra_loi)
    except Exception as loi:
        log.error("Lỗi endpoint /chat: %s", loi)
        raise HTTPException(status_code=500, detail=str(loi)) from loi


@app.get("/health")
async def health() -> dict[str, str]:
    """Kiểm tra trạng thái hoạt động của máy chủ DeepSeek Proxy."""
    return {"status": "ok", "service": "deepseek-proxy"}


if __name__ == "__main__":
    print("[*] Khởi động DeepSeek API Proxy Server trên http://127.0.0.1:8001 ...")
    uvicorn.run(app, host="127.0.0.1", port=8001, reload=False)
