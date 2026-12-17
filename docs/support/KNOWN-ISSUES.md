# Sự cố đã biết (Known Issues) — NaMiOS

**Mục đích:** ghi lại các sự cố đã PHÁT HIỆN TRÊN BOOT-TEST THẬT nhưng chưa
có bản vá chắc-chắn-đúng, kèm (1) triệu chứng đúng nguyên văn, (2) giả thuyết
nguyên nhân đã thu hẹp bằng bằng chứng trong repo, (3) **lệnh chẩn đoán chính
xác chạy trên máy thật**, (4) các ứng viên khắc phục cần kiểm chứng. Theo
nguyên tắc dự án (xem `docs/STATUS-U13-KIEM-KE.md` §"Quy ước trạng thái" và
CLAUDE.md "thà fail-closed hơn fail-silent; không giả lập để báo đạt"):
**một bản vá sai còn tệ hơn một mục known-issue trung thực.** Vì vậy ở đây
ưu tiên GHI CHÉP CHÍNH XÁC để vòng boot-test sau xác nhận, thay vì bật/tắt mù
một thiết lập chưa hiểu rõ.

**Quy ước:** mỗi mục ghi `verified_on_host: NO` cho tới khi có artifact chạy
trên phần cứng thật xác nhận cả nguyên nhân LẪN bản vá.

---

## KI-001 — Firefox treo (mất điều khiển) sau khi ngủ (suspend) ~1 giờ rồi đánh thức

- **Mức ưu tiên:** P1 (liên quan trực tiếp tới lớp P0 "ngủ/đánh thức" của
  U13-01/U13-06 — xem `docs/support/peripherals.md` §2.1: *"Pin, ngủ/đánh
  thức... Mất mạng/âm thanh sau resume là lỗi P0"*).
- **Trạng thái:** `investigated` — đã thu hẹp giả thuyết bằng bằng chứng
  trong repo; **CHƯA vá** (có chủ đích, xem §"Tại sao chưa vá"). `documented-only`.
- **Ngày ghi nhận:** 09/12/2026.
- **verified_on_host: NO.**

### Triệu chứng (nguyên văn boot-test, ô "Other" của phiếu báo cáo)

> "Sau khi sleep khoảng 1h, Firefox bị lỗi ... mất quyền điều khiển và phải
> tắt đi vào lại (không phải lúc nào cũng gặp)."

Nghĩa là: sau khi máy ngủ (suspend/sleep) khoảng 1 giờ rồi đánh thức, trình
duyệt **Firefox ESR** thỉnh thoảng (KHÔNG phải lần nào cũng gặp — **không
tái hiện ổn định**) trở nên không phản hồi (cửa sổ còn đó nhưng không bấm/cuộn
được), buộc phải tắt hẳn Firefox rồi mở lại mới dùng tiếp được. Các ứng dụng
khác và bản thân desktop vẫn hoạt động (chỉ Firefox bị).

### Bối cảnh kiến trúc (đã xác minh trong repo — quan trọng để loại trừ giả thuyết sai)

Phiên đồ hoạ mặc định của NaMiOS là **Plasma X11**, KHÔNG phải Wayland:

- `distro/live-build/config/hooks/normal/0400-qemu-desktop-autologin.hook.chroot`
  đặt SDDM `Session=plasmax11.desktop` và **đổi tên MỌI** phiên Wayland
  (`/usr/share/wayland-sessions/*.desktop` → `*.desktop.disabled`) ngay ở
  build-time, để Plasma 6 không khởi động nhánh Wayland (nhánh này cần GPU,
  crash-loop trên VM không GPU).
- `distro/live-build/config/package-lists/0100-desktop-kde.list.chroot` ghim
  tường minh `kwin-x11` để phiên X11 luôn có window manager.
- Hook khôi phục cho máy ĐÃ CÀI
  (`.../hooks/normal/0420-installed-sddm-restore.hook.chroot`) dọn autologin
  + ép-software-GL của bản Live, nhưng **KHÔNG** bật lại các phiên Wayland đã
  bị `.disabled` (chúng nằm sẵn trong squashfs mà Calamares copy nguyên bản).

→ **Kết luận:** trên cả bản Live LẪN máy đã cài, Firefox ESR chạy như một
**ứng dụng X11 thuần (native X11 client)**, KHÔNG qua XWayland, và **không có
compositor Wayland** nào trong hệ. Trên Debian, Firefox ESR chỉ bật backend
Wayland khi `MOZ_ENABLE_WAYLAND=1`; biến này **không được đặt ở bất kỳ đâu
trong repo** (đã grep toàn cục) → đúng với thực tế không có Wayland.

Điều này **loại trừ** giả thuyết thường gặp "(a) XWayland mất kết nối với
compositor sau DPMS/suspend" — vì ở đây không hề có XWayland/compositor
Wayland. Giả thuyết còn lại là nhánh X11 thuần (xem dưới).

### Giả thuyết nguyên nhân (đã thu hẹp)

**Nhiều khả năng nhất: tiến trình GPU của Firefox (WebRender) mất ngữ cảnh
GL/EGL khi đánh thức và bị treo** ("GPU process hang on resume"):

- Firefox hiện đại tách phần dựng hình ra một **GPU process** riêng
  (WebRender). Khi máy ngủ lâu rồi đánh thức, ngữ cảnh GL/EGL mà GPU process
  đang giữ có thể bị driver làm mất/không khôi phục được. Firefox tự khôi
  phục được khi GPU process **crash**, nhưng khi nó **treo mềm (hang, không
  crash)** thì không có cơ chế tự phát hiện → cả cửa sổ đứng hình tới khi
  người dùng tắt-mở lại. Cơ chế này khớp với mô tả "mất quyền điều khiển,
  phải tắt đi vào lại".
- **Vì sao "không phải lúc nào cũng gặp"?** Việc ngữ cảnh GL có bị mất hay
  không phụ thuộc driver GPU cụ thể, trạng thái máy lúc suspend, và thời
  lượng ngủ — nên lỗi mang tính **không xác định (intermittent)**, đúng như
  báo cáo.
- **Lưu ý khác biệt Live vs. máy đã cài:** bản Live ép software rendering
  (`LIBGL_ALWAYS_SOFTWARE=1`, hook 0400) nên ít dùng GPU process phần cứng →
  ít gặp hơn. Máy ĐÃ CÀI bị hook 0420 **gỡ** ép-software-GL → dùng GPU thật →
  dễ gặp dạng treo-GPU-sau-resume hơn. Boot-test "ngủ ~1h" nhiều khả năng
  diễn ra trên **máy đã cài / phần cứng thật**.
- Giả thuyết phụ (ít khả năng hơn, cần loại trừ khi chẩn đoán): kết nối X11
  (socket `$DISPLAY`) hoặc trạng thái màn hình (DPMS) sau resume làm Firefox
  đợi I/O vô hạn; hoặc tăng tốc giải mã video phần cứng (VA-API) giữ handle
  GPU qua suspend.

### CẢNH BÁO — KHÔNG đặt `MOZ_ENABLE_WAYLAND=1` để "thử chữa"

Đây là cám dỗ sai và **sẽ gây hồi quy nặng**: NaMiOS không có compositor
Wayland (phiên Wayland đã bị tắt build-time, xem trên). Ép Firefox sang
backend Wayland trên một hệ chỉ-có-X11 sẽ khiến Firefox không có Wayland
display để nối — kết quả tốt nhất là nó tự rơi về X11 (vô ích, không giải
quyết gì), xấu nhất là lỗi khởi động/hiển thị. Tuyệt đối **không** thêm biến
này như một "bản vá mù".

### Tại sao CHƯA vá (documented-only, có chủ đích)

Không có thiết lập Firefox nào thuộc loại "chuẩn mực, rủi ro thấp, hiểu rõ"
để khắc phục đúng "GPU process treo sau resume" mà không gây hồi quy:

- `gfx.webrender.software=true` (ép WebRender phần mềm): né lỗi GPU process
  nhưng **làm chậm render cho MỌI người dùng/MỌI tình huống** — hồi quy hiệu
  năng diện rộng để chữa một lỗi hiếm + chưa tái hiện ổn định. Không tương
  xứng.
- Tắt GPU process / `layers.gpu-process.enabled=false`: thay đổi hành vi dựng
  hình diện rộng, ảnh hưởng tất cả máy kể cả máy không hề gặp lỗi.
- Tắt tăng tốc video phần cứng: chỉ đúng nếu chẩn đoán xác nhận VA-API là thủ
  phạm — hiện chưa có bằng chứng.

Lỗi mang tính **không tái hiện ổn định + chỉ xảy ra sau resume**; theo luật
sprint (additive, fail-safe, không đoán rủi ro compositor/kernel/GPU),
**ghi chép để vòng boot-test sau xác nhận nguyên nhân rồi mới vá** là lựa
chọn đúng. Một bản vá sai ở đây tệ hơn một mục known-issue trung thực.

### Chẩn đoán trên máy THẬT (chạy đúng các lệnh này ở vòng boot-test sau)

Mở **Konsole** (terminal) trong phiên NaMiOS sau khi tái hiện được lỗi
(hoặc ngay sau một lần đánh thức), chạy:

1. **Xác nhận phiên là X11 (không phải Wayland):**
   ```sh
   echo "$XDG_SESSION_TYPE"        # kỳ vọng: x11
   echo "$WAYLAND_DISPLAY"         # kỳ vọng: rỗng
   echo "$MOZ_ENABLE_WAYLAND"      # kỳ vọng: rỗng (KHÔNG được đặt)
   ```
2. **Xác nhận Firefox đang là client X11, không phải XWayland:**
   trong Firefox mở `about:support`, tìm dòng **"Window Protocol"**
   → kỳ vọng hiển thị **`x11`** (nếu thấy `wayland`/`xwayland` thì bối cảnh
   kiến trúc đã thay đổi, xem lại §Bối cảnh).
3. **Xem Firefox có dùng GPU process / WebRender phần cứng không:**
   trong `about:support` xem mục **"Compositing"** (kỳ vọng `WebRender` nếu
   có GPU thật; `WebRender (Software)` nếu đang software-GL) và
   **"GPUProcessPid"** (có số = đang chạy GPU process riêng — nghi can chính).
4. **Bắt log quanh thời điểm lỗi:**
   ```sh
   journalctl -b -0 | grep -i firefox
   journalctl -b -0 | grep -iE 'drm|i915|amdgpu|nouveau|gpu reset|hung'
   journalctl -b -0 | grep -iE 'suspend|resume|PM: '
   ```
   Chú ý thông điệp "GPU reset", "GPU hang", "*ERROR* ... ring" của driver
   KMS ngay sau mốc resume.
5. **Xem Firefox có ghi nhận GPU process crash/hang không:**
   mở `about:crashes` trong Firefox (danh sách báo cáo sự cố); và thử bật log
   GPU khi chạy tay từ terminal để quan sát lúc tái hiện:
   ```sh
   MOZ_LOG='webrender:4,gfx:4' firefox-esr 2>~/ff-gpu.log
   # sau khi lỗi tái hiện: xem ~/ff-gpu.log tìm "device reset", "lost context"
   ```
6. **Phân biệt treo-GPU vs treo-toàn-tiến-trình:** khi Firefox đang treo, từ
   terminal:
   ```sh
   pidof firefox-esr        # còn tiến trình không?
   # thử nhẹ nhàng yêu cầu vẽ lại; nếu chỉ GPU process treo, parent vẫn sống
   ```

### Ứng viên khắc phục cần KIỂM CHỨNG trên host (chỉ bật khi chẩn đoán xác nhận đúng thủ phạm — chưa áp dụng)

Xếp theo thứ tự ít-rủi-ro → nhiều-rủi-ro. **Chỉ áp dụng MỘT khi boot-test đã
xác nhận nguyên nhân tương ứng, và áp dụng additive (drop-in, có comment,
verified_on_host: NO).**

| # | Ứng viên | Khi nào áp dụng | Rủi ro / hồi quy |
|---|----------|-----------------|------------------|
| M1 | Nếu lỗi CHỈ xuất hiện khi dùng GPU phần cứng (bước 3 thấy `GPUProcessPid`): thử `gfx.webrender.software=true` **chỉ như thử nghiệm chẩn đoán tạm** để xác nhận GPU process là thủ phạm | Sau khi bước 4/5 thấy dấu hiệu mất ngữ cảnh GL quanh resume | Hồi quy hiệu năng render diện rộng nếu để vĩnh viễn — KHÔNG ship mặc định |
| M2 | Nếu VA-API (giải mã video phần cứng) là thủ phạm (log driver reset lúc đang/đã phát video): tắt `media.ffmpeg.vaapi.enabled` | Chỉ khi log xác nhận liên quan giải mã video | Mất tăng tốc video phần cứng (tốn CPU hơn khi xem video) |
| M3 | Nếu là lỗi mất ngữ cảnh GL ở tầng driver/kernel (dmesg "GPU reset"): đây KHÔNG phải lỗi Firefox → nâng lên nhóm kernel/driver (U13-01), không vá ở Firefox | Khi bước 4 thấy driver KMS reset GPU | Ngoài phạm vi team Ổn định app; cần đội kernel/driver |

Nếu vòng boot-test tới xác nhận một trong các ứng viên trên là đúng-và-an-toàn,
khi đó mới cân nhắc ship drop-in Firefox (ví dụ một file `user.js` hệ thống
hoặc policy preference) một cách additive, kèm comment giải thích và
`verified_on_host: NO` cho tới khi boot-test kế tiếp xác nhận bản vá.

### Phạm vi cấu hình liên quan (để người sửa sau định vị nhanh)

- Chính sách Firefox hiện có:
  `distro/live-build/config/includes.chroot/etc/firefox-esr/policies/policies.json`
  (hiện chỉ đặt mặc định riêng-tư/telemetry; **không** đụng gì tới GPU/Wayland).
- Session/ép-GL: hook 0400 (Live) và hook 0420 (máy đã cài) nêu ở §Bối cảnh.
- **KHÔNG** sửa `kwinrc` / compositor để "thử chữa" lỗi này (luật sprint:
  không đoán rủi ro compositor; lỗi ở phía client Firefox, không phải KWin).

### Làm sâu chẩn đoán (Tổ 4 — 17/12/2026): xét nghiệm QUYẾT ĐỊNH treo-mềm vs crash + cách tái hiện tất định

Bổ sung (ADDITIVE — không thay phần trên) ba thứ còn thiếu để vòng boot-test
sau KẾT LUẬN được thủ phạm thay vì chỉ "nhiều khả năng". `verified_on_host: NO.`

**(A) Tái hiện TẤT ĐỊNH thay vì chờ "~1h" ngẫu nhiên.** Dùng `rtcwake` để ngủ
đúng 1 giờ rồi tự đánh thức (bỏ được yếu tố "không phải lúc nào cũng gặp" khi
test): mở Firefox + vài tab có nội dung động/video, rồi chạy

```sh
sudo rtcwake -m mem -s 3600     # suspend-to-RAM, tự thức sau 3600s
# (máy không hỗ trợ -m mem thì thử -m freeze; không có rtcwake thì gập nắp 1h)
```

Sau khi thức, thử bấm/cuộn Firefox NGAY — nếu treo thì chạy tiếp (B)/(C).

**(B) Xét nghiệm QUYẾT ĐỊNH "treo GPU process (mềm)" — vừa chẩn đoán vừa là
cách thoát KHÔNG phải tắt cả trình duyệt.** Firefox **tự khởi động lại GPU
process khi nó CRASH**, nhưng **KHÔNG có watchdog cho trường hợp GPU process
TREO MỀM (hang, không crash)** — đây chính là lỗ hổng khớp triệu chứng. Vì
vậy, ÉP GPU process crash một cách có kiểm soát sẽ (1) chứng minh thủ phạm là
GPU process chứ không phải tiến trình cha, và (2) khôi phục Firefox NGAY mà
không mất phiên/không phải "tắt đi vào lại":

```sh
# Lấy PID GPU process: about:support > "GPUProcessPid", hoặc:
pgrep -af 'firefox-esr.*-contentproc.*tab' >/dev/null  # tham khảo
ps -C firefox-esr -o pid,ppid,stat,wchan:24,args | grep -i 'gpu\|GPU'
kill -ABRT <GPUProcessPid>     # ép crash CÓ KIỂM SOÁT (Firefox sẽ tái tạo nó)
```

→ Nếu cửa sổ Firefox **phản hồi lại NGAY** sau `kill -ABRT` = xác nhận
**"GPU process treo mềm sau resume"** (ứng viên M1 đúng). Nếu KHÔNG cải thiện
= không phải GPU process → chuyển sang (C).

**(C) Phân biệt treo-GPU với "tiến trình CHA kẹt I/O X11/DPMS" (giả thuyết
phụ ở §Giả thuyết).** Soi tiến trình CHA đang ngủ ở đâu trong kernel:

```sh
PP=$(pgrep -o firefox-esr)                 # PID tiến trình cha (cũ nhất)
cat /proc/$PP/wchan; echo                   # hàm kernel đang chờ (vd ep_poll, 0 nếu chạy)
sudo cat /proc/$PP/stack 2>/dev/null        # stack kernel (cần quyền) — chờ ở GL/DRM hay socket?
ps -o pid,stat,wchan:32,args -p $PP         # STAT 'D' = ngủ không ngắt được (thường I/O/driver)
```

→ `wchan` trỏ tới `drm`/`i915`/`dma_fence_wait`/`ttm` + STAT `D` quanh mốc
resume = mất ngữ cảnh GL ở tầng driver (nghiêng M1/M3). `wchan` trỏ
`unix_stream_read`/`ep_poll` (đợi socket `$DISPLAY`) = giả thuyết phụ X11, KHÔNG
phải GPU → KHÔNG áp M1/M2 (sẽ vá nhầm).

**(D) Siết quy kết tầng kernel/driver (làm rõ khi nào thuộc M3, ngoài team
app).** Kiểm đếm GPU-reset của driver KMS quanh mốc resume:

```sh
dmesg -T | grep -iE 'gpu reset|ring .* timeout|\*ERROR\*|drm:.*hang|amdgpu:.*reset|i915:.*reset'
ls -1 /sys/class/drm/                        # xác định card (card0…) + driver
# i915: cat /sys/kernel/debug/dri/0/i915_gpu_info 2>/dev/null | head   (cần debugfs mount)
```

→ Có dòng "GPU reset/hang" ĐÚNG sau timestamp resume = lỗi driver/kernel (M3),
**không vá ở Firefox** — nâng cho đội kernel/driver (U13-01). Nếu Firefox treo
NHƯNG dmesg SẠCH (không reset) = nghiêng "GPU process treo mềm ở userspace"
(M1), không phải lỗi kernel.

**Hệ quả cho bản vá (vẫn CHƯA áp — chờ boot-test chốt bằng B/C/D):**
nếu (B) xác nhận treo-mềm-GPU-process, ứng viên vá ÍT hồi quy nhất KHÔNG phải
`gfx.webrender.software=true` (hồi quy diện rộng, xem bảng M1) mà là **tài
liệu hoá thao tác `kill -ABRT <GPUProcessPid>` như cách thoát tức thời** cho
support/người dùng, trong khi chờ bản vá driver thượng nguồn — đây là biện
pháp *không đổi mặc định cho ai*, đúng tinh thần additive/fail-safe. Chỉ cân
nhắc đổi preference (M1/M2) nếu boot-test cho thấy lỗi xảy ra THƯỜNG XUYÊN
trên phần cứng mục tiêu, và khi đó ship dưới dạng drop-in `policies.json`/
`user.js` additive, có comment, `verified_on_host: NO` tới vòng kế tiếp.
