#!/usr/bin/env python3
# verified_on_host: NO
"""Script kiểm chứng ĐỘC LẬP cho logic thuần của app Dọn dẹp (nClean) —
``namios_dondep.probes`` + ``namios_dondep.actions``. KHÔNG phụ thuộc pytest
(chạy bằng ``python3`` thuần) và KHÔNG cần PySide6/display — vì đây là một
script xác nhận thủ công cho dev/lead đọc trước khi build ảnh (cùng quy ước
``namios_assistant/tests/test_app_catalog.py``).

Chạy (cần ``namios_dondep`` import được như một GÓI — khi dev, thư mục nguồn
tên ``namios_dondep-src`` nên tạo symlink tạm ``namios_dondep`` trỏ vào đó;
xem lệnh chạy trong OUTPUT của wave này):

    PYTHONPATH="<tmp_có_symlink>:/opt/namios" python3 .../tests/test_dondep_logic.py

Những việc script này xác nhận (AN TOÀN là trọng tâm):

1. ``format_bytes`` + ``parse_journal_disk_usage`` + ``dir_size_bytes`` (hàm
   thuần) cho kết quả đúng, bỏ qua symlink khi đo.
2. ``probe_trash``/``probe_cache``/``probe_apt_cache`` ước lượng đúng trên thư
   mục tạm dựng sẵn.
3. RÀO AN TOÀN: ``clear_cache`` chỉ xoá CÁC MỤC CON của ~/.cache, GIỮ NGUYÊN
   ~/.config và ~/Documents; ``empty_trash`` chỉ xoá trong Trash/files|info.
4. RÀO AN TOÀN: khi đường dẫn đích bị trỏ bậy (``cache_dir=$HOME``, hoặc
   trash không tên "Trash"), hàm TỪ CHỐI (success=False) và KHÔNG xoá gì.

Thoát mã 0 nếu mọi kiểm tra PASS, mã 1 nếu có bất kỳ FAIL nào."""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

from namios_dondep import actions, probes

_failures: list[str] = []


def check(label: str, condition: bool) -> None:
    status = "PASS" if condition else "FAIL"
    print(f"  [{status}] {label}")
    if not condition:
        _failures.append(label)


def _write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


# ---------------------------------------------------------------------------
def test_format_bytes() -> None:
    print("format_bytes:")
    check("0 -> '0 B'", probes.format_bytes(0) == "0 B")
    check("512 -> '512 B'", probes.format_bytes(512) == "512 B")
    check("1024 -> '1,0 KB'", probes.format_bytes(1024) == "1,0 KB")
    check("1536 -> '1,5 KB'", probes.format_bytes(1536) == "1,5 KB")
    check("1048576 -> '1,0 MB'", probes.format_bytes(1024 * 1024) == "1,0 MB")
    check("5 GiB -> '5,0 GB'", probes.format_bytes(5 * 1024 ** 3) == "5,0 GB")
    check("âm -> '0 B'", probes.format_bytes(-10) == "0 B")


def test_parse_journal() -> None:
    print("parse_journal_disk_usage:")
    s1 = "Archived and active journals take up 128.0M in the file system."
    check("128.0M -> 128MiB", probes.parse_journal_disk_usage(s1) == int(128.0 * 1024 ** 2))
    s2 = "Archived and active journals take up 1.5G in the file system."
    check("1.5G -> 1.5GiB", probes.parse_journal_disk_usage(s2) == int(1.5 * 1024 ** 3))
    s3 = "Archived and active journals take up 0B in the file system."
    check("0B -> 0", probes.parse_journal_disk_usage(s3) == 0)
    s4 = "Archived and active journals take up 8.0M in the file system."
    check("8.0M -> 8MiB", probes.parse_journal_disk_usage(s4) == int(8.0 * 1024 ** 2))
    check("không khớp -> None", probes.parse_journal_disk_usage("xyz") is None)


def test_dir_size_and_symlink() -> None:
    print("dir_size_bytes (+ bỏ qua symlink):")
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        _write(base / "a.bin", b"x" * 100)
        _write(base / "sub" / "b.bin", b"y" * 250)
        check("tổng 350 byte", probes.dir_size_bytes(base) == 350)
        # Symlink trỏ tới tệp lớn ngoài vùng — KHÔNG được tính vào.
        big = base.parent / "big_outside.bin"
        try:
            _write(Path(tempfile.gettempdir()) / "dondep_big_outside.bin", b"z" * 9999)
            link = base / "link_to_big"
            os.symlink(Path(tempfile.gettempdir()) / "dondep_big_outside.bin", link)
            check("symlink không được cộng (vẫn 350)", probes.dir_size_bytes(base) == 350)
        finally:
            leftover = Path(tempfile.gettempdir()) / "dondep_big_outside.bin"
            if leftover.exists():
                leftover.unlink()
        _ = big  # giữ tên cho rõ ràng, không dùng thêm


def test_probe_trash() -> None:
    print("probe_trash:")
    with tempfile.TemporaryDirectory() as tmp:
        trash = Path(tmp) / "Trash"
        _write(trash / "files" / "deleted1.txt", b"a" * 1000)
        _write(trash / "files" / "deleted2.txt", b"b" * 500)
        _write(trash / "info" / "deleted1.trashinfo", b"[Trash Info]\n")
        report = probes.probe_trash(trash_dir=trash)
        check("available", report.available is True)
        check("item_count == 2", report.item_count == 2)
        check("reclaimable >= 1500", (report.reclaimable_bytes or 0) >= 1500)
    # Trash không tồn tại -> trống, không raise.
    with tempfile.TemporaryDirectory() as tmp:
        report = probes.probe_trash(trash_dir=Path(tmp) / "Trash")
        check("trash thiếu -> reclaimable 0", report.reclaimable_bytes == 0 and report.available)


def test_probe_cache() -> None:
    print("probe_cache:")
    with tempfile.TemporaryDirectory() as tmp:
        cache = Path(tmp) / ".cache"
        _write(cache / "appA" / "big.dat", b"c" * 4096)
        _write(cache / "appB" / "small.dat", b"d" * 4)
        report = probes.probe_cache(cache_dir=cache)
        check("available", report.available is True)
        check("reclaimable == 4100", report.reclaimable_bytes == 4100)
        check("requires_admin False", report.requires_admin is False)


def test_probe_apt_cache() -> None:
    print("probe_apt_cache:")
    with tempfile.TemporaryDirectory() as tmp:
        archives = Path(tmp) / "archives"
        _write(archives / "pkg1_1.0_amd64.deb", b"e" * 2000)
        _write(archives / "pkg2_2.0_amd64.deb", b"f" * 3000)
        _write(archives / "lock", b"")  # không phải .deb -> không tính
        report = probes.probe_apt_cache(archives_dir=archives)
        # available phụ thuộc apt-get có trên máy dev không; chỉ kiểm khi có.
        if report.available:
            check("count == 2 (.deb)", report.item_count == 2)
            check("reclaimable == 5000", report.reclaimable_bytes == 5000)
            check("requires_admin True", report.requires_admin is True)
        else:
            check("apt-get vắng -> available False + hint", report.hint is not None)


def test_safety_guards() -> None:
    print("RÀO AN TOÀN đường dẫn:")
    saved_home = os.environ.get("HOME")
    saved_xdg_cache = os.environ.get("XDG_CACHE_HOME")
    saved_xdg_data = os.environ.get("XDG_DATA_HOME")
    with tempfile.TemporaryDirectory() as tmp:
        home = Path(tmp) / "home"
        home.mkdir()
        os.environ["HOME"] = str(home)
        os.environ.pop("XDG_CACHE_HOME", None)
        os.environ.pop("XDG_DATA_HOME", None)
        try:
            # Dựng cấu trúc: ~/.cache (rác) + ~/.config (PHẢI giữ) + ~/Documents (PHẢI giữ)
            _write(home / ".cache" / "appA" / "junk.dat", b"j" * 2048)
            _write(home / ".cache" / "loose.tmp", b"k" * 128)
            _write(home / ".config" / "important.conf", b"keepme")
            _write(home / "Documents" / "thesis.odt", b"do-not-delete")

            # clear_cache() (không tham số) -> dùng $HOME/.cache
            result = actions.clear_cache()
            check("clear_cache thành công", result.success is True)
            check("~/.cache/appA đã bị xoá", not (home / ".cache" / "appA").exists())
            check("~/.cache/loose.tmp đã bị xoá", not (home / ".cache" / "loose.tmp").exists())
            check("thư mục ~/.cache VẪN còn (chỉ xoá con)", (home / ".cache").is_dir())
            check("~/.config GIỮ NGUYÊN", (home / ".config" / "important.conf").read_bytes() == b"keepme")
            check("~/Documents GIỮ NGUYÊN", (home / "Documents" / "thesis.odt").read_bytes() == b"do-not-delete")

            # Trỏ bậy cache_dir = $HOME -> PHẢI từ chối, KHÔNG xoá gì.
            refuse = actions.clear_cache(cache_dir=home)
            check("từ chối cache_dir=$HOME", refuse.success is False)
            check("Documents vẫn còn sau khi bị từ chối", (home / "Documents" / "thesis.odt").exists())

            # Trỏ bậy cache_dir = ~/.config -> PHẢI từ chối.
            refuse_cfg = actions.clear_cache(cache_dir=home / ".config")
            check("từ chối cache_dir=~/.config", refuse_cfg.success is False)
            check("~/.config vẫn còn sau khi bị từ chối", (home / ".config" / "important.conf").exists())

            # empty_trash: dọn đúng Trash/files|info, tên PHẢI là 'Trash'.
            trash = home / ".local" / "share" / "Trash"
            _write(trash / "files" / "old.txt", b"old" * 100)
            _write(trash / "info" / "old.trashinfo", b"[Trash Info]\n")
            res_trash = actions.empty_trash(trash_dir=trash)
            check("empty_trash thành công", res_trash.success is True)
            check("Trash/files đã trống", not any((trash / "files").iterdir()))
            check("thư mục Trash/files VẪN còn", (trash / "files").is_dir())

            # Thư mục không tên 'Trash' -> từ chối.
            fake = home / "NotTrash"
            _write(fake / "files" / "x.txt", b"x")
            refuse_trash = actions.empty_trash(trash_dir=fake)
            check("từ chối trash không tên 'Trash'", refuse_trash.success is False)
            check("NotTrash vẫn còn tệp", (fake / "files" / "x.txt").exists())
        finally:
            if saved_home is not None:
                os.environ["HOME"] = saved_home
            if saved_xdg_cache is not None:
                os.environ["XDG_CACHE_HOME"] = saved_xdg_cache
            if saved_xdg_data is not None:
                os.environ["XDG_DATA_HOME"] = saved_xdg_data


def main() -> int:
    test_format_bytes()
    test_parse_journal()
    test_dir_size_and_symlink()
    test_probe_trash()
    test_probe_cache()
    test_probe_apt_cache()
    test_safety_guards()
    print()
    if _failures:
        print(f"KẾT QUẢ: FAIL ({len(_failures)} kiểm tra hỏng)")
        for item in _failures:
            print(f"  - {item}")
        return 1
    print("KẾT QUẢ: PASS — mọi kiểm tra logic + rào an toàn đều đạt.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
