#!/usr/bin/env python3
"""Script kiểm chứng ĐỘC LẬP cho Compat Verdict DB (``verdict_db.py`` +
``catalog/compat/verdicts/*.json``) — KHÔNG phụ thuộc pytest (chạy bằng
``python3`` thuần), cùng quy ước các test ``namios_assistant-src/tests/*.py``:
đây là script xác nhận thủ công cho dev/lead đọc TRƯỚC khi build ảnh, không
phải một phần bộ test tự động của repo (CI chỉ lint ``src/``).

Chạy (symlink harness giống assistant — PYTHONPATH trỏ tới thư mục chứa gói
``namios_dichvu``):

    ln -s namios_dichvu-src /tmp/nmd/namios_dichvu
    PYTHONPATH=/tmp/nmd python3 .../namios_dichvu-src/tests/test_verdict_db.py

Hoặc chạy thẳng — file TỰ bootstrap gói nếu import thường thất bại.

Năm nhóm việc script xác nhận (LEVEL-UP 03 §5):

1. **Bảng dẫn-xuất §5.3** — ``derive(route, verdict)`` đúng từng ô + từ chối
   tổ hợp lạ; mọi giá trị dẫn-xuất nằm trong enum hợp lệ.
2. **DB hợp lệ + TRUNG THỰC §5.4** — mọi file ``verdicts/*.json`` qua
   ``validate_entry`` (support_label/realistic_status KHỚP derive); KHÔNG entry
   nào ``verdict='ready'``; mọi entry ``verified_on_host='NO'``.
3. **index.json khớp các file lẻ** — cùng tập app_id, cùng trường dẫn-xuất.
4. **CHỐNG NÓI-LỆCH §5.5** — với app_id có mặt CẢ trong DB lẫn
   ``services_vn.json`` (của nServices), ``realistic_status`` phải TRÙNG giá
   trị dẫn-xuất của DB → ba mặt tiền không thể mâu thuẫn.
5. **Ký số 1-chạm (P1) + 14 URL thật** — SmartCA/MySign có guide "cách ký" +
   nhãn "không cần USB token" + works-web; USB-token vẫn ``blocked`` trung thực;
   đúng 14 ``official_url`` thật (không bịa URL mới).

Thoát 0 nếu PASS, 1 nếu có FAIL (CI/script ngoài bắt qua exit code)."""

from __future__ import annotations

import sys
import types
from pathlib import Path

# --- Bootstrap gói ``namios_dichvu`` (không cần symlink) ---------------------
_SRC = Path(__file__).resolve().parents[1]  # .../namios_dichvu-src
try:  # ưu tiên import thường (khi chạy qua symlink harness / trong ảnh)
    from namios_dichvu import verdict_db as _vdb  # type: ignore
    from namios_dichvu import catalog as _cat  # type: ignore
except ModuleNotFoundError:
    _pkg = types.ModuleType("namios_dichvu")
    _pkg.__path__ = [str(_SRC)]  # type: ignore[attr-defined]
    sys.modules["namios_dichvu"] = _pkg
    from namios_dichvu import verdict_db as _vdb  # type: ignore
    from namios_dichvu import catalog as _cat  # type: ignore

_FAILURES: list[str] = []


def _check(label: str, condition: bool, detail: str = "") -> None:
    status = "PASS" if condition else "FAIL"
    suffix = f" — {detail}" if detail and not condition else ""
    print(f"[{status}] {label}{suffix}")
    if not condition:
        _FAILURES.append(label)


def _verdicts_dir() -> Path:
    return _vdb.default_verdicts_dir()


# ---------------------------------------------------------------------------
# 1) Bảng dẫn-xuất §5.3
# ---------------------------------------------------------------------------
def _test_derivation() -> None:
    print("\n== 1) Bảng dẫn-xuất §5.3 ==")
    cases = [
        ("native", "n/a", ("works-native", "works-native")),
        ("web", "n/a", ("web-route", "works-web")),
        ("dotnet-native", "partial", ("works-native", "works-native")),
        ("mono", "partial", ("wine-partial", "wine-candidate")),
        ("wine", "ready", ("wine-good", "wine-candidate")),
        ("wine+dotnet-framework", "blocked", ("wine-broken", "blocked")),
        ("blocked", "blocked", ("blocked", "blocked")),
    ]
    for route, verdict, expected in cases:
        got = _vdb.derive(route, verdict)
        _check(f"derive({route!r}, {verdict!r}) -> {expected}", got == expected, detail=repr(got))

    # Tổ hợp lạ phải RAISE (không đoán nhãn tốt).
    for route, verdict in [("native", "ready"), ("web", "partial"), ("blocked", "partial"), ("mono", "n/a"), ("xxx", "partial")]:
        raised = False
        try:
            _vdb.derive(route, verdict)
        except _vdb.DerivationError:
            raised = True
        _check(f"derive({route!r}, {verdict!r}) bị từ chối (DerivationError)", raised)

    # Mọi giá trị dẫn-xuất nằm trong enum.
    for route, verdict, (sl, rs) in cases:
        _check(
            f"dẫn-xuất ({route},{verdict}) trong enum",
            sl in _vdb.SUPPORT_LABELS and rs in _vdb.REALISTIC_STATUSES,
            detail=f"{sl}/{rs}",
        )


# ---------------------------------------------------------------------------
# 2) DB hợp lệ + trung thực §5.4
# ---------------------------------------------------------------------------
def _load_raw_files() -> dict[str, dict]:
    import json

    base = _verdicts_dir()
    out: dict[str, dict] = {}
    for p in sorted(base.glob("*.json")):
        if p.name == "index.json":
            continue
        out[p.name] = json.loads(p.read_text(encoding="utf-8"))
    return out


def _test_db_valid_and_honest() -> None:
    print("\n== 2) DB hợp lệ + trung thực §5.4 ==")
    base = _verdicts_dir()
    _check("thư mục catalog/compat/verdicts tồn tại", base.is_dir(), detail=str(base))
    files = _load_raw_files()
    _check("có >= 12 file verdict app", len(files) >= 12, detail=f"{len(files)} file")

    for name, raw in files.items():
        errs = _vdb.validate_entry(raw)
        _check(f"{name}: validate_entry sạch", not errs, detail="; ".join(errs))
        _check(f"{name}: verified_on_host = NO (chưa kiểm host)", raw.get("verified_on_host") == "NO", detail=repr(raw.get("verified_on_host")))
        _check(f"{name}: KHÔNG verdict 'ready' (honesty §5.4)", raw.get("verdict") != "ready", detail=repr(raw.get("verdict")))
        # support_label/realistic_status PHẢI khớp derive (kiểm lại độc lập).
        try:
            exp = _vdb.derive(str(raw.get("route")), str(raw.get("verdict")))
        except _vdb.DerivationError as exc:
            _check(f"{name}: (route,verdict) hợp lệ", False, detail=str(exc))
            continue
        _check(
            f"{name}: support_label+realistic_status = dẫn-xuất",
            (raw.get("support_label"), raw.get("realistic_status")) == exp,
            detail=f"file={raw.get('support_label')}/{raw.get('realistic_status')} vs derive={exp[0]}/{exp[1]}",
        )


# ---------------------------------------------------------------------------
# 3) index.json khớp các file lẻ
# ---------------------------------------------------------------------------
def _test_index_matches_files() -> None:
    print("\n== 3) index.json khớp file lẻ ==")
    db = _vdb.load_verdict_db(_verdicts_dir())
    _check("load_verdict_db không lỗi", db.load_error_vi is None, detail=str(db.load_error_vi))
    _check("index có >= 12 app", len(db.entries) >= 12, detail=str(len(db.entries)))

    files = _load_raw_files()
    file_ids = {raw["app_id"] for raw in files.values()}
    index_ids = {e.app_id for e in db.entries}
    _check("cùng tập app_id giữa index và file lẻ", file_ids == index_ids, detail=f"only-in-files={file_ids - index_ids}, only-in-index={index_ids - file_ids}")

    by_file = {raw["app_id"]: raw for raw in files.values()}
    for entry in db.entries:
        f = by_file.get(entry.app_id)
        if f is None:
            _check(f"index {entry.app_id}: có file lẻ tương ứng", False)
            continue
        same = (
            entry.route == f.get("route")
            and entry.verdict == f.get("verdict")
            and entry.support_label == f.get("support_label")
            and entry.realistic_status == f.get("realistic_status")
            and entry.verified_on_host == f.get("verified_on_host")
        )
        _check(f"index {entry.app_id}: trường dẫn-xuất khớp file lẻ", same)


# ---------------------------------------------------------------------------
# 4) Chống nói-lệch với services_vn.json của nServices §5.5
# ---------------------------------------------------------------------------
# app_id (verdict DB) -> service id (services_vn.json). Chỉ map những app CÓ
# MẶT ở cả hai; phần còn lại DB là tập cha (không bắt buộc có service entry).
_APP_TO_SERVICE = {
    "htkk": "thue.htkk",
    "misa-sme": "ketoan.misa-sme",
    "misa-amis": "ketoan.misa-amis",
    "etax": "thue.thuedientu",
}


def _test_no_contradiction() -> None:
    print("\n== 4) Chống nói-lệch nServices ↔ DB §5.5 ==")
    cat = _cat.load_catalog()
    _check("services_vn.json nạp được", not cat.load_error_vi, detail=str(cat.load_error_vi))
    svc_by_id = {s.id: s for s in cat.services}
    db = _vdb.load_verdict_db(_verdicts_dir())

    for app_id, svc_id in _APP_TO_SERVICE.items():
        entry = db.by_app_id(app_id)
        svc = svc_by_id.get(svc_id)
        _check(f"map {app_id}->{svc_id}: cả hai tồn tại", entry is not None and svc is not None)
        if entry is None or svc is None:
            continue
        _check(
            f"{svc_id}: realistic_status nServices == dẫn-xuất DB ({entry.realistic_status})",
            svc.realistic_status == entry.realistic_status,
            detail=f"nServices={svc.realistic_status} vs DB={entry.realistic_status}",
        )


# ---------------------------------------------------------------------------
# 5) Ký số 1-chạm (P1) + 14 URL thật
# ---------------------------------------------------------------------------
# Đúng 14 official_url THẬT đã khảo sát (không bịa URL mới) — snapshot để bắt
# mọi thay đổi/thêm URL ngoài ý muốn.
_EXPECTED_URLS = {
    "thue.htkk": "https://www.gdt.gov.vn/wps/portal/home/hotrokekhai",
    "thue.thuedientu": "https://thuedientu.gdt.gov.vn/",
    "thue.etax-mobile": "https://canhan.gdt.gov.vn",
    "bhxh.cong-giao-dich-dien-tu": "https://dichvucong.baohiemxahoi.gov.vn/",
    "bhxh.cong-cu-ky-so": "https://dichvucong.baohiemxahoi.gov.vn/#/tro-giup",
    "bhxh.ivan-ts24-ebh": "https://ebh.vn/",
    "giaoduc.csdl-nganh-moet": "https://csdl.moet.gov.vn/Default.aspx",
    "hanhchinh.dvc-quocgia": "https://dichvucong.gov.vn/",
    "ketoan.hoadondientu": "https://hoadondientu.gdt.gov.vn/",
    "ketoan.misa-amis": "https://amis.misa.vn/amis-ke-toan/",
    "ketoan.misa-sme": "https://sme.misa.vn/",
    "nganhdoc.vnaccs-hai-quan": "https://www.customs.gov.vn/",
    "kyso.vnpt-smartca": "https://smartca.vnpt.vn/",
    "kyso.viettel-mysign": "https://viettelca.vn/chu-ky-so-tu-xa-mysign-viettel",
}


def _test_kyso_1click_and_urls() -> None:
    print("\n== 5) Ký số 1-chạm (P1) + 14 URL thật ==")
    cat = _cat.load_catalog()
    svc = {s.id: s for s in cat.services}

    # 14 URL thật — đúng tập, đúng giá trị.
    got_urls = {s.id: s.official_url for s in cat.services if s.official_url}
    _check("đúng 14 official_url thật (không thêm/bịa)", got_urls == _EXPECTED_URLS, detail=f"diff={set(got_urls) ^ set(_EXPECTED_URLS)}")

    for kid in ("kyso.vnpt-smartca", "kyso.viettel-mysign"):
        e = svc.get(kid)
        _check(f"{kid}: tồn tại", e is not None)
        if e is None:
            continue
        _check(f"{kid}: realistic_status = works-web", e.realistic_status == "works-web")
        _check(f"{kid}: recommended = true", e.recommended is True)
        _check(f"{kid}: action = open_web (1-click tới cổng)", e.action == "open_web")
        _check(f"{kid}: nhãn 'không cần USB token'", "không cần USB token" in e.name_vi, detail=e.name_vi)
        _check(f"{kid}: có guide 'cách ký' (VI+EN)", bool(e.guide_vi) and bool(e.guide_en))
        # Guide trung thực: không chạm khoá + không lưu đăng nhập.
        _check(f"{kid}: guide nói máy KHÔNG chạm khoá bí mật", "không" in (e.guide_vi or "").lower() and "khoá bí mật" in (e.guide_vi or ""))

    p12 = svc.get("kyso.p12-local-sign")
    _check("p12: works-native + có guide Okular/LibreOffice", p12 is not None and p12.realistic_status == "works-native" and bool(p12.guide_vi))

    usb = svc.get("kyso.usb-token-pkcs11")
    _check("USB token: blocked (trung thực, không fake)", usb is not None and usb.realistic_status == "blocked")
    _check("USB token: action = probe_pkcs11 (chỉ đọc)", usb is not None and usb.action == "probe_pkcs11")
    _check("USB token: guide chuyển hướng sang ký số từ xa", usb is not None and "Ký số từ xa 1 chạm" in (usb.guide_vi or ""))


def main() -> int:
    _test_derivation()
    _test_db_valid_and_honest()
    _test_index_matches_files()
    _test_no_contradiction()
    _test_kyso_1click_and_urls()

    print("\n== Summary ==")
    if _FAILURES:
        print(f"FAIL — {len(_FAILURES)} check(s) failed:")
        for f in _FAILURES:
            print(f"  - {f}")
        return 1
    print("PASS — verdict DB honest + derived + non-contradictory; ký-số 1-chạm polished; 14 URLs intact.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
