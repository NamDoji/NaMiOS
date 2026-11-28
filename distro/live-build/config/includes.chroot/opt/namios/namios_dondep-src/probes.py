# verified_on_host: NO — các hàm Python thuần ở đây đã được py_compile + chạy
# unit-test logic (tests/) trong môi trường dev KHÔNG có PySide6/display; hành
# vi THẬT khi đọc /var/cache/apt/archives, journalctl --disk-usage, và kích
# thước thư mục trên một desktop session NaMiOS thật CHƯA được xác nhận trên
# build host.
"""Ước lượng dung lượng CÓ THỂ THU HỒI — CHỈ ĐỌC, không bao giờ xoá gì ở đây.

Mỗi hàm ``probe_*`` trả về một :class:`SpaceReport` cho một "thẻ" trong app
Dọn dẹp (nClean — tương đương Disk Cleanup / Storage Sense của Windows):
Thùng rác, Bộ nhớ đệm người dùng (~/.cache), Gói cài đã tải của apt
(/var/cache/apt/archives), Nhật ký hệ thống cũ (journald). Mọi phép đo kích
thước dùng ``os.scandir`` thuần Python (bỏ qua symlink, bỏ qua lỗi OSError
từng tệp) — KHÔNG lệnh nào ở đây cần quyền root/``pkexec``; xem ``actions.py``
cho các hành động CÓ xoá (luôn qua hộp xác nhận ở UI, lệnh quyền qua pkexec).

AN TOÀN TỐI THƯỢNG (xem docstring ``actions.py``): module này KHÔNG đọc/đụng
tới ~/Documents, ~/Desktop, ~/Downloads hay bất kỳ tài liệu nào của người
dùng — chỉ đo đúng bốn vùng rác tạm ở trên.

FAIL-SAFE tuyệt đối: thiếu công cụ (``apt-get``/``journalctl``) hoặc thư mục
không tồn tại KHÔNG BAO GIỜ làm hàm raise — trả ``SpaceReport(available=...,
reclaimable_bytes=...)`` với headline/hint tiếng Việt rõ ràng. Timeout mọi
lệnh con để không treo giao diện khi gọi từ UI thread/worker."""

from __future__ import annotations

import os
import re
import shutil
from dataclasses import dataclass
from pathlib import Path

from namios_core.security_types import CompletedProc
from namios_security import ExecPolicyError, run_argv

__all__ = [
    "SpaceReport",
    "format_bytes",
    "dir_size_bytes",
    "xdg_cache_home",
    "xdg_data_home",
    "parse_journal_disk_usage",
    "probe_trash",
    "probe_cache",
    "probe_apt_cache",
    "probe_journal",
]

#: Timeout cho lệnh đọc nhanh (journalctl --disk-usage chỉ đọc kích thước tệp
#: nhật ký cục bộ) — vài giây là quá đủ; timeout thấp để một lệnh "treo" lạ
#: không làm cả cửa sổ chờ lâu.
_PROBE_TIMEOUT_SECONDS = 10.0


@dataclass(frozen=True)
class SpaceReport:
    """Ước lượng dung lượng thu hồi được của một thẻ trong app Dọn dẹp.

    - ``available``: thẻ này CÓ dùng được trên máy không (công cụ nền có mặt /
      vùng rác đọc được). ``False`` -> UI hiển thị "không dùng được" + ``hint``,
      KHÔNG hiển thị một con số kích thước giả.
    - ``reclaimable_bytes``: số byte ƯỚC LƯỢNG có thể thu hồi (``0`` = không có
      gì để dọn; ``None`` = không đo được — KHÔNG đoán thành một con số cụ thể).
    - ``item_count``: số mục ở mức trên cùng (hiện cho Thùng rác); ``None`` khi
      không áp dụng.
    - ``headline``: một dòng tóm tắt (hiển thị cạnh chấm màu trạng thái).
    - ``detail``: nhiều dòng giải thích thêm (hiển thị dưới headline).
    - ``requires_admin``: dọn vùng này có cần quyền quản trị (pkexec) không —
      UI dùng cờ này để nêu rõ "sẽ hỏi mật khẩu" trong hộp xác nhận.
    - ``hint``: gợi ý khi ``available=False`` (vd lệnh cài/giải thích) —
      ``None`` khi ``available=True``.
    """

    available: bool
    reclaimable_bytes: int | None
    item_count: int | None
    headline: str
    detail: str
    requires_admin: bool = False
    hint: str | None = None


def format_bytes(num_bytes: int) -> str:
    """Định dạng số byte sang chuỗi người đọc được, kiểu Việt Nam (dấu phẩy
    thập phân): ``0 B`` / ``512 B`` / ``1,0 KB`` / ``1,5 MB`` / ``2,3 GB``.
    Hàm THUẦN, không I/O — test trực tiếp được."""

    if num_bytes < 0:
        num_bytes = 0
    units = ("B", "KB", "MB", "GB", "TB", "PB")
    size = float(num_bytes)
    idx = 0
    while size >= 1024.0 and idx < len(units) - 1:
        size /= 1024.0
        idx += 1
    if idx == 0:
        return f"{int(size)} B"
    return f"{size:.1f}".replace(".", ",") + f" {units[idx]}"


def _which(name: str) -> str | None:
    return shutil.which(name)


def _run(argv: list[str], *, timeout: float = _PROBE_TIMEOUT_SECONDS) -> CompletedProc | None:
    """Chạy ``argv`` qua ``run_argv`` (argv tĩnh, shell=False, có timeout);
    trả ``None`` (KHÔNG raise) khi vi phạm chính sách exec/timeout/OSError."""

    try:
        return run_argv(argv, timeout=timeout)
    except ExecPolicyError:
        return None


def dir_size_bytes(path: Path) -> int:
    """Tổng kích thước (đệ quy) các tệp dưới ``path`` — BỎ QUA symlink (không
    đi theo ra ngoài vùng), BỎ QUA mọi tệp/thư mục không đọc được (OSError).
    Dùng ``os.scandir`` thuần Python thay cho ``du`` để đo tin cậy + test được;
    ``path`` không tồn tại -> trả ``0``."""

    total = 0
    try:
        entries = list(os.scandir(path))
    except OSError:
        return 0
    for entry in entries:
        try:
            if entry.is_symlink():
                continue
            if entry.is_dir(follow_symlinks=False):
                total += dir_size_bytes(Path(entry.path))
            else:
                total += entry.stat(follow_symlinks=False).st_size
        except OSError:
            continue
    return total


def _count_children(path: Path) -> int:
    try:
        return sum(1 for _ in os.scandir(path))
    except OSError:
        return 0


def xdg_cache_home() -> Path:
    """``$XDG_CACHE_HOME`` hoặc ``~/.cache`` — bộ nhớ đệm tạm của user hiện
    tại. KHÔNG phải ``~/.config`` (cấu hình, KHÔNG bao giờ đụng tới)."""

    value = os.environ.get("XDG_CACHE_HOME")
    if value:
        return Path(value)
    return Path.home() / ".cache"


def xdg_data_home() -> Path:
    """``$XDG_DATA_HOME`` hoặc ``~/.local/share`` — nơi chứa ``Trash/`` của
    người dùng theo chuẩn freedesktop."""

    value = os.environ.get("XDG_DATA_HOME")
    if value:
        return Path(value)
    return Path.home() / ".local" / "share"


def parse_journal_disk_usage(text: str) -> int | None:
    """Trích số byte từ output ``journalctl --disk-usage`` (vd "Archived and
    active journals take up 128.0M in the file system.") -> ``int`` byte.
    Hàm THUẦN, test được; trả ``None`` nếu không khớp mẫu nào."""

    match = re.search(r"take up\s+([0-9]+(?:\.[0-9]+)?)\s*([KMGTPE]?)i?B?", text)
    if match is None:
        match = re.search(r"([0-9]+(?:\.[0-9]+)?)\s*([KMGTPE])i?B\b", text)
    if match is None:
        return None
    value = float(match.group(1))
    unit = match.group(2)
    multipliers = {
        "": 1,
        "K": 1024,
        "M": 1024 ** 2,
        "G": 1024 ** 3,
        "T": 1024 ** 4,
        "P": 1024 ** 5,
        "E": 1024 ** 6,
    }
    return int(value * multipliers.get(unit, 1))


# ---------------------------------------------------------------------------
# 1) Thùng rác — ~/.local/share/Trash (files/ + info/ + expunged/). Không cần
#    quyền root (toàn bộ nằm trong thư mục cá nhân của user hiện tại).
# ---------------------------------------------------------------------------
def probe_trash(trash_dir: Path | None = None) -> SpaceReport:
    trash = trash_dir if trash_dir is not None else xdg_data_home() / "Trash"
    files_dir = trash / "files"
    info_dir = trash / "info"
    expunged_dir = trash / "expunged"

    if not trash.exists():
        return SpaceReport(
            available=True,
            reclaimable_bytes=0,
            item_count=0,
            headline="Thùng rác đang trống",
            detail="Chưa có tệp nào trong Thùng rác của bạn.",
        )

    total = dir_size_bytes(files_dir) + dir_size_bytes(info_dir) + dir_size_bytes(expunged_dir)
    count = _count_children(files_dir)

    if count == 0 and total == 0:
        headline = "Thùng rác đang trống"
    else:
        headline = f"{count} mục trong Thùng rác — có thể thu hồi {format_bytes(total)}"

    detail = (
        "Dọn Thùng rác sẽ xoá VĨNH VIỄN các tệp đang nằm trong đó (không khôi "
        "phục lại được). Việc này chỉ đụng tới ~/.local/share/Trash — KHÔNG "
        "ảnh hưởng tới tài liệu, màn hình nền hay thư mục Tải về của bạn."
    )
    return SpaceReport(
        available=True,
        reclaimable_bytes=total,
        item_count=count,
        headline=headline,
        detail=detail,
    )


# ---------------------------------------------------------------------------
# 2) Bộ nhớ đệm người dùng — ~/.cache. KHÔNG cần quyền root. KHÔNG đụng tới
#    ~/.config (cấu hình) — chỉ đo/dọn ~/.cache.
# ---------------------------------------------------------------------------
def probe_cache(cache_dir: Path | None = None) -> SpaceReport:
    cache = cache_dir if cache_dir is not None else xdg_cache_home()

    if not cache.exists():
        return SpaceReport(
            available=True,
            reclaimable_bytes=0,
            item_count=0,
            headline="Không có bộ nhớ đệm nào để dọn",
            detail="Thư mục ~/.cache chưa tồn tại hoặc đang trống.",
        )

    total = dir_size_bytes(cache)
    count = _count_children(cache)

    if total == 0:
        headline = "Không có bộ nhớ đệm nào để dọn"
    else:
        headline = f"Bộ nhớ đệm người dùng: có thể thu hồi {format_bytes(total)}"

    detail = (
        "Đây là dữ liệu tạm (~/.cache) do các ứng dụng tự tạo ra và tự dựng "
        "lại khi cần — xoá an toàn. KHÔNG đụng tới cấu hình (~/.config) hay "
        "tài liệu của bạn. Một vài ứng dụng có thể mở chậm hơn một chút ở lần "
        "chạy kế tiếp (vì phải dựng lại bộ đệm)."
    )
    return SpaceReport(
        available=True,
        reclaimable_bytes=total,
        item_count=count,
        headline=headline,
        detail=detail,
    )


# ---------------------------------------------------------------------------
# 3) Gói cài đã tải của apt — /var/cache/apt/archives/*.deb. Đọc kích thước
#    KHÔNG cần root (thư mục này thường đọc được); DỌN (apt-get clean) CẦN
#    quyền quản trị -> xem actions.clean_apt_cache (qua pkexec).
# ---------------------------------------------------------------------------
def probe_apt_cache(archives_dir: Path | None = None) -> SpaceReport:
    apt_get = _which("apt-get")
    archives = archives_dir if archives_dir is not None else Path("/var/cache/apt/archives")

    if apt_get is None:
        return SpaceReport(
            available=False,
            reclaimable_bytes=None,
            item_count=None,
            headline="Không tìm thấy lệnh apt-get",
            detail="Không dọn được kho gói cài vì thiếu apt-get trên máy này.",
            requires_admin=True,
            hint="apt-get là một phần của hệ thống cơ sở Debian — nếu thiếu, máy này có thể đã bị gỡ các gói nền tảng.",
        )

    total = 0
    count = 0
    try:
        entries = list(os.scandir(archives))
    except OSError:
        entries = []
    for entry in entries:
        try:
            if entry.is_file(follow_symlinks=False) and entry.name.endswith(".deb"):
                total += entry.stat(follow_symlinks=False).st_size
                count += 1
        except OSError:
            continue

    if total == 0:
        headline = "Không có gói cài đã tải nào để dọn"
    else:
        headline = f"{count} gói cài đã tải — có thể thu hồi {format_bytes(total)}"

    detail = (
        "Đây là bản sao các gói cài (.deb) đã tải về khi cài/cập nhật phần "
        "mềm — KHÔNG phải phần mềm đang dùng. Xoá chúng (apt-get clean) KHÔNG "
        "gỡ bỏ ứng dụng nào; lần cài/cập nhật sau sẽ tải lại nếu cần. Thao "
        "tác này cần quyền quản trị (sẽ hỏi mật khẩu)."
    )
    return SpaceReport(
        available=True,
        reclaimable_bytes=total,
        item_count=count,
        headline=headline,
        detail=detail,
        requires_admin=True,
    )


# ---------------------------------------------------------------------------
# 4) Nhật ký hệ thống cũ — journald. Đọc tổng dung lượng bằng
#    ``journalctl --disk-usage`` (không cần root); DỌN (vacuum giữ 7 ngày) CẦN
#    quyền quản trị -> xem actions.vacuum_journal (qua pkexec).
# ---------------------------------------------------------------------------
def probe_journal() -> SpaceReport:
    journalctl = _which("journalctl")
    if journalctl is None:
        return SpaceReport(
            available=False,
            reclaimable_bytes=None,
            item_count=None,
            headline="Không tìm thấy journalctl",
            detail="Máy này không dùng nhật ký systemd (journald), hoặc thiếu lệnh journalctl.",
            requires_admin=True,
            hint="journalctl đi kèm systemd — thường có sẵn trên NaMiOS; nếu thiếu thì không có nhật ký journald để dọn.",
        )

    result = _run([journalctl, "--disk-usage"])
    usage_bytes: int | None = None
    if result is not None and result.returncode == 0:
        usage_bytes = parse_journal_disk_usage(result.stdout.decode("utf-8", "replace"))

    if usage_bytes is None:
        headline = "Không đọc được dung lượng nhật ký"
        reclaimable: int | None = None
    else:
        headline = f"Nhật ký hệ thống đang chiếm {format_bytes(usage_bytes)}"
        reclaimable = usage_bytes

    detail = (
        "Dọn nhật ký sẽ GIỮ LẠI 7 ngày gần nhất và chỉ xoá bản ghi cũ hơn để "
        "lấy lại dung lượng — KHÔNG ảnh hưởng tệp hay cài đặt của bạn. Lượng "
        "thực sự thu hồi được có thể ít hơn con số trên (phần nhật ký trong 7 "
        "ngày được giữ lại). Thao tác này cần quyền quản trị (sẽ hỏi mật khẩu)."
    )
    return SpaceReport(
        available=True,
        reclaimable_bytes=reclaimable,
        item_count=None,
        headline=headline,
        detail=detail,
        requires_admin=True,
    )
