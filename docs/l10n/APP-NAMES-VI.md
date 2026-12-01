# Tên tiếng Việt cho ứng dụng cài sẵn (menu Bắt đầu)

Mục tiêu "chất Việt": tên + mô tả app cài sẵn hiện bằng tiếng Việt quen tay.
Tài liệu này chốt **ai Việt-hoá app nào**, để không trùng/không giẫm nhau.

verified_on_host: NO (chưa đối chiếu trên ISO/boot thật).

## App do hook 0314-app-names-vi xử lý (file mới của tài liệu này)

| App | File .desktop (dò nhiều ứng viên) | Name[vi] | GenericName[vi] | Comment[vi] | Nguồn |
|---|---|---|---|---|---|
| System Settings | `systemsettings.desktop`, `org.kde.systemsettings.desktop`, `systemsettings5.desktop` | Cài đặt hệ thống | Cấu hình máy tính | Tùy chỉnh giao diện, âm thanh, mạng, màn hình, người dùng và phần cứng | KDE (GPL/LGPL); `task-kde-desktop` |

Cơ chế: chèn `KEY[vi]=` ngay sau dòng `KEY=` đầu tiên (fail-safe, idempotent,
`grep` guard). Nếu bản gói đã có `Name[vi]` upstream ("Thiết lập hệ thống") thì
hook **bỏ qua**, không ghi đè — đúng chủ đích "chỉ lấp chỗ".

## App ĐÃ được Việt-hoá tên ở hook KHÁC — 0314 KHÔNG đụng (tránh trùng)

| App | Hook đã làm | Name[vi] đã có |
|---|---|---|
| Dolphin | 0454 | Tệp |
| Kate | 0454 | Soạn thảo |
| Gwenview | 0454 | Ảnh |
| Ark | 0454 | Nén |
| Spectacle | 0454 | Chụp màn hình |
| KCalc | 0454 | Máy tính |
| Konsole | 0454 | Dòng lệnh |
| Discover | 0454 | Cửa hàng ứng dụng |
| Firefox | 0454 | Trình duyệt web |
| Okular | 0453 | PDF |
| VLC | 0455 | Nhạc & Video |
| LibreOffice | 0450 | nDoc/nSheet/nSlide… |
| Thunderbird | 0452 | nMail |
| KDE Connect | 0312 | Kết nối điện thoại |
| plasma-systemmonitor, kinfocenter | 0130 (shadow) | GenericName/Comment[vi] |

Lưu ý thứ tự: **0454 chạy SAU 0314**, và 0454 ghi `Name[vi]=` ở cả
`/usr/share` lẫn `/usr/local/share` — nên nếu 0314 có thêm `Name[vi]` cho các
app trên thì cũng bị 0454 ghi đè. Vì vậy mọi app trong bảng này được 0314 **chủ
động bỏ qua**. Nếu muốn ĐỔI chữ (ví dụ Dolphin "Tệp" → "Trình quản lý Tệp") thì
sửa trong **0454**, không thêm hook mới.

## App trong danh sách curated nhưng KHÔNG cài → bỏ

Elisa, Haruna, mpv, KSystemLog, KWrite: không có trong `package-lists/*` (player
mặc định là **VLC**; `kwrite` không thêm vì đã có `kate`). Không tạo `Name[vi]`
cho `.desktop` không tồn tại.
