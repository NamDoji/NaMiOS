"""Transport HTTP DÙNG CHUNG cho giao thức "OpenAI chat completions"
(``POST {base_url}/chat/completions``) — tách ra từ ``online_backend.py`` để
BACKEND TRỰC TUYẾN (``OnlineLlmBackend``, trỏ ra Internet, có ``api_key``) và
BACKEND NỘI BỘ (``LocalLlmBackend``, trỏ ``http://127.0.0.1:<port>`` tới
``llama-server``) DÙNG CHUNG đúng một đường HTTP đã kiểm chứng, thay vì mỗi
nơi viết lại một ``urllib`` riêng (nguồn lỗi/khác biệt an toàn).

Chỉ dùng thư viện chuẩn (``urllib``) — GIỮ nguyên tắc "urllib thuần, KHÔNG
thêm phụ thuộc pip" của ``online_backend`` gốc. ``llama-server`` của llama.cpp
expose đúng hình dạng ``/chat/completions`` này nên cùng một hàm nói chuyện
được với cả hai, chỉ khác ``base_url`` (và local không cần ``api_key``).

AN TOÀN (bất biến giữ nguyên từ ``online_backend`` gốc): đây là MỘT lệnh gọi
HTTP lấy dữ liệu JSON tới ``base_url`` do caller (config operator / loopback
cố định) quyết định — KHÔNG phải ``curl|bash``, KHÔNG ``eval``, KHÔNG BAO GIỜ
thực thi nội dung trả về; phản hồi CHỈ được đọc như VĂN BẢN
(``choices[0].message.content``) để hiển thị. Hàm này KHÔNG tự redact/log —
caller chịu trách nhiệm redact ``detail`` trước khi hiển thị/ghi log (giống
``AssistantEngine`` vẫn làm với ``OnlineBackendError``)."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any, Literal

__all__ = ["ChatTransportError", "post_chat_completion"]

#: Chặn đọc phản hồi vô hạn (phòng server trả về một luồng khổng lồ/kẹt) —
#: 2 MB đủ rộng cho một câu trả lời chat text, không hợp lý để lớn hơn nhiều
#: (giữ nguyên hằng số của ``online_backend`` gốc).
_MAX_RESPONSE_BYTES = 2_000_000

#: Phân LOẠI lỗi transport (độc lập ngôn ngữ) — mỗi backend tự DỊCH sang câu
#: tiếng Việt/Anh phù hợp ngữ cảnh của nó ("API trực tuyến…" vs "não nội
#: bộ…"), nên thông điệp người dùng đọc vẫn trung thực theo đúng backend đang
#: dùng mà không phải nhân đôi logic HTTP.
ChatErrorKind = Literal["http", "network", "timeout", "bad_format", "empty"]


@dataclass
class ChatTransportError(Exception):
    """Lỗi tầng transport — ``kind`` để caller ánh xạ sang thông điệp của
    riêng mình; ``detail`` là mô tả kỹ thuật CHƯA redact (caller redact trước
    khi hiển thị). ``http_status`` chỉ có khi ``kind == "http"``."""

    kind: ChatErrorKind
    detail: str
    http_status: int | None = None

    def __str__(self) -> str:  # pragma: no cover - cosmetic
        return self.detail


def post_chat_completion(
    *,
    base_url: str,
    model: str,
    messages: list[dict[str, str]],
    timeout: float,
    api_key: str | None = None,
    temperature: float = 0.2,
) -> str:
    """POST ``messages`` tới ``{base_url}/chat/completions`` và trả về nội
    dung trả lời (chuỗi đã ``strip``). Raise ``ChatTransportError`` cho MỌI
    tình huống không lấy được câu trả lời hợp lệ (lỗi HTTP/mạng/timeout/phản
    hồi sai định dạng/nội dung rỗng).

    ``api_key`` ``None``/rỗng ⇒ KHÔNG gửi header ``Authorization`` (llama-server
    loopback không cần khoá — gửi một khoá giả chỉ gây hiểu nhầm)."""

    payload: dict[str, Any] = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
    }

    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    url = base_url.rstrip("/") + "/chat/completions"
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        method="POST",
        headers=headers,
    )

    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:  # noqa: S310 - base_url do caller kiểm soát (config operator / loopback cố định)
            raw = response.read(_MAX_RESPONSE_BYTES)
    except urllib.error.HTTPError as exc:
        raise ChatTransportError(
            kind="http", detail=f"HTTP {exc.code}", http_status=exc.code
        ) from exc
    except urllib.error.URLError as exc:
        raise ChatTransportError(kind="network", detail=str(exc.reason)) from exc
    except TimeoutError as exc:
        raise ChatTransportError(kind="timeout", detail="timeout") from exc

    try:
        parsed = json.loads(raw)
        content = parsed["choices"][0]["message"]["content"]
    except (json.JSONDecodeError, KeyError, IndexError, TypeError) as exc:
        raise ChatTransportError(
            kind="bad_format",
            detail="phản hồi không đúng dạng choices[0].message.content",
        ) from exc

    if not isinstance(content, str) or not content.strip():
        raise ChatTransportError(kind="empty", detail="nội dung rỗng")

    return content.strip()
