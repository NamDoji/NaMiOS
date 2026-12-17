"""Cấu hình backend AI (TRỰC TUYẾN tuỳ chọn + NỘI BỘ tuỳ chọn) cho NaMiOS
Assistant.

Nguồn cấu hình, theo thứ tự ưu tiên (biến môi trường PHỦ giá trị file config
— tiện cho test/chạy thử một lần mà không sửa file):

1. Biến môi trường ``NAMIOS_ASSISTANT_API_KEY`` / ``NAMIOS_ASSISTANT_MODEL`` /
   ``NAMIOS_ASSISTANT_BASE_URL`` / ``NAMIOS_ASSISTANT_TIMEOUT_SECONDS`` (online);
   ``NAMIOS_ASSISTANT_LOCAL_ENABLED`` / ``NAMIOS_ASSISTANT_LOCAL_MODEL_PATH`` /
   ``NAMIOS_ASSISTANT_LOCAL_BASE_URL`` / ``NAMIOS_ASSISTANT_LOCAL_MODEL_NAME`` /
   ``NAMIOS_ASSISTANT_LOCAL_BINARY`` / ``NAMIOS_ASSISTANT_LOCAL_RUNTIME`` /
   ``NAMIOS_ASSISTANT_LOCAL_IDLE_UNLOAD_SECONDS`` /
   ``NAMIOS_ASSISTANT_LOCAL_TIMEOUT_SECONDS`` /
   ``NAMIOS_ASSISTANT_BACKEND_PRIORITY`` (local).
2. File ``$XDG_CONFIG_HOME/namios/assistant.json`` (``namios_core.paths.
   config_dir()``), dạng ``{"api_key": "...", "model": "...", "base_url":
   "...", "request_timeout_seconds": 20, "local_enabled": "auto",
   "local_model_path": "...", "backend_priority": "local_first", ...}``.
3. KHÔNG có giá trị mặc định cho ``api_key``/``model``/``base_url`` — thiếu
   BẤT KỲ cái nào, ``AssistantConfig`` coi là "chưa cấu hình" (xem
   ``OnlineLlmBackend.is_configured``) và ``AssistantEngine`` tự rơi về KB
   ngoại tuyến, KHÔNG đoán một nhà cung cấp/giá trị mặc định thay người dùng.

AI NỘI BỘ (local llama-server): mặc định ``local_enabled = "auto"`` nghĩa là
"BẬT NẾU máy đủ RAM (≥8 GB) VÀ đã tải não" — chính ``AssistantEngine`` quyết
định (dò phần cứng qua ``engine/hardware.py`` + kiểm file model), module config
KHÔNG tự dò phần cứng (giữ nó thuần "đọc thiết lập"). Người dùng có thể ép
``true``/``false`` để ghi đè auto (công tắc bật/tắt). Privacy-first: khi có
CẢ não nội bộ lẫn key online, mặc định ``backend_priority = "local_first"``
(dữ liệu KHÔNG rời máy).

File config CHỨA api_key ở dạng thuần văn bản (giống nhiều app desktop khác
đọc key qua file JSON cục bộ) — ``docs/SMARTAI-ASSISTANT.md`` khuyến nghị đặt
quyền file ``600`` thủ công; module này CHỈ ĐỌC, không tự ghi/tạo file đó."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from namios_core.paths import config_dir

__all__ = ["AssistantConfig", "BackendPriority", "LocalRuntime", "load_config"]

_CONFIG_FILENAME = "assistant.json"

_ENV_API_KEY = "NAMIOS_ASSISTANT_API_KEY"
_ENV_MODEL = "NAMIOS_ASSISTANT_MODEL"
_ENV_BASE_URL = "NAMIOS_ASSISTANT_BASE_URL"
_ENV_TIMEOUT_SECONDS = "NAMIOS_ASSISTANT_TIMEOUT_SECONDS"

_ENV_LOCAL_ENABLED = "NAMIOS_ASSISTANT_LOCAL_ENABLED"
_ENV_LOCAL_MODEL_PATH = "NAMIOS_ASSISTANT_LOCAL_MODEL_PATH"
_ENV_LOCAL_BASE_URL = "NAMIOS_ASSISTANT_LOCAL_BASE_URL"
_ENV_LOCAL_MODEL_NAME = "NAMIOS_ASSISTANT_LOCAL_MODEL_NAME"
_ENV_LOCAL_BINARY = "NAMIOS_ASSISTANT_LOCAL_BINARY"
_ENV_LOCAL_RUNTIME = "NAMIOS_ASSISTANT_LOCAL_RUNTIME"
_ENV_LOCAL_IDLE_UNLOAD_SECONDS = "NAMIOS_ASSISTANT_LOCAL_IDLE_UNLOAD_SECONDS"
_ENV_LOCAL_TIMEOUT_SECONDS = "NAMIOS_ASSISTANT_LOCAL_TIMEOUT_SECONDS"
_ENV_BACKEND_PRIORITY = "NAMIOS_ASSISTANT_BACKEND_PRIORITY"

_DEFAULT_TIMEOUT_SECONDS = 20.0

#: Sinh chữ trên CPU chậm hơn hẳn gọi API đám mây — cho local timeout rộng
#: hơn nhiều (120s) để một câu trả lời dài trên máy yếu không bị cắt oan.
_DEFAULT_LOCAL_TIMEOUT_SECONDS = 120.0

#: llama-server loopback mặc định (chỉ nghe 127.0.0.1 — xem roadmap §3 cách A).
_DEFAULT_LOCAL_BASE_URL = "http://127.0.0.1:8080"

#: Tên model gửi trong payload ``/chat/completions``; llama-server dùng model
#: ĐANG nạp bất kể giá trị này, nên để một nhãn trung tính.
_DEFAULT_LOCAL_MODEL_NAME = "qwen3-local"

#: Tự tắt server khi rảnh (giây) — metadata cho idle-unload (roadmap Pha 2);
#: 0/âm = không tự tắt.
_DEFAULT_LOCAL_IDLE_UNLOAD_SECONDS = 300

BackendPriority = Literal["local_first", "online_first"]
LocalRuntime = Literal["server", "cli"]

_VALID_BACKEND_PRIORITY: tuple[BackendPriority, ...] = ("local_first", "online_first")
_VALID_LOCAL_RUNTIME: tuple[LocalRuntime, ...] = ("server", "cli")


@dataclass(frozen=True)
class AssistantConfig:
    """Cấu hình hiệu lực của backend AI. ``api_key``/``model``/``base_url`` là
    ``None`` khi KHÔNG được cấu hình ở đâu cả (env lẫn file) — caller
    (``OnlineLlmBackend.is_configured``) coi thiếu BẤT KỲ field nào trong ba
    field này là "chưa cấu hình", không dùng giá trị rỗng ngầm.

    Nhóm ``local_*`` cấu hình AI NỘI BỘ (llama-server loopback). ``local_enabled``
    ``None`` = "auto" (engine tự quyết theo RAM + đã tải não hay chưa);
    ``True``/``False`` = người dùng ép bật/tắt."""

    api_key: str | None
    model: str | None
    base_url: str | None
    request_timeout_seconds: float
    local_enabled: bool | None = None
    local_model_path: str | None = None
    local_base_url: str = _DEFAULT_LOCAL_BASE_URL
    local_model_name: str = _DEFAULT_LOCAL_MODEL_NAME
    local_binary_path: str | None = None
    local_runtime: LocalRuntime = "server"
    local_idle_unload_seconds: int = _DEFAULT_LOCAL_IDLE_UNLOAD_SECONDS
    local_request_timeout_seconds: float = _DEFAULT_LOCAL_TIMEOUT_SECONDS
    backend_priority: BackendPriority = "local_first"

    @property
    def is_online_configured(self) -> bool:
        return bool(self.api_key) and bool(self.model) and bool(self.base_url)


def _read_config_file(path: Path) -> dict[str, Any]:
    """Đọc file config JSON. File vắng/hỏng -> ``{}`` (coi như chưa cấu hình
    gì qua file), KHÔNG raise — một file config lỗi không được làm app không
    mở lên được."""

    try:
        raw_text = path.read_text(encoding="utf-8")
    except OSError:
        return {}
    try:
        parsed = json.loads(raw_text)
    except json.JSONDecodeError:
        return {}
    return parsed if isinstance(parsed, dict) else {}


def _non_empty_str(value: Any) -> str | None:
    return value.strip() if isinstance(value, str) and value.strip() else None


def _parse_timeout(value: Any) -> float | None:
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        return None
    return parsed if parsed > 0 else None


def _parse_tristate_bool(value: Any) -> bool | None:
    """Phân giải "auto"/bật/tắt. ``None``/""/"auto" -> ``None`` (auto);
    "1"/"true"/"yes"/"on"/True -> ``True``; "0"/"false"/"no"/"off"/False ->
    ``False``; giá trị lạ -> ``None`` (an toàn: để engine tự quyết theo máy,
    KHÔNG ép bật liều)."""

    if value is None:
        return None
    if isinstance(value, bool):
        return value
    text = str(value).strip().lower()
    if text in ("", "auto"):
        return None
    if text in ("1", "true", "yes", "on"):
        return True
    if text in ("0", "false", "no", "off"):
        return False
    return None


def _parse_int(value: Any) -> int | None:
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return None


def _parse_choice(value: Any, valid: tuple[str, ...]) -> str | None:
    if value is None:
        return None
    text = str(value).strip().lower()
    return text if text in valid else None


def load_config(*, config_directory: Path | None = None) -> AssistantConfig:
    """Nạp cấu hình hiệu lực. ``config_directory`` tiêm từ ngoài cho test
    (mặc định ``namios_core.paths.config_dir()`` — KHÔNG hardcode ``~/.config``
    lần thứ hai, cùng quy ước ``namios_welcome.ConfigApplier``)."""

    cfg_dir = config_directory if config_directory is not None else config_dir()
    file_payload = _read_config_file(cfg_dir / _CONFIG_FILENAME)

    api_key = os.environ.get(_ENV_API_KEY) or _non_empty_str(file_payload.get("api_key"))
    model = os.environ.get(_ENV_MODEL) or _non_empty_str(file_payload.get("model"))
    base_url = os.environ.get(_ENV_BASE_URL) or _non_empty_str(file_payload.get("base_url"))

    timeout = (
        _parse_timeout(os.environ.get(_ENV_TIMEOUT_SECONDS))
        or _parse_timeout(file_payload.get("request_timeout_seconds"))
        or _DEFAULT_TIMEOUT_SECONDS
    )

    # --- nhóm local (AI nội bộ) ---
    local_enabled_raw = (
        os.environ[_ENV_LOCAL_ENABLED]
        if _ENV_LOCAL_ENABLED in os.environ
        else file_payload.get("local_enabled")
    )
    local_enabled = _parse_tristate_bool(local_enabled_raw)

    local_model_path = os.environ.get(_ENV_LOCAL_MODEL_PATH) or _non_empty_str(
        file_payload.get("local_model_path")
    )
    local_base_url = (
        os.environ.get(_ENV_LOCAL_BASE_URL)
        or _non_empty_str(file_payload.get("local_base_url"))
        or _DEFAULT_LOCAL_BASE_URL
    )
    local_model_name = (
        os.environ.get(_ENV_LOCAL_MODEL_NAME)
        or _non_empty_str(file_payload.get("local_model_name"))
        or _DEFAULT_LOCAL_MODEL_NAME
    )
    local_binary_path = os.environ.get(_ENV_LOCAL_BINARY) or _non_empty_str(
        file_payload.get("local_binary_path")
    )
    local_runtime = (
        _parse_choice(os.environ.get(_ENV_LOCAL_RUNTIME), _VALID_LOCAL_RUNTIME)
        or _parse_choice(file_payload.get("local_runtime"), _VALID_LOCAL_RUNTIME)
        or "server"
    )
    local_idle_unload_seconds = (
        _parse_int(os.environ.get(_ENV_LOCAL_IDLE_UNLOAD_SECONDS))
        if _ENV_LOCAL_IDLE_UNLOAD_SECONDS in os.environ
        else _parse_int(file_payload.get("local_idle_unload_seconds"))
    )
    if local_idle_unload_seconds is None:
        local_idle_unload_seconds = _DEFAULT_LOCAL_IDLE_UNLOAD_SECONDS
    local_timeout = (
        _parse_timeout(os.environ.get(_ENV_LOCAL_TIMEOUT_SECONDS))
        or _parse_timeout(file_payload.get("local_request_timeout_seconds"))
        or _DEFAULT_LOCAL_TIMEOUT_SECONDS
    )
    backend_priority = (
        _parse_choice(os.environ.get(_ENV_BACKEND_PRIORITY), _VALID_BACKEND_PRIORITY)
        or _parse_choice(file_payload.get("backend_priority"), _VALID_BACKEND_PRIORITY)
        or "local_first"
    )

    return AssistantConfig(
        api_key=api_key,
        model=model,
        base_url=base_url,
        request_timeout_seconds=timeout,
        local_enabled=local_enabled,
        local_model_path=local_model_path,
        local_base_url=local_base_url,
        local_model_name=local_model_name,
        local_binary_path=local_binary_path,
        local_runtime=local_runtime,  # type: ignore[arg-type]
        local_idle_unload_seconds=local_idle_unload_seconds,
        local_request_timeout_seconds=local_timeout,
        backend_priority=backend_priority,  # type: ignore[arg-type]
    )
