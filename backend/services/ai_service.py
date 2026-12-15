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
)
from backend.services.ai_suggestions import goi_y_sua_loi_du_phong

logger = logging.getLogger(__name__)

DEFAULT_AI_ENDPOINT = os.getenv("DEEPSEEK_PROXY_URL", "http://127.0.0.1:8001/chat")
DEFAULT_AI_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")
DEFAULT_AI_TIMEOUT = float(os.getenv("AI_SERVICE_TIMEOUT", "90.0"))

_KHOA_CAU_HINH_AI = threading.Lock()
_CAU_HINH_AI_HIEN_TAI: dict[str, str] = {
    "endpoint": DEFAULT_AI_ENDPOINT,
    "model": DEFAULT_AI_MODEL,
}


def lay_cau_hinh_ai() -> dict[str, str]:
    """Lấy cấu hình runtime hiện tại của dịch vụ AI (endpoint và model)."""
    with _KHOA_CAU_HINH_AI:
        return dict(_CAU_HINH_AI_HIEN_TAI)


def cap_nhat_cau_hinh_ai(
    endpoint: str | None = None,
    model: str | None = None,
) -> dict[str, str]:
    """Cập nhật cấu hình runtime cho endpoint và mô hình AI."""
    dia_chi_sach = endpoint.strip() if isinstance(endpoint, str) and endpoint.strip() else None
    mo_hinh_sach = model.strip() if isinstance(model, str) and model.strip() else None

    if dia_chi_sach is not None:
        ket_qua_url = urllib.parse.urlparse(dia_chi_sach)
        if ket_qua_url.scheme not in ("http", "https") or not ket_qua_url.netloc:
            raise ValueError(f"Địa chỉ AI Endpoint không hợp lệ: {dia_chi_sach}")

    with _KHOA_CAU_HINH_AI:
        if dia_chi_sach is not None:
            _CAU_HINH_AI_HIEN_TAI["endpoint"] = dia_chi_sach
        if mo_hinh_sach is not None:
            _CAU_HINH_AI_HIEN_TAI["model"] = mo_hinh_sach
        return dict(_CAU_HINH_AI_HIEN_TAI)


def _boc_tach_json_phan_hoi(van_ban_tho: str) -> dict[str, Any] | None:
    """Trích xuất và phân tích cú pháp JSON an toàn từ phản hồi của mô hình ngôn ngữ."""
    chuoi_sach = van_ban_tho.strip()
    khop = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", chuoi_sach)
    if khop:
        chuoi_sach = khop.group(1).strip()

    try:
        du_lieu_json = json.loads(chuoi_sach)
        return du_lieu_json if isinstance(du_lieu_json, dict) else None
    except json.JSONDecodeError:
        pass

    khop_doi_tuong = re.search(r"(\{[\s\S]*\})", chuoi_sach)
    if khop_doi_tuong:
        try:
            du_lieu_json = json.loads(khop_doi_tuong.group(1))
            return du_lieu_json if isinstance(du_lieu_json, dict) else None
        except json.JSONDecodeError:
            pass
    return None


def _tao_goi_tin_gui_ai(
    dia_chi_ai: str,
    cau_lenh_prompt: str,
    chi_dan_he_thong: str,
    mo_hinh_dang_dung: str,
) -> dict[str, Any]:
    """Xây dựng payload JSON phù hợp cho cổng DeepSeek Proxy hoặc OpenAI-compatible API."""
    if dia_chi_ai.rstrip("/").endswith("/chat"):
        bat_suy_luan = "reasoner" in mo_hinh_dang_dung.lower() or "r1" in mo_hinh_dang_dung.lower()
        return {
            "message": cau_lenh_prompt,
            "system_prompt": chi_dan_he_thong,
            "model": mo_hinh_dang_dung,
            "thinking_enabled": bat_suy_luan,
            "new_chat": True,
        }
    return {
        "model": mo_hinh_dang_dung,
        "messages": [
            {"role": "system", "content": chi_dan_he_thong},
            {"role": "user", "content": cau_lenh_prompt},
        ],
        "stream": False,
    }


def _trich_xuat_van_ban_ai(du_lieu: Any) -> str:
    """Trích xuất nội dung văn bản trả lời từ cấu trúc phản hồi JSON của AI API."""
    if isinstance(du_lieu, dict):
        if "response" in du_lieu:
            return str(du_lieu["response"]).strip()
        danh_sach_lua_chon = du_lieu.get("choices")
        if isinstance(danh_sach_lua_chon, list) and danh_sach_lua_chon:
            lua_chon_dau = danh_sach_lua_chon[0]
            if isinstance(lua_chon_dau, dict) and "message" in lua_chon_dau:
                return str(lua_chon_dau["message"].get("content", "")).strip()
    return str(du_lieu).strip()


def _goi_http_api_ai(
    dia_chi_ai: str,
    cau_lenh_prompt: str,
    chi_dan_he_thong: str = "Chuyên viên phân tích bảo mật & chất lượng mã nguồn",
    thoi_gian_cho: float = DEFAULT_AI_TIMEOUT,
    mo_hinh: str | None = None,
) -> str:
    """Gửi yêu cầu HTTP POST tới cổng proxy AI hoặc OpenAI-compatible API."""
    ket_qua_url = urllib.parse.urlparse(dia_chi_ai)
    if ket_qua_url.scheme not in ("http", "https"):
        raise ValueError(f"Scheme URL không hợp lệ: {ket_qua_url.scheme}")

    mo_hinh_dang_dung = (mo_hinh or lay_cau_hinh_ai()["model"]).strip() or DEFAULT_AI_MODEL
    goi_tin = _tao_goi_tin_gui_ai(dia_chi_ai, cau_lenh_prompt, chi_dan_he_thong, mo_hinh_dang_dung)
    noi_dung_byte = json.dumps(goi_tin, ensure_ascii=False).encode("utf-8")
    yeu_cau_http = urllib.request.Request(
        dia_chi_ai,
        data=noi_dung_byte,
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )
    with urllib.request.urlopen(yeu_cau_http, timeout=thoi_gian_cho) as phan_hoi_http:  # nosec B310
        phan_hoi_tho = phan_hoi_http.read().decode("utf-8")
    return _trich_xuat_van_ban_ai(json.loads(phan_hoi_tho))


def danh_gia_ai_toan_phien(
    session_summary: dict[str, Any],
    issues: list[dict[str, Any]],
    endpoint: str | None = None,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Đóng gói kết quả phân tích 2 lớp (Single-Batch) và gọi DeepSeek AI."""
    cau_hinh = lay_cau_hinh_ai()
    dia_chi_muc_tieu = endpoint or cau_hinh["endpoint"]
    cau_lenh_prompt = tao_prompt_tong_hop_phien(session_summary, issues)

    try:
        phan_hoi_tho = _goi_http_api_ai(
            dia_chi_ai=dia_chi_muc_tieu,
            cau_lenh_prompt=cau_lenh_prompt,
            chi_dan_he_thong="Chuyên gia DevSecOps thẩm định mã nguồn và vá lỗi tự động",
            mo_hinh=cau_hinh["model"],
        )
        du_lieu_phan_hoi = _boc_tach_json_phan_hoi(phan_hoi_tho)
        if du_lieu_phan_hoi and isinstance(du_lieu_phan_hoi.get("session_review"), dict):
            for goi_y_sua in du_lieu_phan_hoi.get("issue_fixes", []):
                if isinstance(goi_y_sua, dict) and isinstance(goi_y_sua.get("index"), int):
                    chi_so_sua = goi_y_sua["index"]
                    if 0 <= chi_so_sua < len(issues):
                        issues[chi_so_sua]["ai_analysis"] = str(goi_y_sua.get("analysis", "")).strip()
                        issues[chi_so_sua]["ai_triage"] = str(
                            goi_y_sua.get("triage", "confirmed_risk")
                        ).strip()
                        issues[chi_so_sua]["ai_patch"] = str(goi_y_sua.get("fixed_code", "")).strip()
            return du_lieu_phan_hoi["session_review"], issues
        logger.warning("Phản hồi AI không đúng định dạng JSON, chuyển heuristic fallback.")
    except Exception as loi:  # pylint: disable=broad-exception-caught
        logger.warning("Không thể kết nối AI (%s): %s. Dùng heuristic fallback.", dia_chi_muc_tieu, loi)

    return danh_gia_du_phong_khi_tat_ai(session_summary, issues)


def giai_thich_mot_loi_bang_ai(
    issue: dict[str, Any],
    endpoint: str | None = None,
) -> dict[str, str]:
    """Phân tích chuyên sâu một lỗi riêng lẻ theo yêu cầu người dùng."""
    cau_hinh = lay_cau_hinh_ai()
    dia_chi_muc_tieu = endpoint or cau_hinh["endpoint"]

    try:
        phan_hoi_tho = _goi_http_api_ai(
            dia_chi_ai=dia_chi_muc_tieu,
            cau_lenh_prompt=tao_prompt_mot_loi(issue),
            chi_dan_he_thong="Chuyên viên kiểm định bảo mật mã nguồn",
            mo_hinh=cau_hinh["model"],
        )
        du_lieu_phan_hoi = _boc_tach_json_phan_hoi(phan_hoi_tho)
        if du_lieu_phan_hoi and "analysis" in du_lieu_phan_hoi and "fixed_code" in du_lieu_phan_hoi:
            return {
                "ai_analysis": str(du_lieu_phan_hoi["analysis"]).strip(),
                "ai_triage": str(du_lieu_phan_hoi.get("triage", "confirmed_risk")).strip(),
                "ai_patch": str(du_lieu_phan_hoi["fixed_code"]).strip(),
            }
    except Exception as loi:  # pylint: disable=broad-exception-caught
        logger.warning("Gọi AI giải thích lỗi lẻ thất bại (%s): %s", dia_chi_muc_tieu, loi)

    goi_y_du_phong = goi_y_sua_loi_du_phong(issue)
    return {
        "ai_analysis": goi_y_du_phong["analysis"],
        "ai_triage": goi_y_du_phong["triage"],
        "ai_patch": goi_y_du_phong["fixed_code"],
    }


def kiem_tra_trang_thai_ai(endpoint: str | None = None) -> dict[str, Any]:
    """Kiểm tra máy chủ AI proxy có đang trực tuyến và phản hồi hay không."""
    dia_chi_dich = (endpoint or lay_cau_hinh_ai()["endpoint"]).strip()
    url_kiem_tra = dia_chi_dich
    if dia_chi_dich.endswith("/chat"):
        url_kiem_tra = dia_chi_dich[:-5] + "/health"
    elif dia_chi_dich.endswith("/v1/chat/completions"):
        url_kiem_tra = dia_chi_dich.replace("/v1/chat/completions", "/health")

    ket_qua_url = urllib.parse.urlparse(url_kiem_tra)
    if ket_qua_url.scheme not in ("http", "https"):
        return {"status": "error", "message": f"Scheme không hợp lệ: {ket_qua_url.scheme}"}

    try:
        yeu_cau_http = urllib.request.Request(url_kiem_tra, method="GET")
        with urllib.request.urlopen(yeu_cau_http, timeout=3.0) as phan_hoi_http:  # nosec B310
            du_lieu = json.loads(phan_hoi_http.read().decode("utf-8"))
        che_do = du_lieu.get("mode") or du_lieu.get("status") or "online"
        return {
            "status": "ok",
            "available": True,
            "mode": str(che_do),
            "message": "Máy chủ AI đang hoạt động bình thường",
            "data": du_lieu,
        }
    except Exception as loi:  # pylint: disable=broad-exception-caught
        return {
            "status": "error",
            "available": False,
            "mode": "offline",
            "message": f"Không thể kết nối tới {url_kiem_tra}: {loi}",
        }
