# verified_on_host: NO
"""``namios_dondep`` — app Dọn dẹp (nClean): tương đương Disk Cleanup /
Storage Sense của Windows. Hiển thị chỗ chiếm dung lượng CÓ THỂ THU HỒI
(Thùng rác, bộ nhớ đệm ~/.cache, gói cài đã tải của apt, nhật ký hệ thống cũ)
và dọn CÓ XÁC NHẬN — KHÔNG BAO GIỜ xoá tài liệu người dùng.

Cùng quy ước ``namios_antoan``/``namios_assistant``: ``probes``/``actions``
là Python thuần (test được không cần PySide6/display); ``ui``/``__main__``
CHỈ chạy trên desktop session thật có PySide6 + display.

AN TOÀN TỐI THƯỢNG: mọi hành động xoá tự kiểm tra an toàn đường dẫn trước khi
làm (``actions._is_safe_purge_root``/``_is_safe_trash_dir``) và chỉ đụng tới
bốn vùng rác tạm đã nêu — KHÔNG đụng ~/Documents, ~/Desktop, ~/Downloads hay
~/.config."""

from __future__ import annotations

from namios_dondep import _i18n as _i18n  # noqa: F401  (đăng ký catalog i18n khi import)
from namios_dondep.actions import CleanResult
from namios_dondep.probes import SpaceReport

__all__ = ["SpaceReport", "CleanResult"]
