"""Catalog song ngữ riêng của ``namios_antoan`` — đăng ký qua
``namios_i18n.add_catalog`` khi import (đúng quy ước các module khác, xem
``namios_assistant._i18n``). KHÔNG sửa trực tiếp ``namios_i18n/locale/
{vi,en}.json`` (sở hữu bởi ``namios_i18n``).

Nhóm key: ``antoan.ui.*`` (chrome giao diện PySide6, ``ui.py``) +
``antoan.ui.about.*`` (nội dung "Giới thiệu" — giải thích mô hình bảo vệ
Linux + tuyên bố giới hạn trung thực, SEC-1 acceptance criteria)."""

from __future__ import annotations

from namios_i18n import Lang, add_catalog

__all__: list[str] = []

_ABOUT_BODY_VI = """NaMi KHÔNG có một "phần mềm diệt virus" chạy nền 24/7 kiểu Windows —
thay vào đó, Linux tự bảo vệ bằng NHIỀU LỚP kết hợp với nhau:

  • Quyền người dùng thường (không chạy hằng ngày bằng quyền quản trị) — một
    chương trình độc hại thường không tự nâng được quyền để phá cả máy.
  • Tường lửa (UFW) chặn kết nối lạ ĐẾN máy bạn.
  • AppArmor giới hạn những gì một ứng dụng CÓ hồ sơ được phép làm.
  • Tự động cập nhật bản vá bảo mật — vá sớm các lỗ hổng đã biết.
  • Quét virus (ClamAV) THEO YÊU CẦU khi bạn nghi ngờ một tệp/thư mục cụ
    thể — không quét thường trú (xem lý do trong thẻ "Quét virus").
  • Sao lưu (Kup) để có đường phục hồi khi có sự cố, kể cả sự cố không liên
    quan tới virus (ổ cứng hỏng, xoá nhầm, lỗi cập nhật).

TUYÊN BỐ GIỚI HẠN TRUNG THỰC — 7 điều Trung tâm An toàn KHÔNG hứa:

  1. KHÔNG hứa chống được 100% virus/mã độc, kể cả khi ClamAV vừa báo "sạch".
  2. "Quét sạch" KHÔNG phải bằng chứng máy không bị xâm nhập — ClamAV chỉ
     nhận diện mẫu đã biết, không phát hiện được mọi kỹ thuật tấn công.
  3. ClamAV CHỈ quét theo yêu cầu (on-demand) — KHÔNG quét thường trú; một
     tệp độc hại có thể nằm trên đĩa một thời gian trước khi bạn chủ động
     quét nó.
  4. AppArmor KHÔNG phải tường chặn tuyệt đối — chỉ ứng dụng ĐÃ CÓ hồ sơ mới
     bị giới hạn; ứng dụng chưa có hồ sơ riêng vẫn chạy với quyền người dùng
     bình thường.
  5. Tường lửa mặc định chỉ chặn kết nối ĐẾN — không chặn được mã độc đã
     chạy sẵn trên máy tự kết nối RA ngoài (chiều kết nối ra ngoài mặc định
     vẫn được cho phép).
  6. Sao lưu KHÔNG tự động nếu bạn chưa từng mở Cài đặt Sao lưu để chọn ổ
     đích — chưa cấu hình thì chưa có bản sao lưu nào để phục hồi.
  7. Cập nhật tự động chỉ áp dụng gói trong nhóm bảo mật (-security), KHÔNG
     tự khởi động lại máy — một số bản vá (nhân/thư viện lõi) cần bạn tự
     khởi động lại mới có hiệu lực đầy đủ.

Hãy luôn cẩn trọng khi mở tệp tải về, cắm USB lạ, hoặc chạy ứng dụng Windows
qua Wine — đây là những nguồn phổ biến mang mã không an toàn mà không công
cụ nào chặn được tuyệt đối."""

_ABOUT_BODY_EN = """NaMi does not run a 24/7 "antivirus" background service like Windows —
instead, Linux protects itself through SEVERAL LAYERS working together:

  • Regular user permissions (you don't run as admin day to day) — malware
    usually cannot escalate privileges to take over the whole machine.
  • Firewall (UFW) blocks unsolicited incoming connections.
  • AppArmor restricts what an application WITH a profile is allowed to do.
  • Automatic security patches — known vulnerabilities get patched early.
  • ClamAV virus scan ON DEMAND, when you suspect a specific file/folder —
    not an always-on scan (see the "Virus scan" card for why).
  • Backup (Kup) gives you a recovery path for incidents unrelated to
    viruses too (disk failure, accidental deletion, a bad update).

HONEST LIMITATIONS STATEMENT — 7 things this Security Center never promises:

  1. It does NOT promise to block 100% of viruses/malware, even right after
     ClamAV reports "clean".
  2. A "clean scan" is NOT proof the machine was never compromised — ClamAV
     only recognizes known signatures, not every attack technique.
  3. ClamAV is ON-DEMAND ONLY — no always-on scanning; a malicious file can
     sit on disk for a while before you actively scan it.
  4. AppArmor is NOT an absolute wall — only applications that already have
     a profile are restricted; apps without one run with normal user rights.
  5. The default firewall only blocks INCOMING connections — it cannot stop
     malware already running on the machine from connecting OUT (outgoing
     is allowed by default).
  6. Backups do NOT happen automatically until you open Backup Settings and
     pick a destination — with nothing configured, there is nothing to
     restore from.
  7. Automatic updates only apply security-pocket packages and never reboot
     the machine for you — some patches (kernel/core libraries) only fully
     take effect after you restart.

Always be careful with downloaded files, unknown USB drives, or Windows apps
run through Wine — these are common sources of unsafe code that no tool can
block with absolute certainty."""

_VI: dict[str, str] = {
    "antoan.ui.window_title": "Trung tâm An toàn",
    "antoan.ui.header.title": "Trung tâm An toàn",
    "antoan.ui.header.subtitle": (
        "Xem trạng thái THẬT của máy (cập nhật, tường lửa, AppArmor, quét virus, "
        "sao lưu) và mở đúng công cụ — không có dấu tích xanh giả."
    ),
    "antoan.ui.button.refresh_all": "Làm mới tất cả",
    "antoan.ui.button.refresh": "Làm mới",
    "antoan.ui.button.about": "Giới thiệu",
    "antoan.ui.about.title": "Giới thiệu — mô hình bảo vệ của NaMi",
    "antoan.ui.about.body": _ABOUT_BODY_VI,
    "antoan.ui.about.close": "Đóng",
    "antoan.ui.footer.disclaimer": (
        "NaMi KHÔNG hứa chống được 100% virus/mã độc. Hãy cẩn trọng với tệp "
        "tải về, USB lạ, và app Windows chạy qua Wine."
    ),
    "antoan.ui.status.checking": "Đang kiểm tra…",
    "antoan.ui.status.working": "Đang xử lý…",
    "antoan.ui.card.update.title": "Cập nhật",
    "antoan.ui.card.update.button.open": "Mở Trung tâm cập nhật",
    "antoan.ui.card.firewall.title": "Tường lửa (UFW)",
    "antoan.ui.card.firewall.button.enable": "Bật tường lửa",
    "antoan.ui.card.firewall.button.disable": "Tắt tường lửa",
    "antoan.ui.card.firewall.button.detail": "Xem chi tiết luật (cần quyền quản trị)",
    "antoan.ui.card.firewall.confirm_enable": (
        "Bật tường lửa (UFW)? Bạn sẽ được yêu cầu nhập mật khẩu quản trị. "
        "Việc này chặn kết nối lạ đến máy bạn, không ảnh hưởng kết nối ra "
        "ngoài (web, tải tệp, v.v.)."
    ),
    "antoan.ui.card.firewall.confirm_disable": (
        "Tắt tường lửa (UFW)? Bạn sẽ được yêu cầu nhập mật khẩu quản trị. "
        "Khi tắt, máy sẽ KHÔNG còn chặn kết nối lạ đến — chỉ nên tắt khi bạn "
        "thật sự cần (ví dụ để gỡ lỗi mạng) rồi bật lại sau."
    ),
    "antoan.ui.card.kdeconnect.title": "Kết nối điện thoại (Phone Link)",
    "antoan.ui.card.kdeconnect.button.allow": "Cho phép Kết nối điện thoại",
    "antoan.ui.card.kdeconnect.button.deny": "Chặn lại (gỡ cho phép)",
    "antoan.ui.card.kdeconnect.confirm_allow": (
        "Cho phép Kết nối điện thoại? Thao tác này MỞ dải cổng 1714–1764 (cả "
        "TCP lẫn UDP) trên tường lửa để điện thoại trong CÙNG mạng LAN (Wi-Fi "
        "nhà bạn) ghép đôi và trao đổi dữ liệu với máy — giống Phone Link của "
        "Windows. CHỈ bật nếu bạn thật sự dùng Kết nối điện thoại (đã/đang cài "
        "app KDE Connect trên điện thoại và sẽ ghép đôi thủ công). Chỉ áp dụng "
        "trong mạng nội bộ, KHÔNG mở máy ra Internet. Bạn sẽ được yêu cầu nhập "
        "mật khẩu quản trị (có thể hỏi 2 lần, cho TCP và UDP)."
    ),
    "antoan.ui.card.kdeconnect.confirm_deny": (
        "Chặn lại cổng Kết nối điện thoại? Thao tác này GỠ dải cổng 1714–1764 "
        "(cả TCP lẫn UDP) khỏi tường lửa — điện thoại sẽ KHÔNG còn kết nối "
        "được tới máy qua Kết nối điện thoại nữa. Bạn sẽ được yêu cầu nhập mật "
        "khẩu quản trị."
    ),
    "antoan.ui.card.apparmor.title": "AppArmor",
    "antoan.ui.card.apparmor.button.detail": "Xem chi tiết hồ sơ đang nạp (cần quyền quản trị)",
    "antoan.ui.card.antivirus.title": "Quét virus (ClamAV)",
    "antoan.ui.card.antivirus.button.scan": "Quét thư mục này…",
    "antoan.ui.card.antivirus.button.update_sig": "Cập nhật chữ ký",
    "antoan.ui.card.antivirus.dialog_title": "Chọn thư mục cần quét",
    "antoan.ui.card.antivirus.scanning": "Đang quét — có thể mất vài phút tuỳ số lượng tệp…",
    "antoan.ui.card.backup.title": "Sao lưu (Kup)",
    "antoan.ui.card.backup.button.open": "Mở Cài đặt Sao lưu",
    "antoan.ui.dialog.result.title_ok": "Hoàn tất",
    "antoan.ui.dialog.result.title_fail": "Không thực hiện được",
    "antoan.ui.card.not_installed_prefix": "CHƯA CÀI — ",
    "antoan.ui.card.install_hint_prefix": "Cách cài: ",
}

_EN: dict[str, str] = {
    "antoan.ui.window_title": "nSecurity",
    "antoan.ui.header.title": "nSecurity",
    "antoan.ui.header.subtitle": (
        "See the REAL status of this machine (updates, firewall, AppArmor, "
        "virus scan, backup) and open the right tool — no fake green checks."
    ),
    "antoan.ui.button.refresh_all": "Refresh all",
    "antoan.ui.button.refresh": "Refresh",
    "antoan.ui.button.about": "About",
    "antoan.ui.about.title": "About — NaMi's protection model",
    "antoan.ui.about.body": _ABOUT_BODY_EN,
    "antoan.ui.about.close": "Close",
    "antoan.ui.footer.disclaimer": (
        "NaMi does NOT promise to block 100% of viruses/malware. Be careful "
        "with downloaded files, unknown USB drives, and Windows apps run "
        "through Wine."
    ),
    "antoan.ui.status.checking": "Checking…",
    "antoan.ui.status.working": "Working…",
    "antoan.ui.card.update.title": "Updates",
    "antoan.ui.card.update.button.open": "Open Update Center",
    "antoan.ui.card.firewall.title": "Firewall (UFW)",
    "antoan.ui.card.firewall.button.enable": "Enable firewall",
    "antoan.ui.card.firewall.button.disable": "Disable firewall",
    "antoan.ui.card.firewall.button.detail": "View rule details (needs admin)",
    "antoan.ui.card.firewall.confirm_enable": (
        "Enable the firewall (UFW)? You'll be asked for your admin "
        "password. This blocks unsolicited incoming connections; it does not "
        "affect outgoing connections (browsing, downloads…)."
    ),
    "antoan.ui.card.firewall.confirm_disable": (
        "Disable the firewall (UFW)? You'll be asked for your admin "
        "password. While disabled, the machine will NOT block unsolicited "
        "incoming connections — only disable it when you truly need to (e.g. "
        "network debugging) and re-enable it afterwards."
    ),
    "antoan.ui.card.kdeconnect.title": "Phone connection (KDE Connect)",
    "antoan.ui.card.kdeconnect.button.allow": "Allow phone connection",
    "antoan.ui.card.kdeconnect.button.deny": "Block again (remove)",
    "antoan.ui.card.kdeconnect.confirm_allow": (
        "Allow phone connection? This OPENS the 1714–1764 port range (both TCP "
        "and UDP) on the firewall so a phone on the SAME LAN (your home Wi-Fi) "
        "can pair and exchange data with this machine — like Windows' Phone "
        "Link. Only enable this if you actually use the phone connection (the "
        "KDE Connect app installed on your phone and you will pair manually). "
        "It applies to the local network only and does NOT expose the machine "
        "to the Internet. You'll be asked for your admin password (possibly "
        "twice, for TCP and UDP)."
    ),
    "antoan.ui.card.kdeconnect.confirm_deny": (
        "Block the phone-connection ports again? This REMOVES the 1714–1764 "
        "port range (both TCP and UDP) from the firewall — phones will no "
        "longer be able to connect to this machine via the phone connection. "
        "You'll be asked for your admin password."
    ),
    "antoan.ui.card.apparmor.title": "AppArmor",
    "antoan.ui.card.apparmor.button.detail": "View loaded profiles (needs admin)",
    "antoan.ui.card.antivirus.title": "Virus scan (ClamAV)",
    "antoan.ui.card.antivirus.button.scan": "Scan this folder…",
    "antoan.ui.card.antivirus.button.update_sig": "Update signatures",
    "antoan.ui.card.antivirus.dialog_title": "Choose a folder to scan",
    "antoan.ui.card.antivirus.scanning": "Scanning — this can take a few minutes depending on file count…",
    "antoan.ui.card.backup.title": "Backup (Kup)",
    "antoan.ui.card.backup.button.open": "Open Backup settings",
    "antoan.ui.dialog.result.title_ok": "Done",
    "antoan.ui.dialog.result.title_fail": "Could not complete",
    "antoan.ui.card.not_installed_prefix": "NOT INSTALLED — ",
    "antoan.ui.card.install_hint_prefix": "How to install: ",
}

add_catalog(Lang.VI, _VI)
add_catalog(Lang.EN, _EN)
