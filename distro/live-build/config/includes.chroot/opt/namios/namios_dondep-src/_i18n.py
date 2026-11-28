# verified_on_host: NO — catalog thuần, đã py_compile + test parity key VI/EN
# (tests/); hiển thị thật trên desktop CHƯA xác nhận trên build host.
"""Catalog song ngữ riêng của ``namios_dondep`` (app Dọn dẹp — nClean) —
đăng ký qua ``namios_i18n.add_catalog`` khi import (đúng quy ước các module
khác, xem ``namios_antoan._i18n``). KHÔNG sửa trực tiếp ``namios_i18n/locale/
{vi,en}.json`` (sở hữu bởi ``namios_i18n``).

Nhóm key: ``dondep.ui.*`` (chrome giao diện PySide6, ``ui.py``) +
``dondep.ui.about.*`` (nội dung "Giới thiệu" — giải thích app làm gì + tuyên
bố an toàn: không bao giờ xoá tài liệu người dùng)."""

from __future__ import annotations

from namios_i18n import Lang, add_catalog

__all__: list[str] = []

_ABOUT_BODY_VI = """Dọn dẹp (nClean) giúp bạn lấy lại dung lượng ổ đĩa bằng cách xoá những thứ
RÁC TẠM — tương tự Disk Cleanup / Storage Sense của Windows. Mỗi mục đều cho
bạn XEM TRƯỚC lượng có thể thu hồi và chỉ dọn khi bạn bấm xác nhận.

Bốn mục Dọn dẹp có thể xử lý:

  • Thùng rác (~/.local/share/Trash) — các tệp bạn đã bỏ vào thùng rác. Dọn =
    xoá vĩnh viễn (không khôi phục lại được).
  • Bộ nhớ đệm người dùng (~/.cache) — dữ liệu tạm do ứng dụng tự tạo và tự
    dựng lại khi cần. Xoá an toàn; vài ứng dụng có thể mở chậm hơn một chút ở
    lần chạy kế tiếp.
  • Gói cài đã tải của hệ thống (/var/cache/apt/archives) — bản sao các gói
    .deb đã tải khi cài/cập nhật. Xoá KHÔNG gỡ bỏ ứng dụng nào. Cần quyền
    quản trị.
  • Nhật ký hệ thống cũ (journald) — giữ lại 7 ngày gần nhất, xoá bản ghi cũ
    hơn. Cần quyền quản trị.

CAM KẾT AN TOÀN — app Dọn dẹp KHÔNG BAO GIỜ:

  1. Xoá tài liệu của bạn (~/Documents, ~/Desktop, ~/Downloads, Ảnh, Nhạc…) —
     KHÔNG mục nào ở trên đụng tới các thư mục đó.
  2. Xoá cấu hình ứng dụng (~/.config) — chỉ dọn ~/.cache, không dọn
     ~/.config.
  3. Dọn mà không hỏi — mỗi nút dọn luôn hiện hộp xác nhận nêu rõ "sẽ xoá gì"
     trước khi làm.
  4. Gỡ bỏ ứng dụng — dọn kho gói cài chỉ xoá bản sao gói đã tải, không phải
     phần mềm đang dùng.

Lưu ý: dọn Thùng rác là VĨNH VIỄN — hãy chắc chắn trong thùng rác không còn
tệp bạn cần trước khi dọn."""

_ABOUT_BODY_EN = """Cleanup (nClean) frees up disk space by removing temporary JUNK — similar to
Windows Disk Cleanup / Storage Sense. Each item shows you how much can be
reclaimed first, and only cleans after you confirm.

Four things Cleanup can handle:

  • Trash (~/.local/share/Trash) — files you moved to the trash. Cleaning =
    permanent deletion (cannot be undone).
  • User cache (~/.cache) — temporary data apps create and rebuild as needed.
    Safe to remove; some apps may open a little slower next time.
  • Downloaded system packages (/var/cache/apt/archives) — copies of .deb
    packages downloaded during install/update. Removing them uninstalls
    nothing. Needs admin.
  • Old system logs (journald) — keeps the last 7 days, removes older
    entries. Needs admin.

SAFETY PROMISE — Cleanup NEVER:

  1. Deletes your documents (~/Documents, ~/Desktop, ~/Downloads, Pictures,
     Music…) — none of the items above touch those folders.
  2. Deletes app configuration (~/.config) — it only clears ~/.cache, never
     ~/.config.
  3. Cleans without asking — every clean button shows a confirmation stating
     exactly what will be deleted first.
  4. Uninstalls apps — cleaning the package cache only removes downloaded
     package copies, not the software you use.

Note: emptying the Trash is PERMANENT — make sure nothing you need is still
in the trash before cleaning."""

_VI: dict[str, str] = {
    "dondep.ui.window_title": "Dọn dẹp",
    "dondep.ui.header.title": "Dọn dẹp",
    "dondep.ui.header.subtitle": (
        "Lấy lại dung lượng ổ đĩa — xem trước lượng thu hồi được rồi dọn CÓ xác "
        "nhận. KHÔNG bao giờ xoá tài liệu của bạn."
    ),
    "dondep.ui.button.refresh_all": "Quét lại tất cả",
    "dondep.ui.button.refresh": "Quét lại",
    "dondep.ui.button.about": "Giới thiệu",
    "dondep.ui.about.title": "Giới thiệu — app Dọn dẹp làm gì",
    "dondep.ui.about.body": _ABOUT_BODY_VI,
    "dondep.ui.about.close": "Đóng",
    "dondep.ui.footer.disclaimer": (
        "Dọn dẹp chỉ xoá rác tạm (thùng rác, bộ nhớ đệm, gói cài đã tải, nhật "
        "ký cũ) — KHÔNG bao giờ đụng tới tài liệu, màn hình nền hay Tải về của "
        "bạn."
    ),
    "dondep.ui.status.scanning": "Đang quét…",
    "dondep.ui.status.working": "Đang dọn…",
    "dondep.ui.card.not_available_prefix": "KHÔNG DÙNG ĐƯỢC — ",
    "dondep.ui.card.hint_prefix": "Ghi chú: ",
    "dondep.ui.card.admin_note": "Cần quyền quản trị (sẽ hỏi mật khẩu).",
    "dondep.ui.card.trash.title": "Thùng rác",
    "dondep.ui.card.trash.button.clean": "Dọn sạch Thùng rác",
    "dondep.ui.card.trash.confirm": (
        "Dọn sạch Thùng rác?\n\nMọi tệp đang trong Thùng rác sẽ bị XOÁ VĨNH "
        "VIỄN, không khôi phục lại được. Việc này chỉ đụng tới thư mục Thùng "
        "rác — KHÔNG ảnh hưởng tài liệu, màn hình nền hay Tải về của bạn."
    ),
    "dondep.ui.card.cache.title": "Bộ nhớ đệm người dùng (~/.cache)",
    "dondep.ui.card.cache.button.clean": "Dọn bộ nhớ đệm",
    "dondep.ui.card.cache.confirm": (
        "Xoá bộ nhớ đệm người dùng (~/.cache)?\n\nĐây là dữ liệu tạm do ứng "
        "dụng tự tạo và tự dựng lại khi cần — xoá an toàn. KHÔNG đụng tới cấu "
        "hình (~/.config) hay tài liệu của bạn. Một vài ứng dụng có thể mở "
        "chậm hơn một chút ở lần chạy kế tiếp."
    ),
    "dondep.ui.card.apt.title": "Gói cài đã tải (apt)",
    "dondep.ui.card.apt.button.clean": "Dọn kho gói cài",
    "dondep.ui.card.apt.confirm": (
        "Xoá các gói cài đã tải của hệ thống (/var/cache/apt/archives)?\n\n"
        "Bạn sẽ được hỏi mật khẩu quản trị. Đây chỉ là bản sao các gói cài "
        "(.deb) đã tải — KHÔNG phải phần mềm đang dùng; xoá KHÔNG gỡ bỏ ứng "
        "dụng nào."
    ),
    "dondep.ui.card.journal.title": "Nhật ký hệ thống cũ",
    "dondep.ui.card.journal.button.clean": "Dọn nhật ký cũ (giữ 7 ngày)",
    "dondep.ui.card.journal.confirm": (
        "Dọn nhật ký hệ thống cũ, chỉ giữ lại 7 ngày gần nhất?\n\nBạn sẽ được "
        "hỏi mật khẩu quản trị. Chỉ xoá bản ghi nhật ký cũ để lấy lại dung "
        "lượng — KHÔNG ảnh hưởng tệp hay cài đặt của bạn."
    ),
    "dondep.ui.dialog.result.title_ok": "Hoàn tất",
    "dondep.ui.dialog.result.title_fail": "Không thực hiện được",
}

_EN: dict[str, str] = {
    "dondep.ui.window_title": "nClean",
    "dondep.ui.header.title": "nClean",
    "dondep.ui.header.subtitle": (
        "Free up disk space — preview what can be reclaimed, then clean WITH "
        "confirmation. It never deletes your documents."
    ),
    "dondep.ui.button.refresh_all": "Rescan all",
    "dondep.ui.button.refresh": "Rescan",
    "dondep.ui.button.about": "About",
    "dondep.ui.about.title": "About — what Cleanup does",
    "dondep.ui.about.body": _ABOUT_BODY_EN,
    "dondep.ui.about.close": "Close",
    "dondep.ui.footer.disclaimer": (
        "Cleanup only removes temporary junk (trash, cache, downloaded "
        "packages, old logs) — it never touches your documents, desktop, or "
        "Downloads."
    ),
    "dondep.ui.status.scanning": "Scanning…",
    "dondep.ui.status.working": "Cleaning…",
    "dondep.ui.card.not_available_prefix": "NOT AVAILABLE — ",
    "dondep.ui.card.hint_prefix": "Note: ",
    "dondep.ui.card.admin_note": "Needs admin (you'll be asked for a password).",
    "dondep.ui.card.trash.title": "Trash",
    "dondep.ui.card.trash.button.clean": "Empty Trash",
    "dondep.ui.card.trash.confirm": (
        "Empty the Trash?\n\nEvery file in the Trash will be PERMANENTLY "
        "deleted and cannot be recovered. This only touches the Trash folder — "
        "it does not affect your documents, desktop, or Downloads."
    ),
    "dondep.ui.card.cache.title": "User cache (~/.cache)",
    "dondep.ui.card.cache.button.clean": "Clear cache",
    "dondep.ui.card.cache.confirm": (
        "Clear the user cache (~/.cache)?\n\nThis is temporary data apps create "
        "and rebuild as needed — safe to remove. It does not touch your config "
        "(~/.config) or your documents. Some apps may open a little slower next "
        "time."
    ),
    "dondep.ui.card.apt.title": "Downloaded packages (apt)",
    "dondep.ui.card.apt.button.clean": "Clear package cache",
    "dondep.ui.card.apt.confirm": (
        "Remove downloaded system packages (/var/cache/apt/archives)?\n\nYou'll "
        "be asked for your admin password. These are just copies of downloaded "
        "(.deb) packages — not the software you use; removing them uninstalls "
        "nothing."
    ),
    "dondep.ui.card.journal.title": "Old system logs",
    "dondep.ui.card.journal.button.clean": "Clean old logs (keep 7 days)",
    "dondep.ui.card.journal.confirm": (
        "Clean old system logs, keeping only the last 7 days?\n\nYou'll be "
        "asked for your admin password. This only removes older log entries to "
        "reclaim space — it does not affect your files or settings."
    ),
    "dondep.ui.dialog.result.title_ok": "Done",
    "dondep.ui.dialog.result.title_fail": "Could not complete",
}

add_catalog(Lang.VI, _VI)
add_catalog(Lang.EN, _EN)
