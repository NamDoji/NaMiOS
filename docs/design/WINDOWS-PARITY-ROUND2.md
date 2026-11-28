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

## C. ƯU TIÊN LÀM TIẾP (đề xuất, chưa làm — xin Cuong gật/sắp thứ tự)
1. **Lịch sử clipboard (Win+V)** — KDE có sẵn (Klipper/clipboard applet); chỉ cần
   GÁN đúng phím + action id. 🔎 cần xác minh action id trên host trước khi gán
   (tránh nút chết). Giá trị cao, thói quen phổ biến.
2. **Bảng emoji (Win+.)** — KDE có bộ chọn emoji; gán Meta+. (cần xác minh id).
3. **Snap Layouts kiểu Win11** (di chuột vào nút phóng to → lưới bố cục) — KWin
   có tiling nâng cao (Meta+T) + script; cần boot-test để canh UX.
4. **Trung tâm thông báo + Lịch flyout** (Win+N) — Plasma có; canh cho quen tay.
5. **"Open Terminal here" / "Mở PowerShell tại đây"** trong Dolphin — thường có
   sẵn (Konsole); xác nhận + đổi nhãn Việt.
6. **Quét dọn đĩa (Disk Cleanup/Storage Sense)** — dựng công cụ nhỏ dọn cache/
   thùng rác/gói cũ (apt autoremove, dọn ~/.cache) với cảnh báo rõ.
7. **Nền tảng nhập OneDrive/Cloud** — gợi Nextcloud/cloud client cho người quen
   OneDrive (qua Trợ lý, trung thực là bản thay thế).
8. **Night light / Focus (Do Not Disturb)** — KWin Night Color + chế độ tập
   trung; gán + nhãn Việt.

## D. KHÔNG bê (nói thật)
- Windows Sandbox, WSL (NaMi là Linux gốc — dev chạy thẳng), Microsoft Store
  (thay bằng nStore/Discover), Cortana. Ghi rõ để không hứa sai.

## Trạng thái
- B: đã vào repo (commit đi kèm), `verified_on_host: NO` — fold vào build kế.
- C: chờ Cuong chọn thứ tự; mục 1–2 cần xác minh action id trên máy thật trước
  khi gán (không gán mù để tránh nút chết).
