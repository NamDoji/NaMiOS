#!/usr/bin/env python3
# verified_on_host: NO
"""Kiểm chứng catalog i18n của app Dọn dẹp (``namios_dondep._i18n``) — KHÔNG
cần pytest/PySide6. Xác nhận:

1. Hai catalog VI/EN có ĐÚNG CÙNG tập khoá (không khoá nào thiếu một ngôn ngữ).
2. Mọi giá trị đều là chuỗi KHÔNG rỗng (không có bản dịch trống).
3. MỌI khoá i18n mà ``ui.py`` tham chiếu tới ĐỀU tồn tại trong catalog —
   quét trực tiếp mã nguồn ``ui.py`` để tránh "dịch thiếu một nút" lọt lưới.

Thoát mã 0 nếu PASS, 1 nếu có FAIL."""

from __future__ import annotations

import re
import sys
from pathlib import Path

from namios_dondep import _i18n

_failures: list[str] = []


def check(label: str, condition: bool) -> None:
    status = "PASS" if condition else "FAIL"
    print(f"  [{status}] {label}")
    if not condition:
        _failures.append(label)


def test_parity() -> None:
    print("parity VI/EN:")
    vi_keys = set(_i18n._VI)
    en_keys = set(_i18n._EN)
    check("cùng tập khoá VI==EN", vi_keys == en_keys)
    missing_en = vi_keys - en_keys
    missing_vi = en_keys - vi_keys
    if missing_en:
        print(f"    thiếu ở EN: {sorted(missing_en)}")
    if missing_vi:
        print(f"    thiếu ở VI: {sorted(missing_vi)}")
    all_nonempty = all(isinstance(v, str) and v.strip() for v in _i18n._VI.values()) and all(
        isinstance(v, str) and v.strip() for v in _i18n._EN.values()
    )
    check("mọi giá trị là chuỗi không rỗng", all_nonempty)


def test_ui_keys_present() -> None:
    print("khoá ui.py đều có trong catalog:")
    ui_path = Path(__file__).resolve().parent.parent / "ui.py"
    try:
        source = ui_path.read_text(encoding="utf-8")
    except OSError as exc:
        check(f"đọc được ui.py ({exc})", False)
        return
    referenced = set(re.findall(r't\(\s*"([a-z0-9_.]+)"', source))
    # Chỉ xét các khoá thuộc catalog Dọn dẹp (bỏ qua nếu có khoá common khác).
    dondep_keys = {k for k in referenced if k.startswith("dondep.")}
    check("tìm thấy khoá dondep.* trong ui.py", len(dondep_keys) > 0)
    catalog = set(_i18n._VI)
    missing = sorted(dondep_keys - catalog)
    if missing:
        print(f"    khoá ui.py KHÔNG có trong catalog: {missing}")
    check("mọi khoá dondep.* của ui.py đều có trong catalog", not missing)


def main() -> int:
    test_parity()
    test_ui_keys_present()
    print()
    if _failures:
        print(f"KẾT QUẢ: FAIL ({len(_failures)} kiểm tra hỏng)")
        return 1
    print("KẾT QUẢ: PASS — catalog VI/EN cân khoá + ui.py không tham chiếu khoá thiếu.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
