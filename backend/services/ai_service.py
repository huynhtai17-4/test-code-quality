"""Dịch vụ tích hợp DeepSeek AI thẩm định và vá lỗi mã nguồn (Single-Batch AI Service)."""

from __future__ import annotations

import json
import logging
import os
import re
import threading
import urllib.parse
import urllib.request
from typing import Any

from backend.services.ai_heuristics import (
    tao_prompt_tong_hop_phien,
    tao_prompt_mot_loi,
    danh_gia_du_phong_khi_tat_ai,
    goi_y_sua_loi_du_phong,
)

logger = logging.getLogger(__name__)

DEFAULT_AI_ENDPOINT = os.getenv("DEEPSEEK_PROXY_URL", "http://127.0.0.1:8001/chat")
DEFAULT_AI_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")
DEFAULT_AI_TIMEOUT = float(os.getenv("AI_SERVICE_TIMEOUT", "90.0"))

_AI_CONFIG_LOCK = threading.Lock()
_AI_RUNTIME_CONFIG: dict[str, str] = {
    "endpoint": DEFAULT_AI_ENDPOINT,
    "model": DEFAULT_AI_MODEL,
}


def lay_cau_hinh_ai() -> dict[str, str]:
    """Lấy cấu hình runtime hiện tại của dịch vụ AI (endpoint và model)."""
    with _AI_CONFIG_LOCK:
        return dict(_AI_RUNTIME_CONFIG)


def cap_nhat_cau_hinh_ai(
    endpoint: str | None = None,
    model: str | None = None,
) -> dict[str, str]:
    """Cập nhật cấu hình runtime cho endpoint và mô hình AI."""
    clean_endpoint = endpoint.strip() if isinstance(endpoint, str) and endpoint.strip() else None
    clean_model = model.strip() if isinstance(model, str) and model.strip() else None

    if clean_endpoint is not None:
        parsed = urllib.parse.urlparse(clean_endpoint)
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            raise ValueError(f"Địa chỉ AI Endpoint không hợp lệ: {clean_endpoint}")

    with _AI_CONFIG_LOCK:
        if clean_endpoint is not None:
            _AI_RUNTIME_CONFIG["endpoint"] = clean_endpoint
        if clean_model is not None:
            _AI_RUNTIME_CONFIG["model"] = clean_model
        return dict(_AI_RUNTIME_CONFIG)


def _boc_tach_json_phan_hoi(raw_text: str) -> dict[str, Any] | None:
    """Trích xuất và phân tích cú pháp JSON an toàn từ phản hồi của mô hình ngôn ngữ."""
    clean = raw_text.strip()
    match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", clean)
    if match:
        clean = match.group(1).strip()

    try:
        parsed = json.loads(clean)
        return parsed if isinstance(parsed, dict) else None
    except json.JSONDecodeError:
        pass

    obj_match = re.search(r"(\{[\s\S]*\})", clean)
    if obj_match:
        try:
            parsed = json.loads(obj_match.group(1))
            return parsed if isinstance(parsed, dict) else None
        except json.JSONDecodeError:
            pass
    return None


def _tao_goi_tin_gui_ai(
    endpoint: str,
    prompt: str,
    system_prompt: str,
    active_model: str,
) -> dict[str, Any]:
    """Xây dựng payload JSON phù hợp cho cổng DeepSeek Proxy hoặc OpenAI-compatible API."""
    if endpoint.rstrip("/").endswith("/chat"):
        thinking_enabled = "reasoner" in active_model.lower() or "r1" in active_model.lower()
        return {
            "message": prompt,
            "system_prompt": system_prompt,
            "model": active_model,
            "thinking_enabled": thinking_enabled,
            "new_chat": True,
        }
    return {
        "model": active_model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt},
        ],
        "stream": False,
    }


def _trich_xuat_van_ban_ai(data: Any) -> str:
    """Trích xuất nội dung văn bản trả lời từ cấu trúc phản hồi JSON của AI API."""
    if isinstance(data, dict):
        if "response" in data:
            return str(data["response"]).strip()
        choices = data.get("choices")
        if isinstance(choices, list) and choices:
            first_choice = choices[0]
            if isinstance(first_choice, dict) and "message" in first_choice:
                return str(first_choice["message"].get("content", "")).strip()
    return str(data).strip()


def _goi_http_api_ai(
    endpoint: str,
    prompt: str,
    system_prompt: str = "Chuyên viên phân tích bảo mật & chất lượng mã nguồn",
    timeout: float = DEFAULT_AI_TIMEOUT,
    model: str | None = None,
) -> str:
    """Gửi yêu cầu HTTP POST tới cổng proxy AI hoặc OpenAI-compatible API."""
    parsed = urllib.parse.urlparse(endpoint)
    if parsed.scheme not in ("http", "https"):
        raise ValueError(f"Scheme URL không hợp lệ: {parsed.scheme}")

    active_model = (model or lay_cau_hinh_ai()["model"]).strip() or DEFAULT_AI_MODEL
    payload = _tao_goi_tin_gui_ai(endpoint, prompt, system_prompt, active_model)
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        endpoint,
        data=body,
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:  # nosec B310
        raw_resp = resp.read().decode("utf-8")
    return _trich_xuat_van_ban_ai(json.loads(raw_resp))


def danh_gia_ai_toan_phien(
    session_summary: dict[str, Any],
    issues: list[dict[str, Any]],
    endpoint: str | None = None,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Đóng gói kết quả phân tích 2 lớp (Single-Batch) và gọi DeepSeek AI."""
    cfg = lay_cau_hinh_ai()
    target_endpoint = endpoint or cfg["endpoint"]
    user_prompt = tao_prompt_tong_hop_phien(session_summary, issues)

    try:
        raw_reply = _goi_http_api_ai(
            endpoint=target_endpoint,
            prompt=user_prompt,
            system_prompt="Chuyên gia DevSecOps thẩm định mã nguồn và vá lỗi tự động",
            model=cfg["model"],
        )
        parsed = _boc_tach_json_phan_hoi(raw_reply)
        if parsed and isinstance(parsed.get("session_review"), dict):
            for fix in parsed.get("issue_fixes", []):
                if isinstance(fix, dict) and isinstance(fix.get("index"), int):
                    fix_idx = fix["index"]
                    if 0 <= fix_idx < len(issues):
                        issues[fix_idx]["ai_analysis"] = str(fix.get("analysis", "")).strip()
                        issues[fix_idx]["ai_triage"] = str(
                            fix.get("triage", "confirmed_risk")
                        ).strip()
                        issues[fix_idx]["ai_patch"] = str(fix.get("fixed_code", "")).strip()
            return parsed["session_review"], issues
        logger.warning("Phản hồi AI không đúng định dạng JSON, chuyển heuristic fallback.")
    except Exception as exc:  # pylint: disable=broad-exception-caught
        logger.warning("Không thể kết nối AI (%s): %s. Dùng heuristic fallback.", target_endpoint, exc)

    return danh_gia_du_phong_khi_tat_ai(session_summary, issues)


def giai_thich_mot_loi_bang_ai(
    issue: dict[str, Any],
    endpoint: str | None = None,
) -> dict[str, str]:
    """Phân tích chuyên sâu một lỗi riêng lẻ theo yêu cầu người dùng."""
    cfg = lay_cau_hinh_ai()
    target_endpoint = endpoint or cfg["endpoint"]

    try:
        raw_reply = _goi_http_api_ai(
            endpoint=target_endpoint,
            prompt=tao_prompt_mot_loi(issue),
            system_prompt="Chuyên viên kiểm định bảo mật mã nguồn",
            model=cfg["model"],
        )
        parsed = _boc_tach_json_phan_hoi(raw_reply)
        if parsed and "analysis" in parsed and "fixed_code" in parsed:
            return {
                "ai_analysis": str(parsed["analysis"]).strip(),
                "ai_triage": str(parsed.get("triage", "confirmed_risk")).strip(),
                "ai_patch": str(parsed["fixed_code"]).strip(),
            }
    except Exception as exc:  # pylint: disable=broad-exception-caught
        logger.warning("Gọi AI giải thích lỗi lẻ thất bại (%s): %s", target_endpoint, exc)

    fallback_fix = goi_y_sua_loi_du_phong(issue)
    return {
        "ai_analysis": fallback_fix["analysis"],
        "ai_triage": fallback_fix["triage"],
        "ai_patch": fallback_fix["fixed_code"],
    }


def kiem_tra_trang_thai_ai(endpoint: str | None = None) -> dict[str, Any]:
    """Kiểm tra máy chủ AI proxy có đang trực tuyến và phản hồi hay không."""
    target = (endpoint or lay_cau_hinh_ai()["endpoint"]).strip()
    health_url = target
    if target.endswith("/chat"):
        health_url = target[:-5] + "/health"
    elif target.endswith("/v1/chat/completions"):
        health_url = target.replace("/v1/chat/completions", "/health")

    parsed = urllib.parse.urlparse(health_url)
    if parsed.scheme not in ("http", "https"):
        return {"status": "error", "message": f"Scheme không hợp lệ: {parsed.scheme}"}

    try:
        req = urllib.request.Request(health_url, method="GET")
        with urllib.request.urlopen(req, timeout=3.0) as resp:  # nosec B310
            data = json.loads(resp.read().decode("utf-8"))
        mode = data.get("mode") or data.get("status") or "online"
        return {
            "status": "ok",
            "available": True,
            "mode": str(mode),
            "message": "Máy chủ AI đang hoạt động bình thường",
            "data": data,
        }
    except Exception as exc:  # pylint: disable=broad-exception-caught
        return {
            "status": "error",
            "available": False,
            "mode": "offline",
            "message": f"Không thể kết nối tới {health_url}: {exc}",
        }
