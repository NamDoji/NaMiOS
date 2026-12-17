#!/usr/bin/env python3
"""Script kiểm chứng ĐỘC LẬP cho BACKEND AI NỘI BỘ (``engine/local_backend.py``
+ ``engine/hardware.py`` + ``engine/brain_download.py`` + ``engine/openai_chat.py``
+ thứ tự chọn backend trong ``engine/backend.py``) — KHÔNG phụ thuộc pytest
(chạy bằng ``python3`` thuần), cùng quy ước ``tests/test_app_catalog.py``.

Chạy:

    PYTHONPATH=/opt/namios python3 /opt/namios/namios_assistant/tests/test_local_backend.py

Những việc script này xác nhận (TẤT CẢ chạy được KHÔNG cần model/binary thật
— bất biến "hạ cấp sạch"):

1. **Phân tầng phần cứng** THUẦN: <8 GB -> T0 (chỉ KB); 8–<16 GB -> T1 (1.7B);
   ≥16 GB -> T2 (4B); ``/proc/meminfo`` không đọc được -> T0 (an toàn).
2. **Verify tải não** (tái dùng khuôn installer): magic GGUF nhận/từ chối;
   sha256 hex hợp lệ; sha256 khớp/lệch; domain-pin https:// qua
   ``is_official_https_url``; spec CHƯA chốt sha256 -> TỪ CHỐI tải (fail-closed).
3. **Hạ cấp sạch**: không model -> ``is_available=False`` + ``unavailable_reason``
   đúng; ``ask`` khi chưa sẵn sàng chỉ ``raise LocalBackendError`` (không treo,
   không đụng mạng). Công tắc bật/tắt + auto theo tier.
4. **Thứ tự local -> online -> KB** (privacy-first): local_first ưu tiên local
   khi sẵn sàng; dùng online khi local không sẵn sàng; KB khi không có gì; LỖI
   local -> rơi THẲNG về KB (KHÔNG âm thầm gửi online). Đảo thành online_first.
5. **Bất biến an toàn**: (a) system prompt não nội bộ CẤM in lệnh để tự chạy;
   (b) ý định cài đặt/tác vụ KHÔNG BAO GIỜ đi qua model (local lẫn online) —
   nút hành động chỉ từ catalog tĩnh; (c) câu trả lời từ model KHÔNG tự sinh
   install_plan/task_plan.
6. **Transport dùng CHUNG**: ``local_backend`` và ``online_backend`` gọi ĐÚNG
   một ``post_chat_completion`` (``engine/openai_chat.py``); local KHÔNG gửi
   header ``Authorization`` (loopback không cần khoá), online có.

Thoát mã 0 nếu mọi kiểm tra PASS, mã 1 nếu có bất kỳ FAIL nào."""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

from namios_assistant.config import AssistantConfig
from namios_assistant.engine import backend as backend_mod
from namios_assistant.engine import brain_download, hardware, local_backend, online_backend
from namios_assistant.engine import openai_chat
from namios_assistant.engine.backend import AssistantEngine
from namios_assistant.engine.hardware import HardwareInfo
from namios_assistant.engine.local_backend import LocalBackendError, LocalLlmBackend

_FAILURES: list[str] = []

_GIB = 1024**3


def _check(label: str, condition: bool, detail: str = "") -> None:
    status = "PASS" if condition else "FAIL"
    suffix = f" — {detail}" if detail and not condition else ""
    print(f"[{status}] {label}{suffix}")
    if not condition:
        _FAILURES.append(label)


def _base_config(**overrides) -> AssistantConfig:
    """Config tối thiểu — online CHƯA cấu hình; ghi đè field tuỳ test."""

    fields = dict(
        api_key=None,
        model=None,
        base_url=None,
        request_timeout_seconds=20.0,
    )
    fields.update(overrides)
    return AssistantConfig(**fields)


def _hw(ram_bytes: int | None, tier: str) -> HardwareInfo:
    return HardwareInfo(
        total_ram_bytes=ram_bytes,
        cpu_count=4,
        tier=tier,  # type: ignore[arg-type]
        recommended_model_label=None,
    )


def _write_gguf(path: Path) -> None:
    path.write_bytes(b"GGUF" + b"\x03\x00\x00\x00" + b"namios-test-model")


# ---------------------------------------------------------------------------
# 1) Phân tầng phần cứng (THUẦN).
# ---------------------------------------------------------------------------
def _test_hardware_tiers() -> None:
    print("\n== Hardware tiering (RAM -> tier, pure) ==")

    _check("None RAM (meminfo unreadable) -> T0", hardware.tier_for_ram(None) == "T0")
    _check("4 GB -> T0 (KB-only)", hardware.tier_for_ram(4 * _GIB) == "T0")
    _check("8 GB -> T1 (1.7B)", hardware.tier_for_ram(8 * _GIB) == "T1")
    _check("12 GB -> T1 (1.7B)", hardware.tier_for_ram(12 * _GIB) == "T1")
    _check("16 GB -> T2 (4B)", hardware.tier_for_ram(16 * _GIB) == "T2")
    _check("32 GB -> T2 (4B)", hardware.tier_for_ram(32 * _GIB) == "T2")

    _check(
        "local_ai_supported False at T0",
        hardware.local_ai_supported(_hw(4 * _GIB, "T0")) is False,
    )
    _check(
        "local_ai_supported True at T1",
        hardware.local_ai_supported(_hw(8 * _GIB, "T1")) is True,
    )
    # probe_total_ram_bytes không được raise dù chạy ở đâu.
    try:
        hardware.probe_total_ram_bytes()
        hardware.detect_hardware()
        ok = True
    except Exception as exc:  # noqa: BLE001
        ok = False
        print(f"   detail: probe raised {exc!r}")
    _check("probe_total_ram_bytes/detect_hardware never raise", ok)


# ---------------------------------------------------------------------------
# 2) Verify tải não (magic GGUF + sha256 + domain-pin).
# ---------------------------------------------------------------------------
def _test_brain_verify() -> None:
    print("\n== Brain download verification (GGUF magic + sha256 + domain-pin) ==")

    with tempfile.TemporaryDirectory() as tmp:
        tmpdir = Path(tmp)
        good = tmpdir / "model.gguf"
        _write_gguf(good)
        bad = tmpdir / "notmodel.bin"
        bad.write_bytes(b"\x7fELF not a gguf at all")

        _check("looks_like_gguf: real GGUF magic accepted", brain_download.looks_like_gguf(good) is True)
        _check("looks_like_gguf: non-GGUF rejected", brain_download.looks_like_gguf(bad) is False)
        _check(
            "looks_like_gguf: missing file -> False (no raise)",
            brain_download.looks_like_gguf(tmpdir / "nope.gguf") is False,
        )

        real_sha = brain_download.sha256_file(good)
        _check("sha256_file returns 64-hex", brain_download.is_valid_sha256_hex(real_sha))
        _check("is_valid_sha256_hex: None rejected", brain_download.is_valid_sha256_hex(None) is False)
        _check("is_valid_sha256_hex: short rejected", brain_download.is_valid_sha256_hex("abc") is False)
        _check(
            "is_valid_sha256_hex: non-hex rejected",
            brain_download.is_valid_sha256_hex("z" * 64) is False,
        )

        matched = brain_download.verify_gguf_file(good, expected_sha256=real_sha)
        _check("verify_gguf_file: magic+matching sha256 -> success", matched.success and matched.path == good)

        mismatched = brain_download.verify_gguf_file(good, expected_sha256="a" * 64)
        _check(
            "verify_gguf_file: sha256 mismatch -> refuse",
            mismatched.success is False and "sha256" in mismatched.message.lower(),
            detail=mismatched.message,
        )

        unpinned = brain_download.verify_gguf_file(good, expected_sha256=None)
        _check(
            "verify_gguf_file: sha256 chưa chốt (None) -> refuse (fail-closed)",
            unpinned.success is False,
            detail=unpinned.message,
        )

        non_gguf = brain_download.verify_gguf_file(bad, expected_sha256=real_sha)
        _check(
            "verify_gguf_file: non-GGUF file -> refuse on magic",
            non_gguf.success is False and "GGUF" in non_gguf.message,
            detail=non_gguf.message,
        )

    # Domain-pin + spec catalog (không mạng).
    specs = brain_download.available_brain_specs()
    _check("available_brain_specs returns the curated models", len(specs) >= 2)
    _check(
        "every brain spec is https:// on its pinned official domain (Apache-2.0)",
        all(
            s.url.startswith("https://")
            and brain_download.is_official_https_url(s.url, s.verify_domain)
            and s.license == "Apache-2.0"
            for s in specs
        ),
    )
    _check(
        "brain_spec_for_tier: T1 -> 1.7B, T2 -> 4B, T0 -> None",
        brain_download.brain_spec_for_tier("T1").model_id == "qwen3-1.7b"
        and brain_download.brain_spec_for_tier("T2").model_id == "qwen3-4b"
        and brain_download.brain_spec_for_tier("T0") is None,
    )

    # download_brain: spec CHƯA chốt sha256 -> từ chối NGAY, không tải gì.
    with tempfile.TemporaryDirectory() as tmp:
        spec = specs[0]
        res = brain_download.download_brain(spec, brain_dir=Path(tmp))
        _check(
            "download_brain: unpinned sha256 spec refused before any network",
            res.success is False and res.path is None and "sha256" in res.message.lower(),
            detail=res.message,
        )
        # Spec https bị đổi sang http:// -> từ chối ở domain-pin (giả định có sha256).
        import dataclasses

        http_spec = dataclasses.replace(
            spec, url=spec.url.replace("https://", "http://"), sha256="a" * 64
        )
        res2 = brain_download.download_brain(http_spec, brain_dir=Path(tmp))
        _check(
            "download_brain: http:// spec refused at domain-pin",
            res2.success is False and res2.path is None,
            detail=res2.message,
        )


# ---------------------------------------------------------------------------
# 3) Hạ cấp sạch + công tắc + lý do.
# ---------------------------------------------------------------------------
def _test_local_availability() -> None:
    print("\n== Local backend availability + graceful degrade ==")

    with tempfile.TemporaryDirectory() as tmp:
        model = Path(tmp) / "brain.gguf"
        _write_gguf(model)

        # (a) Không model (local_model_path trỏ file không tồn tại) -> no_brain.
        cfg = _base_config(
            local_enabled=True,
            local_model_path=str(Path(tmp) / "missing.gguf"),
            local_binary_path="/bin/true",
        )
        be = LocalLlmBackend(cfg, hardware=_hw(16 * _GIB, "T2"))
        _check(
            "no model file -> is_available False + reason no_brain",
            be.is_available is False and be.unavailable_reason == "local_no_brain",
            detail=str(be.unavailable_reason),
        )

        # ask() khi chưa sẵn sàng: CHỈ raise LocalBackendError (không treo).
        try:
            be.ask("lỗi gì đó", subsystem=None)
            raised = False
            msg = ""
        except LocalBackendError as exc:
            raised = True
            msg = str(exc)
        except Exception as exc:  # noqa: BLE001
            raised = False
            msg = f"sai loại lỗi: {exc!r}"
        _check(
            "ask() when unavailable -> raises LocalBackendError (KB fallback), no hang",
            raised and "KB" in msg,
            detail=msg,
        )

        # (b) Máy yếu + auto -> weak_machine (dù có model+binary).
        cfg_weak = _base_config(
            local_enabled=None, local_model_path=str(model), local_binary_path="/bin/true"
        )
        be_weak = LocalLlmBackend(cfg_weak, hardware=_hw(4 * _GIB, "T0"))
        _check(
            "weak machine (auto) -> is_available False + reason weak_machine",
            be_weak.is_available is False and be_weak.unavailable_reason == "local_weak_machine",
            detail=str(be_weak.unavailable_reason),
        )

        # (c) Tắt tường minh -> disabled.
        cfg_off = _base_config(
            local_enabled=False, local_model_path=str(model), local_binary_path="/bin/true"
        )
        be_off = LocalLlmBackend(cfg_off, hardware=_hw(16 * _GIB, "T2"))
        _check(
            "explicitly disabled -> is_available False + reason disabled",
            be_off.is_available is False and be_off.unavailable_reason == "local_disabled",
            detail=str(be_off.unavailable_reason),
        )

        # (d) Thiếu runtime (binary cấu hình không tồn tại) -> no_runtime.
        cfg_nort = _base_config(
            local_enabled=True,
            local_model_path=str(model),
            local_binary_path="/nonexistent/llama-server",
        )
        be_nort = LocalLlmBackend(cfg_nort, hardware=_hw(16 * _GIB, "T2"))
        _check(
            "missing runtime binary -> is_available False + reason no_runtime",
            be_nort.is_available is False and be_nort.unavailable_reason == "local_no_runtime",
            detail=str(be_nort.unavailable_reason),
        )

        # (e) Đủ điều kiện (model + binary thật + bật) -> is_available True, reason None.
        cfg_ok = _base_config(
            local_enabled=True, local_model_path=str(model), local_binary_path="/bin/true"
        )
        be_ok = LocalLlmBackend(cfg_ok, hardware=_hw(16 * _GIB, "T2"))
        _check(
            "model + runtime + enabled -> is_available True, reason None, label set",
            be_ok.is_available is True
            and be_ok.unavailable_reason is None
            and be_ok.model_label == "brain.gguf",
            detail=f"avail={be_ok.is_available} reason={be_ok.unavailable_reason} label={be_ok.model_label}",
        )

        # health_ok phải best-effort (không raise) khi không có server.
        try:
            hv = be_ok.health_ok()
            ok = hv is False
        except Exception as exc:  # noqa: BLE001
            ok = False
            print(f"   detail: health_ok raised {exc!r}")
        _check("health_ok: no server -> False (best-effort, no raise)", ok)


# ---------------------------------------------------------------------------
# Fakes cho thứ tự backend.
# ---------------------------------------------------------------------------
class _FakeLocal:
    def __init__(self, *, available: bool, answer: str | None = "LOCAL_ANSWER", error: bool = False):
        self._available = available
        self._answer = answer
        self._error = error
        self.calls = 0
        self.model_label = "fake-local-1.7b"
        self.unavailable_reason = None if available else "local_no_brain"

    @property
    def is_available(self) -> bool:
        return self._available

    def ask(self, prompt: str, *, subsystem, system_prompt=None) -> str:
        self.calls += 1
        if self._error:
            raise LocalBackendError("giả lập lỗi não nội bộ — KB thay thế")
        assert self._answer is not None
        return self._answer


class _FakeOnline:
    def __init__(self, *, configured: bool, answer: str = "ONLINE_ANSWER", error: bool = False):
        self._configured = configured
        self._answer = answer
        self._error = error
        self.calls = 0

    @property
    def is_configured(self) -> bool:
        return self._configured

    def ask(self, prompt: str, *, subsystem, system_prompt=None) -> str:
        self.calls += 1
        if self._error:
            raise online_backend.OnlineBackendError("giả lập lỗi online")
        return self._answer


# Input KHÔNG phải ý định cài đặt/tác vụ (tránh mọi từ khoá catalog/task như
# "thông báo"/"khởi động"/"cài"…) -> đi tới nhánh chọn "bộ não free-text".
_FREE_TEXT = "error: libfoo.so.6 cannot open shared object file"
# Input ý định cài đặt -> phải đi catalog tĩnh, KHÔNG qua bất kỳ model nào.
_INSTALL_TEXT = "cài giúp tôi zoom"


def _engine(cfg: AssistantConfig, local: _FakeLocal, online: _FakeOnline) -> AssistantEngine:
    return AssistantEngine(config=cfg, online_backend=online, local_backend=local)  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# 4) Thứ tự local -> online -> KB.
# ---------------------------------------------------------------------------
def _test_backend_ordering() -> None:
    print("\n== Backend priority order (local -> online -> KB, privacy-first) ==")

    # local sẵn sàng + online cấu hình, local_first -> DÙNG LOCAL, online KHÔNG bị gọi.
    local = _FakeLocal(available=True)
    online = _FakeOnline(configured=True)
    ans = _engine(_base_config(backend_priority="local_first"), local, online).ask(_FREE_TEXT)
    _check(
        "local_first + both ready -> source local_llm, online NOT called (privacy)",
        ans.source == "local_llm" and online.calls == 0 and local.calls == 1,
        detail=f"source={ans.source} local.calls={local.calls} online.calls={online.calls}",
    )
    _check("local answer carries honest note mentioning NỘI BỘ/local", "NỘI BỘ" in ans.note or "LOCAL" in ans.note)

    # local KHÔNG sẵn sàng + online cấu hình -> DÙNG ONLINE.
    local2 = _FakeLocal(available=False)
    online2 = _FakeOnline(configured=True)
    ans2 = _engine(_base_config(), local2, online2).ask(_FREE_TEXT)
    _check(
        "local unavailable -> falls to online",
        ans2.source == "online_llm" and online2.calls == 1 and local2.calls == 0,
        detail=f"source={ans2.source}",
    )

    # không có gì -> KB.
    local3 = _FakeLocal(available=False)
    online3 = _FakeOnline(configured=False)
    ans3 = _engine(_base_config(), local3, online3).ask(_FREE_TEXT)
    _check(
        "neither ready -> offline KB",
        ans3.source == "offline_kb" and online3.calls == 0 and local3.calls == 0,
        detail=f"source={ans3.source}",
    )

    # LỖI local -> rơi THẲNG về KB, KHÔNG âm thầm gửi online (privacy).
    local4 = _FakeLocal(available=True, error=True)
    online4 = _FakeOnline(configured=True)
    ans4 = _engine(_base_config(backend_priority="local_first"), local4, online4).ask(_FREE_TEXT)
    _check(
        "local error -> KB fallback, online NOT silently used",
        ans4.source == "offline_kb" and online4.calls == 0 and local4.calls == 1,
        detail=f"source={ans4.source} online.calls={online4.calls}",
    )

    # online_first đảo thứ tự: online được ưu tiên kể cả khi local sẵn sàng.
    local5 = _FakeLocal(available=True)
    online5 = _FakeOnline(configured=True)
    ans5 = _engine(_base_config(backend_priority="online_first"), local5, online5).ask(_FREE_TEXT)
    _check(
        "online_first + both ready -> source online_llm, local NOT called",
        ans5.source == "online_llm" and local5.calls == 0 and online5.calls == 1,
        detail=f"source={ans5.source}",
    )


# ---------------------------------------------------------------------------
# 5) Bất biến an toàn.
# ---------------------------------------------------------------------------
def _test_safety_invariants() -> None:
    print("\n== Safety invariants (no fabricated commands / no model for actions) ==")

    prompt = local_backend._LOCAL_SYSTEM_PROMPT_VI
    _check(
        "local system prompt forbids emitting runnable commands",
        ("KHÔNG in ra lệnh" in prompt) and ("nút" in prompt.lower() or "NÚT" in prompt),
        detail=prompt[:80],
    )

    # Ý định cài đặt: catalog TĨNH xử lý -> KHÔNG model nào (local/online) bị gọi,
    # và install_plan đến từ catalog chứ không từ model.
    local = _FakeLocal(available=True)
    online = _FakeOnline(configured=True)
    ans = _engine(_base_config(backend_priority="local_first"), local, online).ask(_INSTALL_TEXT)
    _check(
        "install intent NEVER reaches any model (local+online uncalled)",
        local.calls == 0 and online.calls == 0,
        detail=f"local.calls={local.calls} online.calls={online.calls}",
    )
    _check(
        "install intent -> static catalog install_plan present, source offline_kb",
        ans.install_plan is not None and ans.source == "offline_kb",
        detail=f"source={ans.source} plan={ans.install_plan is not None}",
    )

    # Câu trả lời từ model local KHÔNG tự sinh install_plan/task_plan.
    local2 = _FakeLocal(available=True)
    online2 = _FakeOnline(configured=False)
    ans2 = _engine(_base_config(), local2, online2).ask(_FREE_TEXT)
    _check(
        "model answer carries NO install_plan/task_plan (actions stay static)",
        ans2.source == "local_llm" and ans2.install_plan is None and ans2.task_plan is None,
        detail=f"source={ans2.source}",
    )


# ---------------------------------------------------------------------------
# 6) Transport dùng chung + no-auth cho local.
# ---------------------------------------------------------------------------
def _test_shared_transport() -> None:
    print("\n== Shared OpenAI transport (one helper, local sends no Authorization) ==")

    _check(
        "local_backend + online_backend reuse the SAME post_chat_completion",
        local_backend.post_chat_completion is openai_chat.post_chat_completion
        and online_backend.post_chat_completion is openai_chat.post_chat_completion,
    )

    captured: dict[str, object] = {}

    class _FakeResp:
        status = 200

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def read(self, _n=None):
            return b'{"choices":[{"message":{"content":"xin chao"}}]}'

    def fake_urlopen(request, timeout=None):  # noqa: ANN001
        captured["url"] = request.full_url
        captured["has_auth"] = request.has_header("Authorization")
        captured["body"] = request.data
        return _FakeResp()

    orig = openai_chat.urllib.request.urlopen
    openai_chat.urllib.request.urlopen = fake_urlopen  # type: ignore[assignment]
    try:
        out_local = openai_chat.post_chat_completion(
            base_url="http://127.0.0.1:8080",
            model="qwen3-local",
            messages=[{"role": "user", "content": "hi"}],
            timeout=5.0,
            api_key=None,
        )
        _check("transport returns parsed content", out_local == "xin chao")
        _check(
            "local call hits /chat/completions on loopback",
            captured.get("url") == "http://127.0.0.1:8080/chat/completions",
            detail=str(captured.get("url")),
        )
        _check("local call sends NO Authorization header", captured.get("has_auth") is False)

        openai_chat.post_chat_completion(
            base_url="https://api.example.com/v1",
            model="gpt-x",
            messages=[{"role": "user", "content": "hi"}],
            timeout=5.0,
            api_key="secret-key",
        )
        _check("online call (api_key set) DOES send Authorization header", captured.get("has_auth") is True)
    finally:
        openai_chat.urllib.request.urlopen = orig  # type: ignore[assignment]

    # Ánh xạ lỗi transport -> LocalBackendError nói "não nội bộ".
    err = local_backend.LocalLlmBackend._reason_for_transport(
        openai_chat.ChatTransportError(kind="network", detail="connection refused")
    )
    _check("transport network error -> local message mentions nội bộ", "nội bộ" in err.lower())


def main() -> int:
    _test_hardware_tiers()
    _test_brain_verify()
    _test_local_availability()
    _test_backend_ordering()
    _test_safety_invariants()
    _test_shared_transport()

    print("\n== Summary ==")
    if _FAILURES:
        print(f"FAIL — {len(_FAILURES)} check(s) failed:")
        for failure in _FAILURES:
            print(f"  - {failure}")
        return 1
    print("PASS — local AI backend degrades cleanly, verifies downloads, and keeps the honest local->online->KB order.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
