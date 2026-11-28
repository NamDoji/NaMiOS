# verified_on_host: NO — logic thuần (dọn Thùng rác/bộ nhớ đệm bằng Python,
# dựng argv pkexec cho apt-get clean / journalctl --vacuum-time) đã được
# py_compile + unit-test (tests/) trên thư mục tạm trong môi trường dev KHÔNG
# có PySide6/pkexec/polkit; hành vi THẬT của hộp thoại polkit + apt-get clean
# + journalctl vacuum trên desktop session NaMiOS thật CHƯA được xác nhận.
"""Hành động DỌN của app Dọn dẹp (nClean) — hai loại, TÁCH BẠCH rõ:

1. **Dọn KHÔNG cần quyền quản trị** (``empty_trash``, ``clear_cache``): xoá
   trong chính thư mục cá nhân của người dùng (``~/.local/share/Trash`` và
   ``~/.cache``) bằng Python thuần — KHÔNG qua pkexec vì không có lý do kỹ
   thuật nào để chạy bằng root. Mỗi hàm tự KIỂM TRA AN TOÀN đường dẫn
   (``_is_safe_purge_root``/``_is_safe_trash_dir``) TRƯỚC khi xoá: từ chối
   nếu đích trỏ tới (hoặc là tổ tiên của) thư mục nhà / ~/.config / Documents
   / Desktop / Downloads / "/" — KHÔNG BAO GIỜ xoá tài liệu người dùng.

2. **Dọn CẦN quyền quản trị** (``clean_apt_cache`` = ``apt-get clean``,
   ``vacuum_journal`` = ``journalctl --vacuum-time=7d``): LUÔN đi qua
   ``pkexec`` (polkit hỏi mật khẩu người dùng) — KHÔNG BAO GIỜ ``sudo`` âm
   thầm, KHÔNG tự cấp quyền, KHÔNG lưu mật khẩu. Argv TĨNH (không ghép chuỗi,
   không nội suy input người dùng), shell=False, có timeout (``run_argv``).

AN TOÀN TỐI THƯỢNG: KHÔNG hàm nào ở đây xoá ~/Documents, ~/Desktop,
~/Downloads hay bất kỳ tệp tài liệu nào. UI gọi các hàm này CHỈ sau khi người
dùng đã bấm xác nhận ở một hộp thoại nêu rõ "sẽ xoá gì"."""

from __future__ import annotations

import os
import shutil
from dataclasses import dataclass
from pathlib import Path

from namios_dondep.probes import dir_size_bytes, format_bytes, xdg_cache_home, xdg_data_home
from namios_security import ExecPolicyError, run_argv

__all__ = [
    "CleanResult",
    "empty_trash",
    "clear_cache",
    "clean_apt_cache",
    "vacuum_journal",
]

# 120s bao trùm CẢ thời gian người dùng tự nhập mật khẩu trong hộp thoại polkit
# (pkexec) — khớp ngưỡng của ``namios_antoan.actions``.
_PRIVILEGED_ACTION_TIMEOUT_SECONDS = 120.0

#: Giới hạn độ dài output hiển thị trong hộp thoại kết quả — tránh một lệnh in
#: ra hàng chục nghìn dòng làm treo/khó đọc UI.
_OUTPUT_DISPLAY_LIMIT_CHARS = 6000


@dataclass(frozen=True)
class CleanResult:
    """Kết quả một hành động dọn. ``success=False`` có thể là: đường dẫn bị từ
    chối vì an toàn, thiếu công cụ, người dùng từ chối polkit, timeout, hoặc
    lệnh trả mã lỗi — ``message`` nêu rõ trường hợp nào. ``freed_bytes`` là số
    byte ƯỚC LƯỢNG đã thu hồi (chỉ với hành động Python thuần đo được;
    ``None`` với hành động qua pkexec vì không đo trực tiếp được)."""

    success: bool
    message: str
    freed_bytes: int | None = None


def _which(name: str) -> str | None:
    return shutil.which(name)


def _trim_output(text: str) -> str:
    text = text.strip()
    if len(text) <= _OUTPUT_DISPLAY_LIMIT_CHARS:
        return text
    return text[-_OUTPUT_DISPLAY_LIMIT_CHARS:] + "\n\n[... đã cắt phần đầu, nội dung quá dài ...]"


# ---------------------------------------------------------------------------
# AN TOÀN — rào chặn đường dẫn trước MỌI thao tác xoá. Hai lớp: (1) đích phải
# là một "gốc dọn hợp lệ" (không phải thư mục nhà/cấu hình/tài liệu/"/"); (2)
# chỉ xoá CÁC MỤC CON của gốc đó (giữ nguyên chính thư mục gốc).
# ---------------------------------------------------------------------------
def _forbidden_roots() -> set[Path]:
    home = Path.home().resolve()
    names = (
        ".config",
        "Documents",
        "Desktop",
        "Downloads",
        "Pictures",
        "Music",
        "Videos",
        "Public",
        "Templates",
    )
    roots = {home, Path("/"), Path("/root")}
    for name in names:
        roots.add((home / name).resolve())
    return roots


def _is_safe_purge_root(path: Path) -> bool:
    """``True`` chỉ khi ``path`` an toàn để xoá CÁC MỤC CON bên trong: KHÔNG
    phải thư mục nhà/cấu hình/tài liệu/"/" và KHÔNG phải tổ tiên của thư mục
    nhà (phòng ca ``XDG_CACHE_HOME`` bị đặt bậy thành ``$HOME``)."""

    try:
        resolved = path.expanduser().resolve()
    except (OSError, RuntimeError):
        return False
    if resolved in _forbidden_roots():
        return False
    home = Path.home().resolve()
    # Từ chối nếu đích LÀ thư mục nhà hoặc là tổ tiên của nó (xoá con của nó =
    # xoá sạch dữ liệu người dùng).
    if home == resolved or home.is_relative_to(resolved):
        return False
    return True


def _is_safe_trash_dir(path: Path) -> bool:
    try:
        resolved = path.expanduser().resolve()
    except (OSError, RuntimeError):
        return False
    if resolved.name != "Trash":
        return False
    return _is_safe_purge_root(resolved)


def _purge_children(root: Path) -> int:
    """Xoá MỌI mục con bên trong ``root`` (giữ nguyên ``root``). Bỏ qua lỗi
    từng mục (OSError) để không dừng giữa chừng. Trả tổng byte ước lượng đã
    thu hồi. KHÔNG đi theo symlink khi đo/xoá (unlink symlink, không rmtree
    đích mà nó trỏ tới)."""

    freed = 0
    try:
        entries = list(os.scandir(root))
    except OSError:
        return 0
    for entry in entries:
        child = Path(entry.path)
        try:
            if entry.is_symlink() or entry.is_file(follow_symlinks=False):
                try:
                    size = entry.stat(follow_symlinks=False).st_size
                except OSError:
                    size = 0
                child.unlink()
                freed += size
            elif entry.is_dir(follow_symlinks=False):
                size = dir_size_bytes(child)
                shutil.rmtree(child, ignore_errors=True)
                freed += size
        except OSError:
            continue
    return freed


# ---------------------------------------------------------------------------
# 1) Thùng rác — xoá nội dung Trash/files + Trash/info + Trash/expunged bằng
#    Python thuần. Chọn cách này thay vì ``gio trash --empty`` để KHÔNG phụ
#    thuộc dbus session (chạy tin cậy + đo được byte thu hồi + test được);
#    hiệu quả tương đương vì cùng đúng các thư mục chuẩn freedesktop đó.
# ---------------------------------------------------------------------------
def empty_trash(trash_dir: Path | None = None) -> CleanResult:
    trash = trash_dir if trash_dir is not None else xdg_data_home() / "Trash"
    if not _is_safe_trash_dir(trash):
        return CleanResult(
            success=False,
            message="An toàn: đường dẫn Thùng rác không hợp lệ — đã từ chối thao tác để tránh xoá nhầm dữ liệu.",
        )
    if not trash.exists():
        return CleanResult(success=True, message="Thùng rác đã trống, không có gì để dọn.", freed_bytes=0)

    freed = 0
    for sub in ("files", "info", "expunged"):
        freed += _purge_children(trash / sub)
    return CleanResult(
        success=True,
        message=f"Đã dọn sạch Thùng rác — thu hồi khoảng {format_bytes(freed)}.",
        freed_bytes=freed,
    )


# ---------------------------------------------------------------------------
# 2) Bộ nhớ đệm người dùng — xoá CÁC MỤC CON của ~/.cache (giữ nguyên chính
#    thư mục ~/.cache). KHÔNG đụng tới ~/.config.
# ---------------------------------------------------------------------------
def clear_cache(cache_dir: Path | None = None) -> CleanResult:
    cache = cache_dir if cache_dir is not None else xdg_cache_home()
    if not _is_safe_purge_root(cache):
        return CleanResult(
            success=False,
            message=(
                "An toàn: đường dẫn bộ nhớ đệm không hợp lệ (trỏ tới thư mục "
                "nhà/cấu hình/tài liệu) — đã từ chối thao tác để tránh xoá nhầm "
                "dữ liệu của bạn."
            ),
        )
    if not cache.exists():
        return CleanResult(success=True, message="Bộ nhớ đệm đã trống, không có gì để dọn.", freed_bytes=0)

    freed = _purge_children(cache)
    return CleanResult(
        success=True,
        message=f"Đã dọn bộ nhớ đệm người dùng (~/.cache) — thu hồi khoảng {format_bytes(freed)}.",
        freed_bytes=freed,
    )


# ---------------------------------------------------------------------------
# Hạ tầng pkexec dùng chung cho hành động CẦN quyền quản trị. argv[0] PHẢI là
# đường dẫn tuyệt đối thật (để ArgvSafeExec xác nhận file tồn tại/thực thi
# được). argv phần còn lại TĨNH — không nội suy input người dùng.
# ---------------------------------------------------------------------------
def _run_privileged(argv: list[str], *, timeout: float) -> CleanResult:
    pkexec = _which("pkexec")
    if pkexec is None:
        return CleanResult(
            success=False,
            message=(
                "Không tìm thấy pkexec (gói policykit-1) trên máy này — không "
                "thể xin quyền quản trị một cách an toàn. Hãy liên hệ bộ phận "
                "kỹ thuật/hỗ trợ."
            ),
        )
    try:
        result = run_argv([pkexec, *argv], timeout=timeout)
    except ExecPolicyError as exc:
        return CleanResult(success=False, message=f"Không thực hiện được: {exc.reason_vi}")

    stdout_text = result.stdout.decode("utf-8", "replace")
    stderr_text = result.stderr.decode("utf-8", "replace")
    combined = (stdout_text + ("\n" + stderr_text if stderr_text.strip() else "")).strip()

    if result.returncode == 126:
        return CleanResult(
            success=False,
            message="Bạn đã từ chối cấp quyền quản trị (hộp thoại polkit) — không có gì thay đổi.",
        )
    if result.returncode == 127:
        return CleanResult(
            success=False,
            message=(
                "Sai mật khẩu hoặc tài khoản không có quyền quản trị — không có "
                "gì thay đổi. Hãy thử lại và nhập đúng mật khẩu."
            ),
        )
    if result.returncode != 0:
        return CleanResult(
            success=False,
            message=(
                f"Lệnh thực thi không thành công (mã lỗi {result.returncode})."
                f"\n\n{_trim_output(combined) or '(không có kết quả trả về)'}"
            ),
        )
    return CleanResult(success=True, message=_trim_output(combined) or "Hoàn tất.")


# ---------------------------------------------------------------------------
# 3) Gói cài đã tải của apt — ``apt-get clean`` (CẦN quyền quản trị để xoá
#    /var/cache/apt/archives). KHÔNG gỡ bỏ ứng dụng nào.
# ---------------------------------------------------------------------------
def clean_apt_cache() -> CleanResult:
    apt_get = _which("apt-get")
    if apt_get is None:
        return CleanResult(
            success=False,
            message="Không tìm thấy apt-get trên máy này — không dọn được kho gói cài.",
        )
    return _run_privileged([apt_get, "clean"], timeout=_PRIVILEGED_ACTION_TIMEOUT_SECONDS)


# ---------------------------------------------------------------------------
# 4) Nhật ký hệ thống cũ — ``journalctl --vacuum-time=7d`` (CẦN quyền quản
#    trị). "7d" là hằng số TĨNH trong argv (không phải input người dùng) —
#    GIỮ LẠI 7 ngày gần nhất, chỉ xoá bản ghi cũ hơn.
# ---------------------------------------------------------------------------
def vacuum_journal() -> CleanResult:
    journalctl = _which("journalctl")
    if journalctl is None:
        return CleanResult(
            success=False,
            message="Không tìm thấy journalctl trên máy này — không dọn được nhật ký hệ thống.",
        )
    return _run_privileged([journalctl, "--vacuum-time=7d"], timeout=_PRIVILEGED_ACTION_TIMEOUT_SECONDS)
