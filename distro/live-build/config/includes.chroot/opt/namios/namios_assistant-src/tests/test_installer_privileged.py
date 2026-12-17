#!/usr/bin/env python3
"""Script kiểm chứng ĐỘC LẬP cho đường đi ĐẶC QUYỀN của installer
(``engine/installer.py``) — KHÔNG phụ thuộc pytest (chạy bằng ``python3``
thuần), cùng quy ước ``tests/test_app_catalog.py``.

Chạy (cùng quy ước PYTHONPATH của wrapper ``/usr/bin/namios-assistant``):

    PYTHONPATH=/opt/namios python3 /opt/namios/namios_assistant/tests/test_installer_privileged.py

Việc script này xác nhận (sau khi chuyển cài đặt sang helper đặc quyền để
polkit hiển thị action tiếng Việt TĨNH thay vì dòng lệnh apt thô — sửa lỗi
boot-test "popup điền mật khẩu hiển thị không ổn định"):

1. **Định tuyến qua helper**: mọi cài đặt chạy ``pkexec
   <_PKG_HELPER_PATH> <op> <arg...>`` — ĐÚNG đường dẫn helper cố định (để
   polkit khớp action ``org.namios.assistant.pkg-install``), op đúng
   (``apt-install-pkg`` / ``flatpak-install`` / ``apt-install-deb``), argv
   TĨNH (mỗi tên gói là một phần tử riêng, KHÔNG nối chuỗi/không qua shell).
2. **Bất biến TC-09-02 (no fake success)**: mã thoát helper truyền thẳng về
   ``InstallResult`` — returncode 0 -> success; khác 0 -> thất bại kèm "mã
   lỗi N"; 126 -> "từ chối polkit"; 127 -> "sai mật khẩu". KHÔNG có đường nào
   biến một lần cài lỗi thành "thành công".
3. **Thiếu helper -> lỗi TRUNG THỰC** (không để pkexec trả 127 rồi bị hiểu
   nhầm thành "sai mật khẩu").
4. **``apt-install-deb`` dùng ĐÚNG đường dẫn tệp tạm** do chính module sinh
   (prefix ``namios-assistant-deb-``), KHÔNG có văn bản người dùng trong argv.

Thoát mã 0 nếu mọi kiểm tra PASS, mã 1 nếu có bất kỳ FAIL nào."""

from __future__ import annotations

import sys

from namios_assistant.engine import installer

_FAILURES: list[str] = []

_FAKE_PKEXEC = "/usr/bin/pkexec"
_FAKE_HELPER = installer._PKG_HELPER_PATH


def _check(label: str, condition: bool, detail: str = "") -> None:
    status = "PASS" if condition else "FAIL"
    suffix = f" — {detail}" if detail and not condition else ""
    print(f"[{status}] {label}{suffix}")
    if not condition:
        _FAILURES.append(label)


class _FakeProc:
    """Giả lập ``namios_security.CompletedProc`` ở mức ``_run_privileged`` cần
    (returncode/stdout/stderr) — KHÔNG gọi subprocess thật."""

    def __init__(self, returncode: int, stdout: bytes = b"", stderr: bytes = b"") -> None:
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = stderr
        self.argv = ()


class _Harness:
    """Thay các seam của installer bằng bản giả để quan sát argv + mã thoát,
    KHÔNG chạm pkexec/apt-get/flatpak thật. Khôi phục nguyên trạng khi thoát."""

    def __init__(self, *, returncode: int = 0, helper: str | None = _FAKE_HELPER) -> None:
        self.returncode = returncode
        self.helper = helper
        self.captured: list[str] = []
        self._orig: dict[str, object] = {}

    def __enter__(self) -> "_Harness":
        self._orig = {
            "_which": installer._which,
            "_resolve_pkg_helper": installer._resolve_pkg_helper,
            "run_argv": installer.run_argv,
            "_download_to_file": installer._download_to_file,
            "_looks_like_deb": installer._looks_like_deb,
        }

        def fake_which(name: str) -> str | None:
            return {"pkexec": _FAKE_PKEXEC, "apt-get": "/usr/bin/apt-get", "flatpak": "/usr/bin/flatpak"}.get(name)

        def fake_resolve_helper() -> str | None:
            return self.helper

        def fake_run_argv(argv, *, timeout, env=None):  # noqa: ANN001 - khớp chữ ký run_argv
            self.captured = list(argv)
            return _FakeProc(self.returncode, stdout=b"ok", stderr=b"")

        installer._which = fake_which  # type: ignore[assignment]
        installer._resolve_pkg_helper = fake_resolve_helper  # type: ignore[assignment]
        installer.run_argv = fake_run_argv  # type: ignore[assignment]
        # Cho nhánh .deb: "tải xong" (None) + "là .deb hợp lệ" (True), để đi
        # thẳng tới bước _run_privileged mà không cần mạng/tệp thật.
        installer._download_to_file = lambda url, dest, *, verify_domain: None  # type: ignore[assignment]
        installer._looks_like_deb = lambda path: True  # type: ignore[assignment]
        return self

    def __exit__(self, *exc: object) -> None:
        for name, value in self._orig.items():
            setattr(installer, name, value)


# ---------------------------------------------------------------------------
# 1) Định tuyến qua helper cố định + op/argv tĩnh.
# ---------------------------------------------------------------------------
def _test_routing() -> None:
    print("\n== Privileged routing through fixed helper ==")

    _check(
        "_PKG_HELPER_PATH is the fixed absolute path polkit action pins",
        installer._PKG_HELPER_PATH == "/usr/libexec/namios/namios-pkg-helper",
        detail=installer._PKG_HELPER_PATH,
    )

    with _Harness(returncode=0) as h:
        result = installer.install_package(method="apt", package_id="telegram-desktop")
    _check(
        "install_package(apt) -> pkexec <helper> apt-install-pkg telegram-desktop",
        h.captured == [_FAKE_PKEXEC, _FAKE_HELPER, "apt-install-pkg", "telegram-desktop"]
        and result.success is True,
        detail=repr(h.captured),
    )

    with _Harness(returncode=0) as h:
        installer.install_package(method="apt", package_id="python3-dev python3-venv")
    _check(
        "install_package(apt) multi-pkg -> each package a SEPARATE argv element (no shell join)",
        h.captured == [_FAKE_PKEXEC, _FAKE_HELPER, "apt-install-pkg", "python3-dev", "python3-venv"],
        detail=repr(h.captured),
    )

    with _Harness(returncode=0) as h:
        installer.install_package(method="flatpak", package_id="io.dbeaver.DBeaverCommunity")
    _check(
        "install_package(flatpak) -> pkexec <helper> flatpak-install io.dbeaver.DBeaverCommunity",
        h.captured == [_FAKE_PKEXEC, _FAKE_HELPER, "flatpak-install", "io.dbeaver.DBeaverCommunity"],
        detail=repr(h.captured),
    )

    with _Harness(returncode=0) as h:
        installer.install_package(method="bogus", package_id="x")
    _check(
        "install_package(unknown method) -> error, NEVER touches pkexec",
        h.captured == [],
    )


# ---------------------------------------------------------------------------
# 2) TC-09-02 — mã thoát helper truyền thẳng (no fake success).
# ---------------------------------------------------------------------------
def _test_returncode_honesty() -> None:
    print("\n== Return-code honesty (TC-09-02 preserved) ==")

    with _Harness(returncode=0) as h:
        ok = installer.install_package(method="apt", package_id="firefox-esr")
    _check("returncode 0 -> InstallResult.success True", ok.success is True, detail=repr(ok))

    with _Harness(returncode=100) as h:
        fail = installer.install_package(method="apt", package_id="firefox-esr")
    _check(
        "returncode 100 (apt error) -> success False + 'mã lỗi 100' surfaced",
        fail.success is False and "mã lỗi 100" in fail.message,
        detail=repr(fail),
    )

    with _Harness(returncode=126) as h:
        declined = installer.install_package(method="apt", package_id="firefox-esr")
    _check(
        "returncode 126 -> success False + 'từ chối' (polkit dismissed)",
        declined.success is False and "từ chối" in declined.message,
        detail=repr(declined),
    )

    with _Harness(returncode=127) as h:
        badpw = installer.install_package(method="apt", package_id="firefox-esr")
    _check(
        "returncode 127 -> success False + 'Sai mật khẩu'",
        badpw.success is False and "Sai mật khẩu" in badpw.message,
        detail=repr(badpw),
    )


# ---------------------------------------------------------------------------
# 3) Thiếu helper -> lỗi trung thực, KHÔNG gọi pkexec.
# ---------------------------------------------------------------------------
def _test_missing_helper() -> None:
    print("\n== Missing helper -> honest error (no misread 127) ==")

    with _Harness(returncode=0, helper=None) as h:
        result = installer.install_package(method="apt", package_id="firefox-esr")
    _check(
        "helper absent -> success False + names the helper path, pkexec NOT invoked",
        result.success is False
        and installer._PKG_HELPER_PATH in result.message
        and h.captured == [],
        detail=repr(result),
    )


# ---------------------------------------------------------------------------
# 4) .deb routing: op apt-install-deb + đường dẫn tệp tạm do module sinh.
# ---------------------------------------------------------------------------
def _test_deb_routing() -> None:
    print("\n== .deb install routing (tempfile path, not user text) ==")

    with _Harness(returncode=0) as h:
        result = installer.install_deb_from_url(
            "https://zoom.us/client/latest/zoom_amd64.deb", "zoom.us"
        )
    ok_shape = (
        len(h.captured) == 4
        and h.captured[0] == _FAKE_PKEXEC
        and h.captured[1] == _FAKE_HELPER
        and h.captured[2] == "apt-install-deb"
    )
    _check(
        "install_deb_from_url -> pkexec <helper> apt-install-deb <tempfile>",
        ok_shape and result.success is True,
        detail=repr(h.captured),
    )
    _check(
        "install_deb_from_url: .deb arg is a module-generated temp path (namios-assistant-deb- prefix)",
        ok_shape and "namios-assistant-deb-" in h.captured[3] and h.captured[3].endswith(".deb"),
        detail=repr(h.captured[3] if ok_shape else None),
    )

    with _Harness(returncode=0) as h:
        rejected = installer.install_deb_from_url("http://zoom.us/x.deb", "zoom.us")
    _check(
        "install_deb_from_url: http:// rejected BEFORE any pkexec (domain-pin unchanged)",
        rejected.success is False and h.captured == [],
        detail=repr(rejected),
    )


def main() -> int:
    _test_routing()
    _test_returncode_honesty()
    _test_missing_helper()
    _test_deb_routing()

    print("\n== Summary ==")
    if _FAILURES:
        print(f"FAIL — {len(_FAILURES)} check(s) failed:")
        for failure in _FAILURES:
            print(f"  - {failure}")
        return 1

    print("PASS — privileged install routes through the NaMiOS pkg helper with honest exit codes.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
