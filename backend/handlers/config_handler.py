"""Handler xử lý các yêu cầu xem và cập nhật cấu hình trọng số và cấu hình AI."""

from typing import Any

from backend.data.repository import config_repository
from backend.handlers._base import error_response, success_response
from backend.services import ai_service


def handle_get_config(data: dict[str, Any]) -> dict[str, Any]:
    """Lấy danh sách các tiêu chí và trọng số chấm điểm.

    Tùy chọn: active_only (bool, mặc định False).
    """
    try:
        active_only = bool(data.get("active_only", False))
        configs = config_repository.get_all_configs(active_only=active_only)
        return success_response(configs)
    except Exception as exc:  # pylint: disable=broad-exception-caught
        return error_response(f"Lỗi khi đọc cấu hình trọng số: {exc}")


def _parse_weights_payload(data: dict[str, Any]) -> dict[str, float]:
    """Trích xuất và kiểm tra tính hợp lệ của dữ liệu trọng số từ yêu cầu."""
    weights_dict: dict[str, float] = {}

    if "weights" in data and isinstance(data["weights"], dict):
        for key, val in data["weights"].items():
            weight_float = float(val)
            if weight_float < 0 or weight_float > 100:
                raise ValueError(f"Trọng số của '{key}' phải từ 0 đến 100: {val}")
            weights_dict[str(key).strip()] = weight_float

    elif "weights" in data and isinstance(data["weights"], list):
        for item in data["weights"]:
            if isinstance(item, dict):
                key = str(item.get("metric_key") or item.get("criterion") or "").strip()
                val = float(item.get("weight", 0.0))
                if not key:
                    raise ValueError(
                        "Mỗi tiêu chí trong danh sách phải có tên (metric_key/criterion)"
                    )
                if val < 0 or val > 100:
                    raise ValueError(f"Trọng số của '{key}' phải từ 0 đến 100: {val}")
                weights_dict[key] = val

    elif ("metric_key" in data or "criterion" in data) and "weight" in data:
        key = str(data.get("metric_key") or data.get("criterion") or "").strip()
        val = float(data["weight"])
        if not key:
            raise ValueError("Tên tiêu chí (metric_key / criterion) không được để trống")
        if val < 0 or val > 100:
            raise ValueError(f"Trọng số của '{key}' phải từ 0 đến 100: {val}")
        weights_dict[key] = val

    return weights_dict


def handle_update_config(data: dict[str, Any]) -> dict[str, Any]:
    """Cập nhật trọng số chấm điểm cho một hoặc nhiều tiêu chí.

    Hỗ trợ:
    - Cập nhật đơn: {'metric_key': str, 'weight': float}
    - Cập nhật nhiều: {'weights': {key: weight, ...}} hoặc list các dict.
    """
    try:
        weights_dict = _parse_weights_payload(data)
        if not weights_dict:
            return error_response("Không tìm thấy dữ liệu trọng số hợp lệ cần cập nhật")

        if len(weights_dict) == 1:
            key, val = next(iter(weights_dict.items()))
            updated = config_repository.update_config(key, val)
            return success_response({"updated": updated, "updated_count": 1 if updated else 0})

        updated_count = config_repository.update_weights_bulk(weights_dict)
        return success_response({"updated": updated_count > 0, "updated_count": updated_count})
    except Exception as exc:  # pylint: disable=broad-exception-caught
        return error_response(f"Lỗi khi cập nhật trọng số: {exc}")


def handle_update_ai_config(data: dict[str, Any]) -> dict[str, Any]:
    """Cập nhật cấu hình runtime cho dịch vụ AI (endpoint và model)."""
    try:
        raw_endpoint = data.get("endpoint")
        raw_model = data.get("model")

        endpoint = str(raw_endpoint).strip() if raw_endpoint is not None else None
        model = str(raw_model).strip() if raw_model is not None else None

        if not endpoint and not model:
            return error_response("Cần cung cấp ít nhất một trường 'endpoint' hoặc 'model'")

        updated_cfg = ai_service.set_ai_config(endpoint=endpoint, model=model)
        return success_response(updated_cfg)
    except ValueError as exc:
        return error_response(str(exc))
    except Exception as exc:  # pylint: disable=broad-exception-caught
        return error_response(f"Lỗi khi cập nhật cấu hình AI: {exc}")
