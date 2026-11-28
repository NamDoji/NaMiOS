# Nghiên cứu Windows → NaMi (Vòng 2)

> Cuong #19434 (28/11/2026): "Các team tiếp tục nghiên cứu thêm Windows và nâng
> cấp lên NaMi." Tài liệu này = **danh sách tính năng/thói quen Windows 11 đáng
> bê sang NaMi**, xếp theo trạng thái thật trong repo + cách làm trên KDE/Linux.
> Bổ sung cho `WINDOWS11-PARITY.md` (vòng 1, thiên về shell/giao diện).
> Nguyên tắc: không gắn "xong" cho thứ chưa boot-test; `verified_on_host: NO`.

## A. ĐÃ CÓ trong repo (xác nhận bằng code, còn cần boot-test render)
| Thói quen Windows | NaMi (KDE) | Nguồn |
|---|---|---|
| Win+Shift+S chụp vùng | Spectacle `RectangularRegionScreenShot=Meta+Shift+S` | kglobalshortcutsrc:99 |
| Win+D ẩn/hiện desktop | `Show Desktop=Meta+D` | kglobalshortcutsrc:24 |
| Win+Tab Task View | Overview `Meta+Tab` (+Meta+W) | kglobalshortcutsrc:90 |
| Snap Win+mũi-tên | KWin Quick Tile 4 hướng | kglobalshortcutsrc |
| Ctrl+Shift+Esc Task Manager | plasma-systemmonitor | 0100-desktop-kde |
| Win+E / Win+L / Alt+F4 / Win+1..9 | đã gán | kglobalshortcutsrc |
| Windows Security | Trung tâm An toàn (nSecurity) + nút Tắt/Bật tường lửa | namios_antoan |
| Windows Update | Discover + apt + unattended-upgrades | 0100/0600 |
| File Explorer (địa chỉ, tab, ổ) | Dolphin (EditableUrl, tabs, NTFS/exFAT) | dolphinrc |

## B. BÊ SANG ĐỢT NÀY (vừa làm — code-only, chờ build+boot)
- **"Kết nối điện thoại" = KDE Connect** (tương đương **Phone Link** Win11):
  thông báo điện thoại hiện trên máy, gửi/nhận SMS, chia sẻ tệp/clipboard, dùng
  điện thoại làm điều khiển. Gói `kdeconnect` (0680) + hook 0312 đặt tên Việt.
  ⚠ Khi bật tường lửa cần mở cổng KDE Connect (1714–1764) — sẽ làm nút 1-chạm
  "Cho phép Kết nối điện thoại" trong nSecurity (chưa làm, tránh sửa firewall mù).

## B2. ĐÃ LÀM — wave "Windows parity vòng 2" (28/11/2026, code-only, chờ boot-test)
> Chỉ sửa 3 file config an toàn (additive/reversible), KHÔNG đụng package-lists,
> KHÔNG build. verified_on_host: NO cho tất cả. Mỗi mục có đối chiếu nguồn KDE.

- **Night light = KWin Night Color (mục 8)** — ✅ ĐÃ bật mặc định trong
  `etc/skel/.config/kwinrc`, thêm MỚI group `[NightColor]` ở cuối file (merge-safe,
  file chưa có group này): `Active=true · Mode=Times · NightTemperature=4500 ·
  MorningBeginFixed=0600 · EveningBeginFixed=1800` (ấm màn hình 18:00→06:00, lịch
  cố định không cần GPS → chạy cả offline/VM).
  - Đối chiếu nguồn (nhánh Plasma/6.3 = bản theo Debian 13 trixie):
    `nightlightsettings.kcfg` có `<group name="NightColor">` (Plasma 6 CHƯA đổi
    tên, dù KCM GUI đã là `kcm_nightlight`); `Mode=Times` là tên choice hợp lệ.
  - ⚠ ĐÃ SỬA so với bản gợi ý ban đầu: giờ dùng ĐÚNG **4 chữ số "hhmm"**
    (`0600`/`1800`), KHÔNG phải 6 chữ số `060000`/`180000`. Lý do: `readConfig()`
    trong `nightlightmanager.cpp` phân tích bằng
    `QTime::fromString(..., "hhmm")` — chuỗi 6 ký tự KHÔNG khớp → QTime rỗng →
    sai lịch. Default trong kcfg cũng là `0600`/`1800`.
- **Bảng emoji Win+. (mục 2)** — ✅ ĐÃ gán trong `kglobalshortcutsrc` (THÊM group
  mới ở cuối, không đụng binding cũ): `[org.kde.plasma.emojier.desktop]`
  `_launch=Meta+.⇥Meta+Ctrl+Alt+Shift+Space,...`. Mức tin cậy CAO — Meta+. là
  **mặc định upstream** do KDE khai trong
  `emojier/app/org.kde.plasma.emojier.desktop`: `X-KDE-Shortcuts=Meta+.,
  Meta+Ctrl+Alt+Shift+Space`. Dùng cùng cơ chế `_launch` theo desktop-file-id đã
  chạy cho Dolphin/Spectacle. Caveat: cần binary `plasma-emojier` được cài (kéo
  qua `task-kde-desktop`); nếu thiếu, Meta+. im lặng (fail-safe) — người test
  chạy `which plasma-emojier`.
- **"Mở Terminal tại đây" trong Dolphin (mục 5)** — ✅ ĐÃ tạo file MỚI
  `usr/share/kio/servicemenus/namios-open-terminal-here.desktop` (nhãn
  `Name[vi]=Mở Terminal tại đây`, `Exec=konsole --workdir %f`, cho
  `MimeType=inode/directory`). Konsole ĐÃ có trong package-lists
  (`0100-desktop-kde.list.chroot` dòng `konsole`) — KHÔNG cần thêm gói. Đường dẫn
  + định dạng KF6 đối chiếu `KDE/konsole desktop/CMakeLists.txt` (install vào
  `${KDE_INSTALL_DATADIR}/kio/servicemenus`) + mẫu `konsolerun.desktop` thật.
  KHÔNG trùng file Konsole ship (file đó chỉ cho `application/x-executable`).

- **Lịch sử clipboard Win+V (mục 1)** — 🔎 ĐỂ-DOC, CHƯA gán (cố ý, tránh nút
  chết). ĐÃ xác minh từ nguồn `plasma-workspace/klipper/klipper.cpp` (Plasma/6.3):
  action id = `show-on-mouse-pos` ("Show Clipboard Items at Mouse Position"),
  mặc định `KGlobalAccel::setGlobalShortcut(..., Qt::META | Qt::Key_V)` → **Win+V
  CHẠY SẴN out-of-the-box**, không cần gán gì để hoạt động. NHƯNG `KActionCollection`
  KHÔNG đặt `componentName` tường minh → **tên GROUP trong kglobalshortcutsrc
  không xác định được từ mã nguồn** (có thể là `klipper` thời Plasma 5 chạy riêng,
  hoặc `plasmashell` ở Plasma 6 do Klipper chạy trong tiến trình plasmashell).
  ➜ CẦN XÁC MINH group/key TRÊN HOST trước khi pin: chạy
  `kreadconfig6 --file kglobalshortcutsrc --group klipper --key show-on-mouse-pos`
  (và thử group `plasmashell`) sau khi boot; group nào trả về Meta+V thì đó là
  group đúng để chốt tường minh. Thà để trống còn hơn gán sai.

## C. ƯU TIÊN LÀM TIẾP (đề xuất, chưa làm — xin Cuong gật/sắp thứ tự)
1. ~~Lịch sử clipboard (Win+V)~~ → xem **B2**: Win+V=Meta+V đã chạy sẵn (mặc định
   upstream); chỉ còn xác minh GROUP trên host nếu muốn pin tường minh.
2. ~~Bảng emoji (Win+.)~~ → **ĐÃ LÀM** ở B2 (Meta+., đối chiếu nguồn upstream).
3. **Snap Layouts kiểu Win11** (di chuột vào nút phóng to → lưới bố cục) — KWin
   có tiling nâng cao (Meta+T) + script; cần boot-test để canh UX.
4. **Trung tâm thông báo + Lịch flyout** (Win+N) — Plasma có; canh cho quen tay.
5. ~~"Open Terminal here"~~ → **ĐÃ LÀM** ở B2 (service-menu nhãn Việt).
6. **Quét dọn đĩa (Disk Cleanup/Storage Sense)** — dựng công cụ nhỏ dọn cache/
   thùng rác/gói cũ (apt autoremove, dọn ~/.cache) với cảnh báo rõ.
7. **Nền tảng nhập OneDrive/Cloud** — gợi Nextcloud/cloud client cho người quen
   OneDrive (qua Trợ lý, trung thực là bản thay thế).
8. ~~Night light~~ → **ĐÃ LÀM** ở B2 (KWin Night Color, Mode=Times). Phần "Focus
   / Do Not Disturb" (im lặng thông báo) vẫn còn mở — cần khảo sát riêng.

## D. KHÔNG bê (nói thật)
- Windows Sandbox, WSL (NaMi là Linux gốc — dev chạy thẳng), Microsoft Store
  (thay bằng nStore/Discover), Cortana. Ghi rõ để không hứa sai.

## Trạng thái
- B: đã vào repo (commit đi kèm), `verified_on_host: NO` — fold vào build kế.
- B2 (28/11/2026): 3 file config đã sửa trong working tree, chờ lead review +
  commit (team này KHÔNG git add/commit/push, KHÔNG build):
  - `etc/skel/.config/kwinrc` — thêm group `[NightColor]` (Night light).
  - `etc/skel/.config/kglobalshortcutsrc` — thêm group
    `[org.kde.plasma.emojier.desktop]` (Win+.); KHÔNG xoá/sửa binding cũ.
  - `usr/share/kio/servicemenus/namios-open-terminal-here.desktop` — file MỚI
    (Mở Terminal tại đây).
  Tất cả `verified_on_host: NO` — additive + reversible.
- Còn mở: Win+V cần xác minh GROUP trên host (Meta+V đã chạy sẵn); Focus/Do Not
  Disturb; các mục C 3/4/6/7.
- C: chờ Cuong chọn thứ tự cho các mục còn lại.
