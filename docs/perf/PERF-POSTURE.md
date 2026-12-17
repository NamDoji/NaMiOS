# Thế trận hiệu năng NaMiOS — kiểm kê + đề xuất (giữ lợi thế RAM/boot)

- **Người thực hiện:** Tổ 4. **Ngày:** 17/12/2026. **verified_on_host: NO.**
- **Bối cảnh:** báo cáo cho thấy NaMiOS đang THẮNG Windows về RAM/CPU/swap.
  Mục tiêu tài liệu này: (1) ghi rõ VÌ SAO đang nhẹ để KHÔNG hồi quy, (2) xác
  nhận không có daemon nặng bật mặc định, (3) đề xuất (KHÔNG ép) posture
  zram/swap. Mọi thay đổi phải additive + reversible + có tài liệu.

## 1. Những "mỏ neo" đang giữ hệ nhẹ — ĐỪNG HỒI QUY

| Mục | Trạng thái mặc định | File | Vì sao nhẹ |
|-----|--------------------|------|-----------|
| KWin compositing | **TẮT** (`Enabled=false`, `OpenGLIsUnsafe=true`) | `includes.chroot/etc/skel/.config/kwinrc:30-31` | Không tốn GPU/RAM cho hiệu ứng trên VM/máy yếu; chỉ tự bật trên máy có GPU thật (một lần, qua `namios-auto-compositing.sh`). |
| Baloo (chỉ mục tệp) | **TẮT** (`Indexing-Enabled=false`) | `includes.chroot/etc/skel/.config/baloofilerc:5` | Baloo là thủ phạm kinh điển ngốn CPU/IO nền trên KDE — đã tắt sẵn. |
| Swap | **0** (không có zram/zswap/swapfile) | — (không có cấu hình nào) | Chính là lợi thế "swap=0" đang báo cáo. |
| Auto-upgrade nền | **Không** có `apt.conf.d/20auto-upgrades` | — | `unattended-upgrades` được cài (0180) nhưng KHÔNG có file bật chu kỳ tự nâng cấp → không có đợt apt nền ngốn CPU/mạng bất ngờ. |

→ **Khuyến nghị:** 4 mục trên là lý do hệ nhẹ. Bất kỳ ai định bật compositing/
baloo/zram/auto-upgrade mặc định PHẢI cân nhắc hồi quy RAM/boot và test lại.

## 2. Dịch vụ bật mặc định — kiểm kê (xác nhận KHÔNG có daemon nặng)

Hook bật dịch vụ (grep toàn repo):

- `hooks/normal/0715-printing-setup.hook.chroot:67` → `cups cups-browsed avahi-daemon ipp-usb`
- `hooks/normal/0730-connectivity-setup.hook.chroot:24` → `bluetooth NetworkManager`
- systemd tự kích hoạt: `systemd-timesyncd` (đồng bộ giờ — cần cho TLS/chứng chỉ).

| Dịch vụ | Nặng? | Biện minh giữ lại |
|---------|-------|-------------------|
| NetworkManager | Nhẹ | Bắt buộc cho Wi-Fi/LAN. |
| cups / cups-browsed | Nhẹ, phần lớn nhàn | In ấn — nghiệp vụ lõi (nhiều máy in VN). cups-browsed chỉ dò LAN định kỳ. |
| avahi-daemon | Nhẹ | mDNS cho máy in/quét driverless. |
| ipp-usb | Nhẹ, theo-sự-kiện | Máy in/đa-chức-năng USB driverless. |
| bluetooth (bluez) | Nhẹ | Chuột/bàn phím/tai nghe BT. |
| systemd-timesyncd | Rất nhẹ | Giờ đúng → TLS không lỗi. |

→ **Không có** daemon nặng kiểu baloo/akonadi/tracker/geoclue bật thường trực.
`packagekitd` (do Discover kéo theo) là **D-Bus activated** (chạy khi cần, không
thường trú). **Kết luận: không có trim bắt buộc nào ở tầng dịch vụ.**

## 3. Autostart mặc định — đã kiểm, KHÔNG trim

3 file trong `includes.chroot/etc/skel/.config/autostart/`:

- `namios-welcome.desktop` — wizard lần đầu; tự dừng sau khi "Hoàn tất"
  (marker `~/.config/namios/welcome.json`).
- `namios-auto-compositing.desktop` → `.sh` chạy **MỘT LẦN** rồi **tự xoá**
  `.desktop` (marker `auto-compositing-applied`); fail-closed trên VM.
- `namios-panel-polish.desktop` → chỉnh panel một lần (phase 2), tự dọn.

→ Tất cả là **one-shot, idempotent, tự gỡ** — KHÔNG phải daemon thường trú,
không ảnh hưởng RAM/boot sau phiên đầu. **KHÔNG trim** (vừa vô hại, vừa thuộc
cấu hình Plasma của tổ UI). Trim chúng sẽ phá thiết lập lần-đầu mà không được
lợi hiệu năng.

## 4. Đề xuất zram/swap (KHÔNG ép — cân nhắc, mặc định GIỮ swap=0)

**Khuyến nghị: GIỮ swap=0 làm mặc định** (đang là lợi thế). zram là một ĐÁNH
ĐỔI, không phải "thắng tự do":

- **zram giúp khi:** RAM vật lý thấp (≤4GB) + tải nặng → thay vì OOM-kill, nén
  trang nguội trong RAM (nhanh hơn swap đĩa nhiều). Giảm OOM trên máy yếu.
- **zram hại khi:** RAM đủ (≥8GB, nhóm máy đang "thắng") → tốn CPU nén/giải nén
  + chiếm một phần RAM làm backing → có thể LÀM XẤU chính chỉ số RAM/CPU đang
  thắng. Với swap=0 hiện tại, kernel reclaim page-cache trực tiếp, rất nhẹ.

**Nếu sau boot-test trên máy RAM thấp thấy OOM**, mới bật zram theo cách
additive/reversible (ĐỀ XUẤT, CHƯA áp):

```
# (ĐỀ XUẤT — chưa thêm) gói: zram-tools  (xác nhận apt-cache show trên build host)
# cấu hình reversible: /etc/default/zramswap  (ALGO=zstd, PERCENT=50)
#   → gỡ gói hoặc `systemctl disable zramswap` là hoàn tác sạch, không để lại swap đĩa.
```

Lý do KHÔNG ship sẵn: bật zram mặc định đổi hành vi bộ nhớ cho MỌI máy (kể cả
máy RAM cao đang thắng) → đúng loại "đoán rủi ro" mà luật dự án tránh. Chỉ bật
khi có dữ liệu OOM thật từ phần cứng mục tiêu.

**`vm.swappiness` / `vm.vfs_cache_pressure`:** với swap=0, `swappiness` vô
nghĩa; `vfs_cache_pressure` chỉnh sai có thể phản tác dụng trên máy RAM thấp →
KHÔNG đề xuất chỉnh mù. Để mặc định kernel.

## 5. Tóm tắt cho lead

- Thế trận hiệu năng ĐÃ tốt và được bảo vệ bởi 4 mỏ neo (§1). Không phát hiện
  daemon nặng bật mặc định (§2). Autostart là one-shot tự gỡ (§3).
- **Không có trim bắt buộc** — khuyến nghị chính là GIỮ NGUYÊN + đừng hồi quy.
- zram: **đề xuất KHÔNG bật mặc định**, giữ swap=0; chỉ bật reversible nếu
  boot-test máy RAM thấp cho thấy OOM thật (§4).
