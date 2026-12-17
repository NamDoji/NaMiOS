"""Backend NỘI BỘ (local llama-server) — bộ não AI chạy NGAY TRÊN MÁY người
dùng, offline, dữ liệu KHÔNG rời máy. Nói đúng giao thức "OpenAI chat
completions" mà ``llama-server`` của llama.cpp expose, qua CHÍNH helper HTTP
dùng chung (``engine/openai_chat.py``) mà ``OnlineLlmBackend`` dùng — chỉ khác
``base_url`` trỏ ``http://127.0.0.1:<port>`` và KHÔNG cần ``api_key``.

"HỢP ĐỒNG" giống hệt ``OnlineLlmBackend`` để ``AssistantEngine`` đối xử hai
backend như nhau: ``ask(prompt, *, subsystem, system_prompt=None) -> str`` và
``raise LocalBackendError`` cho MỌI tình huống hỏng (chưa bật / máy yếu / chưa
tải não / thiếu binary / server chưa chạy / timeout / phản hồi sai) — caller
bắt lỗi rồi rơi về KB (lưới an toàn luôn-bật). ``is_available`` cho engine biết
có nên THỬ local hay không mà KHÔNG cần đụng mạng.

HẠ CẤP SẠCH (yêu cầu then chốt): mọi thứ phải chạy + test pass KHI KHÔNG có
model/binary — ``is_available`` khi đó là ``False`` (engine bỏ qua local, dùng
online/KB), ``ask`` nếu bị gọi vẫn chỉ ``raise`` (không treo, không bịa).

BẤT BIẾN AN TOÀN giữ nguyên: model CHỈ dùng để GIẢI THÍCH bằng chữ — system
prompt CẤM tuyệt đối in ra lệnh để tự chạy; mọi nút hành động vẫn do catalog
tĩnh (App/Driver/Task Concierge) sinh, model KHÔNG BAO GIỜ biến thành nút chạy
được (xem ``engine/backend.py`` + roadmap §4.3). Đây là backend ĐỌC/GIẢI THÍCH,
KHÔNG có quyền thay đổi hệ thống.

Lifecycle server (lười-khởi-động): ``ask`` kiểm ``/health``; nếu chưa chạy VÀ
đủ điều kiện (runtime=server + có binary + có model), THỬ khởi động llama-server
một lần (``_try_lazy_start_server``, best-effort, không raise). Tự-tắt-khi-rảnh
(idle-unload) đầy đủ là Pha 2 (roadmap §6) — ở đây chỉ khởi động lười tối
thiểu, host mới verify được (``verified_on_host: NO``)."""

from __future__ import annotations

import os
import shutil
import subprocess
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

from namios_assistant.config import AssistantConfig
from namios_assistant.engine.brain_download import (
    brain_spec_for_tier,
    installed_brain_path,
    looks_like_gguf,
)
from namios_assistant.engine.hardware import HardwareInfo, detect_hardware
from namios_assistant.engine.openai_chat import ChatTransportError, post_chat_completion

__all__ = ["LocalBackendError", "LocalLlmBackend", "UnavailableReason"]

#: Lý do (độc lập ngôn ngữ) vì sao não nội bộ CHƯA dùng được — UI ánh xạ sang
#: câu tiếng Việt/Anh (banner trạng thái), engine dùng để không thử local.
UnavailableReason = str  # một trong các hằng _REASON_* dưới đây

_REASON_DISABLED = "local_disabled"
_REASON_WEAK_MACHINE = "local_weak_machine"
_REASON_NO_BRAIN = "local_no_brain"
_REASON_NO_RUNTIME = "local_no_runtime"

#: Prompt hệ thống cho não nội bộ = prompt online + điều khoản CHỐNG BỊA LỆNH
#: (bất biến an toàn #3). Giữ nguyên tinh thần ``_DEFAULT_SYSTEM_PROMPT_VI`` của
#: online rồi THÊM ràng buộc "chỉ giải thích, không in lệnh để tự chạy".
_LOCAL_SYSTEM_PROMPT_VI = (
    "Bạn là Trợ lý, một trợ lý kỹ thuật nói tiếng Việt (có thể trả lời tiếng "
    "Anh khi được hỏi bằng tiếng Anh) cho hệ điều hành NaMi (Debian + KDE "
    "Plasma), ĐANG CHẠY HOÀN TOÀN TRÊN MÁY người dùng (offline). Người dùng dán "
    "một thông báo lỗi hoặc văn bản trích từ ảnh chụp màn hình. Trả lời ngắn "
    "gọn: (1) nguyên nhân có khả năng nhất, (2) các bước sửa theo thứ tự, (3) "
    "cách hoàn tác nếu bước sửa có rủi ro. "
    "CHỈ GIẢI THÍCH BẰNG CHỮ. TUYỆT ĐỐI KHÔNG in ra lệnh/đoạn mã để người dùng "
    "tự chạy, KHÔNG bịa tên lệnh/đường dẫn file/URL tải. Nếu cần thao tác trên "
    "máy, hãy bảo người dùng dùng các NÚT công cụ do NaMi cung cấp (NaMi đã "
    "kiểm duyệt), đừng tự chế lệnh. Không chắc thì NÓI RÕ là không chắc thay vì "
    "đoán liều."
)

#: Timeout cho health-check — phải NGẮN (chỉ hỏi server còn sống không), không
#: để treo UI khi server không có.
_HEALTH_TIMEOUT_SECONDS = 2.0

#: Chờ tối đa server nạp xong model sau khi khởi động lười (model vài GB có thể
#: mất nhiều giây). Bounded để không treo vô hạn.
_SERVER_START_TIMEOUT_SECONDS = 120.0
_SERVER_START_POLL_SECONDS = 1.0


@dataclass
class LocalBackendError(Exception):
    """Não nội bộ không trả lời được — lý do con người đọc được (tiếng Việt),
    caller (``AssistantEngine``) redact + bọc vào nhãn nguồn trước khi hiển
    thị. Cùng khuôn ``OnlineBackendError``."""

    reason: str

    def __str__(self) -> str:  # pragma: no cover - cosmetic
        return self.reason


class LocalLlmBackend:
    """Client tới ``llama-server`` loopback. ``config`` do caller truyền
    (nguồn cấu hình duy nhất = ``namios_assistant.config.load_config``);
    ``hardware`` tiêm được cho test (mặc định dò máy thật)."""

    def __init__(
        self, config: AssistantConfig, *, hardware: HardwareInfo | None = None
    ) -> None:
        self._config = config
        self._hardware = hardware if hardware is not None else detect_hardware()
        self._start_attempted = False

    # ------------------------------------------------------------------
    # Thông tin phần cứng / bật-tắt
    # ------------------------------------------------------------------
    @property
    def hardware(self) -> HardwareInfo:
        return self._hardware

    @property
    def _opted_out(self) -> bool:
        return self._config.local_enabled is False

    @property
    def _forced_on(self) -> bool:
        return self._config.local_enabled is True

    @property
    def enabled(self) -> bool:
        """Người dùng có BẬT não nội bộ không. ``local_enabled`` ``False`` =
        tắt hẳn; ``True`` = ép bật (kể cả máy yếu — lựa chọn nâng cao); ``None``
        (auto) = bật nếu máy đủ RAM (≥8 GB)."""

        if self._opted_out:
            return False
        if self._forced_on:
            return True
        return self._hardware.supports_local_ai

    # ------------------------------------------------------------------
    # Phân giải model + binary
    # ------------------------------------------------------------------
    def _resolve_model(self) -> tuple[Path | None, str | None]:
        """(path, nhãn) của model GGUF sẽ dùng. Ưu tiên ``local_model_path``
        người dùng cấu hình (phải tồn tại + đúng magic GGUF), nếu không thì
        tìm model khuyến nghị theo tier đã TẢI trong thư mục não mặc định.
        Không có -> ``(None, None)`` (chưa tải não)."""

        configured = self._config.local_model_path
        if configured:
            path = Path(os.path.expanduser(configured))
            if path.is_file() and looks_like_gguf(path):
                return path, path.name
            return None, None  # cấu hình trỏ tới file không hợp lệ -> coi như chưa có

        spec = brain_spec_for_tier(self._hardware.tier)
        if spec is not None:
            installed = installed_brain_path(spec)
            if installed is not None:
                return installed, spec.label
        return None, None

    @property
    def resolved_model_path(self) -> Path | None:
        return self._resolve_model()[0]

    @property
    def model_label(self) -> str | None:
        return self._resolve_model()[1]

    def _resolve_binary(self) -> str | None:
        """Đường dẫn binary llama.cpp (``llama-server`` cho runtime server,
        ``llama-cli`` cho runtime cli). Ưu tiên ``local_binary_path`` cấu
        hình; nếu không, tìm trong PATH. Không có -> ``None``."""

        prog = "llama-server" if self._config.local_runtime == "server" else "llama-cli"
        configured = self._config.local_binary_path
        if configured:
            if os.path.isfile(configured) and os.access(configured, os.X_OK):
                return configured
            return None
        return shutil.which(prog)

    @property
    def binary_path(self) -> str | None:
        return self._resolve_binary()

    # ------------------------------------------------------------------
    # Sẵn sàng hay chưa
    # ------------------------------------------------------------------
    @property
    def is_available(self) -> bool:
        """``True`` khi engine NÊN thử local: đã bật ∧ đủ tier (hoặc ép bật) ∧
        có model hợp lệ ∧ có binary. KHÔNG đụng mạng/không cần server đang chạy
        — lỗi runtime (server chưa lên) để ``ask`` xử rồi rơi về KB."""

        return self.enabled and self.resolved_model_path is not None and self.binary_path is not None

    @property
    def unavailable_reason(self) -> UnavailableReason | None:
        """Vì sao local CHƯA dùng được (``None`` nếu đang dùng được) — cho UI
        hiển thị banner trung thực. Thứ tự: tắt > máy yếu > chưa tải não >
        thiếu runtime."""

        if self.is_available:
            return None
        if self._opted_out:
            return _REASON_DISABLED
        if not self._forced_on and not self._hardware.supports_local_ai:
            return _REASON_WEAK_MACHINE
        if self.resolved_model_path is None:
            return _REASON_NO_BRAIN
        if self.binary_path is None:
            return _REASON_NO_RUNTIME
        return _REASON_DISABLED  # không rơi tới đây trong thực tế

    # ------------------------------------------------------------------
    # Health + lười khởi động
    # ------------------------------------------------------------------
    def health_ok(self) -> bool:
        """GET ``{base_url}/health`` — ``True`` nếu server trả HTTP 200 (đã nạp
        model, sẵn sàng). Best-effort, KHÔNG raise (mọi lỗi -> ``False``)."""

        url = self._config.local_base_url.rstrip("/") + "/health"
        try:
            with urllib.request.urlopen(url, timeout=_HEALTH_TIMEOUT_SECONDS) as response:  # noqa: S310 - loopback cố định
                return 200 <= response.status < 300
        except urllib.error.HTTPError as exc:
            return 200 <= exc.code < 300
        except (urllib.error.URLError, TimeoutError, OSError, ValueError):
            return False

    def _server_address(self) -> tuple[str, int] | None:
        parsed = urlparse(self._config.local_base_url)
        if parsed.hostname is None:
            return None
        return parsed.hostname, parsed.port or 8080

    def _try_lazy_start_server(self) -> bool:
        """Khởi động llama-server MỘT LẦN (lười) nếu đủ điều kiện, chờ nạp model
        xong (bounded). Best-effort tuyệt đối: thiếu binary/model/sai runtime ->
        trả ``False``, KHÔNG raise, KHÔNG spawn. CHỈ chạy được verify trên host
        thật (``verified_on_host: NO``)."""

        if self._config.local_runtime != "server":
            return False
        if self._start_attempted:
            return self.health_ok()
        self._start_attempted = True

        binary = self._resolve_binary()
        model_path = self.resolved_model_path
        address = self._server_address()
        if binary is None or model_path is None or address is None:
            return False
        host, port = address

        argv = [
            binary,
            "--host",
            host,
            "--port",
            str(port),
            "-m",
            str(model_path),
            "-c",
            "4096",
        ]
        try:
            subprocess.Popen(  # noqa: S603 - argv tĩnh, shell=False, binary+model đã phân giải
                argv,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
            )
        except OSError:
            return False

        deadline = time.monotonic() + _SERVER_START_TIMEOUT_SECONDS
        while time.monotonic() < deadline:
            if self.health_ok():
                return True
            time.sleep(_SERVER_START_POLL_SECONDS)
        return False

    # ------------------------------------------------------------------
    # Hỏi model
    # ------------------------------------------------------------------
    def ask(self, prompt: str, *, subsystem: str | None, system_prompt: str | None = None) -> str:
        """Hỏi não nội bộ; trả nội dung (chuỗi). Raise ``LocalBackendError``
        cho MỌI tình huống không lấy được câu trả lời hợp lệ — caller rơi về
        KB (bất biến lưới an toàn)."""

        if not self.is_available:
            raise LocalBackendError(self._reason_for_unavailable())

        if not self.health_ok() and not self._try_lazy_start_server():
            raise LocalBackendError(
                "Bộ não AI nội bộ chưa khởi động được (llama-server ở "
                f"{self._config.local_base_url}). Đang dùng KB thay thế."
            )

        effective_system_prompt = system_prompt or _LOCAL_SYSTEM_PROMPT_VI
        user_content = prompt
        if subsystem:
            user_content = f"[subsystem đoán được: {subsystem}]\n{prompt}"

        messages = [
            {"role": "system", "content": effective_system_prompt},
            {"role": "user", "content": user_content},
        ]

        try:
            return post_chat_completion(
                base_url=self._config.local_base_url,
                model=self._config.local_model_name,
                messages=messages,
                timeout=self._config.local_request_timeout_seconds,
                api_key=None,
            )
        except ChatTransportError as exc:
            raise LocalBackendError(self._reason_for_transport(exc)) from exc

    def _reason_for_unavailable(self) -> str:
        reason = self.unavailable_reason
        if reason == _REASON_WEAK_MACHINE:
            return "Máy chưa đủ RAM để chạy AI nội bộ an toàn — đang dùng KB ngoại tuyến."
        if reason == _REASON_NO_BRAIN:
            return "Chưa tải bộ não AI nội bộ — đang dùng KB ngoại tuyến."
        if reason == _REASON_NO_RUNTIME:
            return "Thiếu runtime llama.cpp cho AI nội bộ — đang dùng KB ngoại tuyến."
        return "AI nội bộ đang tắt — đang dùng KB ngoại tuyến."

    @staticmethod
    def _reason_for_transport(exc: ChatTransportError) -> str:
        if exc.kind == "http":
            return f"Bộ não AI nội bộ trả mã lỗi HTTP {exc.http_status}."
        if exc.kind in ("network", "timeout"):
            return (
                "Không kết nối được bộ não AI nội bộ (llama-server chưa chạy xong "
                f"hoặc đang bận): {exc.detail}."
            )
        if exc.kind == "bad_format":
            return "Phản hồi từ bộ não AI nội bộ không đúng định dạng mong đợi."
        return "Bộ não AI nội bộ trả nội dung rỗng."
