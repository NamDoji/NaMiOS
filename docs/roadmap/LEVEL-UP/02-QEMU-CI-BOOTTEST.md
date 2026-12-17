# LEVEL-UP 02 — Boot-test ISO tự động trong QEMU trên GitHub Actions

**Trạng thái tài liệu:** `verified_on_host: NO` — đây là tài liệu THIẾT KẾ + NGHIÊN CỨU.
Chưa có workflow/script mới nào được tạo hay chạy. Mọi đoạn YAML/bash bên dưới là
**phác thảo** để review, không phải file đã triển khai. Không đổi CI/OS, không commit,
không build trong phạm vi tài liệu này.

**Soạn:** 2026-12-17 · **Nhóm:** CI/Infra NaMiOS · **Nguồn tham chiếu:** xem mục 11.

---

## 1. Vấn đề và tại sao đây là đòn bẩy chất lượng lớn nhất

Gần như MỌI artefact của dự án hiện đóng dấu `verified_on_host: NO`:
`scripts/boot-test-qemu.sh`, `scripts/build-iso.sh`, `distro/live-build/auto/config`,
các hook trong `distro/live-build/config/hooks/normal/*` (0400 autologin, 0410
console-startx, 0420 restore SDDM...), và cả `docs/runbooks/BUILD-HOST-SETUP.md`.
Lý do: môi trường agent phát triển là container Debian 12 **không `/dev/kvm`, không
QEMU, không live-build** (xem `docs/_m0_inventory_raw.md`), nên không ai "boot thật"
được. Việc xác minh boot bị đẩy sang **con người cắm USB** hoặc nhìn ảnh framebuffer
thủ công.

Hệ quả: chất lượng boot-level (ISO có boot tới desktop không? SDDM/autologin lên
không? dịch vụ cốt lõi chạy không? desktop có "đẹp" không?) phụ thuộc vào một vòng
lặp người-trong-vòng, chậm và không lặp lại được. Nếu **tự động hóa** được phần
boot-level này trong CI, thì mỗi commit/mỗi ISO build ra sẽ được **tự động xác minh**
ở mức boot — biến `verified_on_host: NO` thành "verified_in_CI: YES" cho đúng tập
tính chất mà QEMU có thể kiểm chứng. Đó là lý do đây là nâng cấp chất lượng đòn bẩy
cao nhất: nó nâng trần chất lượng của TOÀN dự án mà không cần chờ người.

### 1.1. Hiện trạng CI đã có gì (và còn thiếu gì)

| Workflow | Boot QEMU? | Firmware | Tăng tốc | Tự động PASS/FAIL? | Vai trò |
| --- | --- | --- | --- | --- | --- |
| `.github/workflows/build-iso.yml` | không (chỉ `isoinfo`/`xorriso -toc` kiểm **cấu trúc** ISO) | — | — | có (fail nếu không ra ISO), nhưng KHÔNG boot | build + self-verify cấu trúc |
| `.github/workflows/build-release.yml` | không | — | — | — | build + chia part + release |
| `.github/workflows/iso-shoot.yml` | **có** | **BIOS (SeaBIOS)** | **TCG (chậm)** | **KHÔNG** — chụp frame rồi nhúng base64 vào log để **người** xem | build + chụp ảnh demo |
| `.github/workflows/boot-screenshot.yml` | **có** | BIOS | TCG | KHÔNG (upload ảnh cho người xem) | chụp ảnh từ artifact ISO |
| `scripts/boot-test-qemu.sh` | có (chưa chạy thật) | **UEFI/OVMF** | KVM nếu có, else TCG | KHÔNG (exit code chỉ nói "qemu khởi động + thoát được", tài liệu nói rõ KHÔNG suy ra "boot thành công") | script boot thủ công |

**Khoảng trống cốt lõi cần lấp:**

1. **Không có khẳng định tự động**: `iso-shoot.yml` chụp frame và **bơm phím ENTER
   mù** (vòng `for _ in $(seq 1 48); sendkey ret`) rồi để người nhìn base64 — không
   có bất kỳ `assert` nào. Sự cố 06/11 ghi trong chính comment của workflow ("cả 25
   frame y hệt = vẫn ở boot menu") cho thấy boot hỏng nhưng CI vẫn XANH.
2. **Dùng BIOS, không UEFI**: INSTALL-002 yêu cầu **UEFI bắt buộc** trên danh sách
   phần cứng pilot. `iso-shoot`/`boot-screenshot` lại boot SeaBIOS. `boot-test-qemu.sh`
   đã làm đúng UEFI/OVMF nhưng chưa bao giờ chạy trong CI.
3. **Chạy TCG (phần mềm) rất chậm**: 40+ phút để chờ Plasma lên. (Mục 2 chỉ ra điều
   này KHÔNG còn bắt buộc.)
4. **Chỉ chạy thủ công** (`workflow_dispatch`), không gắn **sau build** tự động.

Mục tiêu tài liệu: thiết kế một **job boot-test tự động, UEFI/OVMF, có PASS/FAIL thật**
chạy ngay sau khi ISO được build.

---

## 2. Phát hiện quan trọng về runner (lật lại giả định "không KVM")

Giả định trong đề bài ("GH-hosted runner KHÔNG có nested KVM → QEMU chạy TCG chậm")
**đúng trước tháng 4/2024, nhưng ĐÃ LỖI THỜI với runner Linux x64 kể từ 2024**.

- **2024-04-02** GitHub công bố: *"Actions users of our 2-vCPU GitHub-hosted Linux
  runners will be able to make use of hardware acceleration for Android testing."*
  Cơ chế thật là **host Azure phía dưới expose `/dev/kvm`** vào runner. GitHub đóng
  khung thông điệp quanh "Android", nhưng `/dev/kvm` là **đa dụng**: emulator Android
  bản chất chỉ là một VM QEMU/KVM. Bất kỳ workload `qemu-system-x86_64 -enable-kvm`
  nào — kể cả boot ISO NaMiOS — đều dùng được tăng tốc này.
- Người dùng phải thêm **một udev rule** để runner-user có quyền vào `/dev/kvm`
  (bước "Enable KVM" chuẩn của hệ sinh thái `reactivecircus/android-emulator-runner`):

  ```yaml
  - name: Enable KVM (expose /dev/kvm cho runner-user)
    run: |
      echo 'KERNEL=="kvm", GROUP="kvm", MODE="0666", OPTIONS+="static_node=kvm"' \
        | sudo tee /etc/udev/rules.d/99-kvm.rules
      sudo udevadm control --reload-rules
      sudo udevadm trigger --name-match=kvm
      ls -l /dev/kvm && echo "KVM OK"
  ```

- **Ý nghĩa cho ta:** trên `ubuntu-latest` (x64), boot-test có thể chạy **KVM-accel**
  → boot tới desktop trong **vài phút** thay vì 40 phút TCG. Đây là nâng cấp lớn so
  với `iso-shoot.yml` hiện tại (đang cố tình TCG, `-cpu max`, không `-enable-kvm`).
  Và `scripts/boot-test-qemu.sh` sẽ **tự dùng KVM** ngay khi `/dev/kvm` đọc/ghi được
  (nó đã có nhánh `if [ -e /dev/kvm ] ... -enable-kvm -cpu host`).

**Trung thực về giới hạn & rủi ro của phát hiện này:**

- GitHub nói nested-virt **"không được hỗ trợ chính thức"** và đóng khung quanh
  Android → có rủi ro (thấp) GitHub đổi hành vi. ⇒ Luôn dùng `accel=kvm:tcg` để
  **tự tụt về TCG** nếu `/dev/kvm` biến mất, job không gãy, chỉ chậm.
- KVM tăng tốc **CPU**, KHÔNG tăng tốc **GPU**. Desktop vẫn render software-raster
  (hook 0400 đã ép `LIBGL_ALWAYS_SOFTWARE`/`QT_QUICK_BACKEND=software`, tắt Wayland).
  ⇒ "đẹp" trong CI là **chỉ báo**, không thay thế đánh giá trên GPU thật.
- **ARM64 hosted runner KHÔNG expose `/dev/kvm`**; **macOS runner cũng không**. Nếu
  sau này build ISO arm64 thì nhánh đó buộc TCG hoặc self-hosted.

---

## 3. Thiết kế job boot-test (phác thảo YAML)

### 3.1. Nguyên tắc kiến trúc

- **Gắn SAU build, trong CÙNG job** (không tách job tải ISO qua artifact). Lý do:
  ISO ~2.9GB, sự cố 06/11 "Artifact storage quota has been hit" đã chặn cả upload
  ảnh. Chạy boot-test ngay trong job build (ISO đã nằm sẵn trên đĩa runner, giống
  `iso-shoot.yml`) → **không round-trip 2.9GB**. Chỉ upload **artefact nhỏ** (serial
  log + ảnh + beacon log, vài MB). Nếu muốn tách job độc lập thì phải chấp nhận lại
  chi phí/quota artifact ISO — không khuyến nghị.
- **UEFI/OVMF** (đúng INSTALL-002), **KVM-accel với fallback TCG**, console serial
  được bắt, QMP để `screendump` + điều khiển.
- **FAIL job** nếu: qemu lỗi, hết timeout mà chưa "desktop-ready", hoặc màn hình
  đen/kẹt boot-menu. **Luôn** (`if: always()`) upload serial log + ảnh để chẩn đoán.
- Tái dùng tối đa `scripts/boot-test-qemu.sh` (đã UEFI/OVMF, chỉ `-cdrom` read-only,
  không gắn đĩa cứng ảo → đúng INSTALL-001 "Live mode không ghi ổ trong").

### 3.2. Phác thảo các step thêm vào job build (đặt sau step tạo ISO)

```yaml
# (phác thảo — chèn SAU khi ISO đã nằm ở /mnt/nm/lb/*.iso hoặc out/*.iso)

- name: Enable KVM + cài QEMU/OVMF/QMP tools
  run: |
    echo 'KERNEL=="kvm", GROUP="kvm", MODE="0666", OPTIONS+="static_node=kvm"' \
      | sudo tee /etc/udev/rules.d/99-kvm.rules
    sudo udevadm control --reload-rules
    sudo udevadm trigger --name-match=kvm
    sudo apt-get update -y
    sudo apt-get install -y --no-install-recommends \
      qemu-system-x86 qemu-utils ovmf imagemagick socat jq python3
    ls -l /dev/kvm 2>/dev/null && echo "KVM: co" || echo "KVM: khong (se tu tut TCG)"
    ls /usr/share/OVMF/

- name: Boot-test UEFI + smoke-check (FAIL nếu không tới desktop)
  run: |
    ISO="$(ls /mnt/nm/lb/*.iso out/*.iso 2>/dev/null | head -1)"
    [ -n "$ISO" ] || { echo "KHONG tim thay ISO de boot-test"; exit 1; }
    bash scripts/ci-boot-smoke.sh \
      --iso "$ISO" --mode uefi --memory 4096 --cpus 2 \
      --ready-timeout 480 --hard-timeout 1800 \
      --out-dir boot-evidence
    # ci-boot-smoke.sh exit != 0 => job FAIL

- name: Upload bằng chứng boot (serial + beacon + ảnh)  # NHỎ, không đụng quota ISO
  if: always()
  uses: actions/upload-artifact@v4
  with:
    name: namios-boot-smoke
    path: boot-evidence/     # serial.log, beacon.log, shots/*.png, smoke-result.json
    retention-days: 14
    compression-level: 6
```

> Ghi chú: trong workflow build thật (`build-iso.yml`/`build-release.yml`), ISO được
> build **bên trong container `debian:trixie --privileged`**, nhưng **QEMU boot-test
> chạy trên HOST runner** (như `iso-shoot.yml` đang làm) — đọc ISO từ `/mnt/nm/lb/`.
> Không cần KVM bên trong container build; chỉ cần `/dev/kvm` trên host runner cho
> bước boot-test.

### 3.3. Dòng lệnh QEMU (UEFI, KVM-fallback-TCG, 2 serial + QMP)

```sh
# accel=kvm:tcg => dùng KVM nếu có, tự tụt TCG nếu không (không gãy job).
qemu-system-x86_64 \
  -name namios-ci-boottest \
  -machine q35,accel=kvm:tcg \
  -cpu host -m 4096 -smp 2 \
  -drive if=pflash,format=raw,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.fd \
  -drive if=pflash,format=raw,file="$VARS_RW" \      # bản copy OVMF_VARS ghi được (tmp)
  -cdrom "$ISO" -boot d \                            # CHỈ CD-ROM read-only, KHÔNG đĩa cứng
  -vga std -display none \                           # headless, framebuffer vẫn vẽ để screendump
  -serial file:boot-evidence/serial.log \            # ttyS0 = kernel/systemd console (Pha 2)
  -serial file:boot-evidence/beacon.log \            # ttyS1 = beacon readiness (Pha 3)
  -qmp unix:/tmp/qmp.sock,server=on,wait=off \        # QMP để screendump + query-status + send-key
  -rtc base=utc -no-reboot -net none &
```

- `-cpu host` chỉ hợp lệ khi KVM bật; nếu tụt TCG thì đổi sang `-cpu max`
  (`ci-boot-smoke.sh` tự chọn dựa trên `/dev/kvm`). `scripts/boot-test-qemu.sh` đã
  có sẵn logic này — có thể gọi thẳng nó rồi bọc thêm lớp QMP/assert ở ngoài.
- Dùng **QMP** (JSON, `{"execute":"screendump",...}`, `query-status`, `send-key`)
  thay cho HMP `-monitor` cũ — chuẩn hơn, parse được bằng `jq`. (Script hiện tại
  dùng HMP qua `socat`; vẫn chạy, nhưng QMP là best-practice 2026.)

---

## 4. Phương pháp "phát hiện tới desktop" (3 tầng tín hiệu)

Đây là phần cốt lõi biến "chụp ảnh cho người xem" thành "assert máy đọc". Thiết kế
theo **3 tầng tăng dần độ chắc chắn** để triển khai theo pha.

### Tầng C — QMP `screendump` + phân tích ảnh (KHÔNG đổi ISO, làm ngay được)

- Chu kỳ ~15–30s gọi QMP `screendump /tmp/s.ppm` → PNG.
- **Khẳng định tối thiểu (chống false-green):** framebuffer **không-đen** và **có
  thay đổi theo thời gian** (không kẹt ở boot menu như sự cố 06/11). Tính mean
  luminance + stddev + histogram; so với 2 baseline đã biết: "màn đen" và "boot
  menu isolinux/GRUB".
- **Khẳng định mạnh hơn (tùy chọn):** OCR (`tesseract`) tìm chuỗi tiếng Việt đã biết
  trên panel/menu ("Bắt đầu", đồng hồ, tên app), hoặc template-match logo "N" / nền
  Vịnh Hạ Long (hook 0400 ghi `namios-desktop-default.png`).
- **Ưu:** không cần sửa ISO, chạy được NGAY. **Nhược:** dễ flaky theo thời điểm render
  và theme → dùng làm **cổng lỏng + artefact "đẹp"**, không làm tín hiệu duy nhất.

### Tầng B — Console kernel/systemd trên ttyS0 + regex serial log

- Thêm `console=tty0 console=ttyS0,115200` vào kernel cmdline. Hai cách:
  - **(B1) CI-only, KHÔNG đổi ISO ship:** sửa cmdline tại chỗ qua bootloader khi boot
    trong CI (edit entry GRUB/isolinux trong bản sao ISO CI dùng). Không đổi ISO phát
    hành ⇒ không cần quyết định của Cuong.
  - **(B2) Ship luôn:** thêm vào `--bootappend-live` trong `distro/live-build/auto/config`
    (dòng hiện tại: `boot=live components locales=vi_VN.UTF-8 timezone=... apparmor=1
    security=apparmor`). `console=ttyS0` là vô hại/chuẩn, còn giúp debug trên máy thật
    có cổng serial — nhưng vì **đổi cmdline ISO ship** nên nên báo Cuong 1 câu.
- CI grep serial.log tìm marker:
  - `Reached target graphical.target` / `Reached target Graphical Interface`
  - SDDM khởi động, hoặc autologin `getty@tty1` (hook 0410) + `startplasma-x11`
  - **Fail-fast nếu thấy:** `Kernel panic`, `Failed to mount`, `Emergency Mode`,
    `Failed to start` cho unit cốt lõi (sddm/NetworkManager).
- **Ưu:** tín hiệu máy đọc, rẻ. **Nhược:** "reached graphical.target" chưa chắc
  Plasma shell đã vẽ xong → kết hợp Tầng C.

### Tầng A — Beacon "readiness" qua serial thứ 2 (CHẮC NHẤT, deterministic)

Đây là chuẩn vàng (kiểu openQA/cloud-init): một **systemd unit chỉ-cho-Live/CI**,
cài qua **1 hook live-build mới** (vd `0405-ci-boot-beacon.hook.chroot`), chạy sau
khi phiên đồ họa lên và **tự thu thập + ghi khối dữ liệu có cấu trúc ra `/dev/ttyS1`**:

```
===NAMIOS_SMOKE_BEGIN===
desktop_ready=yes
system_running=running            # output: systemctl is-system-running
failed_units=0
failed_list=
autologin_user=user
graphical_session=yes             # loginctl: user có session graphical
compositor=kwin_x11 pid=1234
namios_release=<commit+date tu /etc/namios-release>
===NAMIOS_SMOKE_END===
```

CI đọc `beacon.log`, parse khối giữa 2 marker, **PASS khi** `desktop_ready=yes` &&
`failed_units` trong allowlist && `graphical_session=yes`; ngược lại **FAIL**.

**Gating để KHÔNG ảnh hưởng máy thật/USB (bắt buộc):** unit đặt
`ConditionKernelCommandLine=boot=live` (chỉ Live, không bao giờ máy đã cài — đồng bộ
với logic hook 0420 đang kiểm `boot=live` trong `/proc/cmdline`) **và**
`ConditionPathExists=/dev/ttyS1`, chỉ ghi vào `/dev/ttyS1`. Trên phần cứng thật
thường không có `/dev/ttyS1` phù hợp ⇒ unit skip, vô hại. Trong CI ta chủ động gắn
serial thứ 2.

- **Ưu:** deterministic, giàu thông tin (biết chính xác unit nào fail, user nào
  login, compositor nào). Đây là thứ biến `verified_on_host: NO` thành
  "verified_in_CI: YES" cho tập tính chất boot-level rộng nhất.
- **Nhược:** cần **sửa ISO** (thêm 1 hook) → là thay đổi thật (nhỏ, có gate). Nên
  báo Cuong trước khi ship (xem mục 8).
- **Thay thế nặng hơn (Pha sau):** `qemu-guest-agent` qua virtio-serial, dùng
  `guest-exec` chạy lệnh tùy ý trong guest và lấy output. Mạnh nhưng thêm gói +
  channel; beacon đơn giản đã đủ cho boot smoke.

### 4.1. Bộ smoke-check chạy khi "desktop-ready" (dữ liệu do Tầng A/beacon thu)

Các khẳng định nên có (beacon thu hộ, CI không cần login tương tác):

1. Boot tới **graphical target** (beacon `desktop_ready=yes` hoặc serial marker).
2. **Dịch vụ cốt lõi**: `systemctl is-system-running` = `running` (hoặc `degraded`
   nhưng danh sách `--failed` nằm trong allowlist đã biết); sddm.service hoặc
   autologin getty@tty1 active; NetworkManager active.
3. **Autologin user có mặt**: user `user` tồn tại và có **session graphical**
   (`loginctl list-sessions`), đúng với hook 0400/0410.
4. **Ảnh chụp "đẹp"** qua QMP `screendump` cho review thẩm mỹ (artefact, không block
   cứng ở Pha đầu).

---

## 5. Phác thảo `scripts/ci-boot-smoke.sh` (bọc ngoài boot-test-qemu.sh)

```sh
#!/usr/bin/env bash
# PHAC THAO — chua tao that. Bọc QEMU UEFI + QMP + vòng chờ "desktop-ready" + assert.
# An toan (CLAUDE.md): tham so qua argv, khong eval, khong curl|bash.
set -euo pipefail
# parse --iso --mode --memory --cpus --ready-timeout --hard-timeout --out-dir ...

# 1) chuan bi OVMF_VARS ghi duoc trong tmp (nhu boot-test-qemu.sh da lam), trap xoa.
# 2) chon accel: [ -r /dev/kvm -a -w /dev/kvm ] && ACCEL="kvm:tcg" CPU="host" || ACCEL="tcg" CPU="max"
# 3) chay qemu nen voi -qmp unix + 2 serial (serial.log, beacon.log) + -display none -vga std.
# 4) VONG CHO tới ready-timeout:
#      - moi 15s: QMP screendump -> shots/frame_NNN.png
#      - grep beacon.log NAMIOS_SMOKE_END  -> parse -> READY=1 (Tang A)
#      - HOAC grep serial.log "Reached target graphical" (Tang B)
#      - HOAC phan tich anh: non-black & thay doi (Tang C)
#      - fail-fast: grep serial.log "Kernel panic|Emergency Mode" -> FAIL ngay
# 5) het ready-timeout ma chua READY => thu 1 screendump cuoi, ghi smoke-result.json, FAIL.
# 6) READY => chay cac assert (mục 4.1) tren du lieu beacon; ghi smoke-result.json.
# 7) luon: quit QEMU qua QMP, clamp boi hard-timeout (timeout NNN qemu ...), upload o step YAML.
# Exit: 0 PASS; 4 boot-khong-toi-desktop; 5 dich-vu-fail; 3 thieu qemu/ovmf (BLOCKED).
```

Có thể gọi thẳng `scripts/boot-test-qemu.sh --iso ... --headless --timeout N` cho phần
khởi động QEMU, rồi `ci-boot-smoke.sh` lo phần **QMP + vòng chờ + assert** ở ngoài —
tái dùng tối đa script đã review an toàn.

---

## 6. CI xác minh được GÌ và KHÔNG xác minh được gì

### Xác minh được (boot-level, trong QEMU)
- ISO **boot được qua UEFI/OVMF** (đúng INSTALL-002), không kẹt firmware/boot menu.
- Kernel + initrd + squashfs mount OK, systemd tới **graphical.target**.
- **SDDM/autologin** lên; user `user` có **session đồ họa** (hook 0400/0410 hoạt động).
- **Dịch vụ cốt lõi** (NetworkManager, display-manager...) active; liệt kê unit fail.
- Plasma shell + panel + wallpaper **có vẽ ra** (ảnh screendump); chống regression
  "màn đen"/"kẹt boot menu" (sự cố 06/11) một cách tự động.
- Live mode **không ghi ổ trong** (chỉ `-cdrom`, không gắn đĩa cứng ảo) — INSTALL-001.

### KHÔNG xác minh được (vẫn cần IT build-host / USB thật)
- **Chất lượng render GPU/Wayland**: KVM tăng CPU, GPU vẫn ảo + software-raster; hook
  0400 còn **tắt Wayland** trong VM. "Đẹp" trên GPU thật phải đánh giá trên máy thật.
- **Wine/.NET (M2/M4)**, app nặng, GPU-accel, hiệu năng mượt — QEMU không đại diện.
- **Cài lên đĩa thật qua Calamares** trên đa dạng firmware OEM, **Secure Boot với key
  thật**, quirk UEFI từng hãng.
- **Thiết bị thật**: Bluetooth/Wi-Fi/máy in, suspend/resume, pin, màn hình ngoài.
- **Hiệu năng/thời gian boot đại diện** cho phần cứng pilot thật.

⇒ Boot-test CI **không thay thế** test trên phần cứng; nó **chặn sớm** mọi regression
boot-level trước khi tới tay người, và thu hẹp việc "cắm USB thủ công" xuống chỉ còn
các hạng mục CI không chạm tới được.

---

## 7. Lựa chọn runner — so sánh

| Phương án | Tốc độ boot | UEFI | GPU/Wayland thật | Chi phí | Khi nào dùng |
| --- | --- | --- | --- | --- | --- |
| **GH-hosted `ubuntu-latest` x64 + KVM** (mục 2) | **Nhanh** (vài phút) | OVMF có | KHÔNG (software GL) | $0 (trong quota Actions) | **Mặc định cho boot smoke** — khuyến nghị |
| GH-hosted `ubuntu-latest` + TCG (hiện `iso-shoot`) | Chậm (10–40′) | được | không | $0 | Fallback khi `/dev/kvm` biến mất (`accel=kvm:tcg` tự xử) |
| GH-hosted ARM64 / macOS | — | — | — | — | **Không** dùng cho KVM (không có `/dev/kvm`) |
| **Self-hosted runner có KVM** (bare-metal/VM nested-virt bật) | Nhanh | được | tùy GPU passthrough | phải tự dựng | Khi cần GPU thật/ổn định/boot nhiều lần/visual regression (openQA) |
| **IT build-host** (docs/runbooks/BUILD-HOST-SETUP.md) | Nhanh | được | tùy máy | đã có kế hoạch | Boot thật + cài Calamares + Wine M2 + Secure Boot; "nguồn sự thật" cuối |

**Khuyến nghị:** mặc định chạy boot smoke trên **GH-hosted x64 + KVM** (miễn phí,
nhanh, đủ cho boot-level). Dành **self-hosted KVM / IT build-host** cho GUI nặng,
GPU/Wayland, cài-lên-đĩa, Secure Boot, Wine — và cho **openQA** (needle-based GUI
test, cách SUSE/Fedora test ảnh live) khi muốn kiểm "đẹp" đến mức pixel/visual
regression.

---

## 8. Lộ trình theo pha

| Pha | Nội dung | Đổi ISO? | Cần quyết định Cuong? | Giá trị |
| --- | --- | --- | --- | --- |
| **P1** | Job boot-test UEFI/OVMF + KVM(fallback TCG) trên `ubuntu-latest`, QMP screendump, **cổng non-black/không-kẹt-menu (Tầng C)**, FAIL khi qemu lỗi/timeout/đen, upload serial+ảnh. Thay bơm-phím-mù bằng assert. | **Không** | **Không** | Có PASS/FAIL tự động ngay; chặn regression "màn đen/kẹt menu"; boot nhanh nhờ KVM |
| **P2** | Thêm **console serial ttyS0** (B1 CI-only, hoặc B2 ship) + regex marker `graphical.target`/panic. | B1: không · B2: có (1 dòng cmdline) | B1 không · B2 nên báo 1 câu | Tín hiệu máy đọc chắc hơn, fail-fast khi panic |
| **P3** | **Hook beacon** `0405-ci-boot-beacon` (Tầng A) emit khối smoke có cấu trúc + assert dịch vụ/autologin/failed-units. | **Có** (1 hook, có gate `boot=live`+`/dev/ttyS1`) | **Nên báo** (thêm feature vào ISO, dù vô hại) | Deterministic + giàu dữ liệu — flip `verified_on_host` ở mức rộng nhất |
| **P4** | (Tùy chọn) Self-hosted KVM / openQA cho visual regression + GUI nặng; nhánh test cài-lên-đĩa ảo trắng (INSTALL-001 giai đoạn ghi đĩa). | tùy | có | Phủ phần CI x64 không chạm tới |

---

## 9. Có thể triển khai NGAY mà không cần Cuong quyết không?

**CÓ — với Pha 1 (và Pha 2 biến thể B1).**

- **Pha 1 làm được ngay, không cần quyết định, không đổi ISO:** chỉ là YAML CI mới +
  `scripts/ci-boot-smoke.sh`, tái dùng `scripts/boot-test-qemu.sh` + pattern QEMU của
  `iso-shoot.yml`. Dùng `/dev/kvm` có sẵn trên `ubuntu-latest` (udev rule chuẩn) với
  `accel=kvm:tcg` để không gãy nếu KVM vắng. Nó biến bước "người nhìn base64" thành
  **cổng PASS/FAIL tự động** + chống false-green (sự cố 06/11).
- **Pha 2-B1 (CI-only console serial):** cũng không đổi ISO ship → làm được ngay.
- **Cần Cuong duyệt (nhẹ) khi:** đổi `--bootappend-live` để ship `console=ttyS0`
  (P2-B2), hoặc thêm **hook beacon** vào ISO (P3) — đều là thay đổi thật dù đã gate
  để vô hại với máy thật/USB. Theo luật nội bộ "discuss before building / only on
  request", nên báo 1 câu trước khi ship hai thứ này.

**Điều KHÔNG cần quyết định nhưng nên chốt sau:** gắn boot-test vào **cùng job build**
(khuyến nghị, tránh artifact ISO 2.9GB) hay tách job riêng (tốn quota). Và có cho job
boot-test **chặn merge/release** (required check) hay chỉ cảnh báo trong giai đoạn đầu.

---

## 10. Rủi ro & giảm thiểu

- **KVM biến mất/không hỗ trợ chính thức** → `accel=kvm:tcg` tự tụt TCG; job chậm
  nhưng không gãy. Theo dõi thời gian job để phát hiện khi rơi về TCG.
- **Flaky theo thời điểm render** (Tầng C) → đó là lý do Tầng A/B là tín hiệu chính;
  Tầng C chỉ là cổng lỏng + artefact.
- **Beacon rò vào máy thật** → gate `ConditionKernelCommandLine=boot=live` +
  `ConditionPathExists=/dev/ttyS1`, chỉ ghi `/dev/ttyS1`; test riêng nhánh "máy đã
  cài" (hook 0420) không được kích hoạt beacon.
- **Quota artifact (sự cố 06/11)** → boot-test **không** upload ISO; chỉ log+ảnh nhỏ,
  retention ngắn.
- **An toàn (CLAUDE.md)** → mọi script tham số qua argv, không `eval`/`curl|bash`;
  chỉ `-cdrom` read-only, không gắn đĩa cứng ảo (INSTALL-001); OVMF_VARS ghi vào bản
  copy tmp, xóa bằng trap (giống `boot-test-qemu.sh` đã làm).

---

## 11. Nguồn

- GitHub Changelog, "GitHub Actions: Hardware accelerated Android virtualization now
  available" (2024-04-02) — 2-vCPU Linux hosted runner expose `/dev/kvm`; cần udev
  rule để runner-user vào nhóm `kvm`.
- `actions/runner-images` issue #12933 (nested-virt / KVM status), #14062 (ARM không
  có KVM), #15441 (KVM trên AWS-backed runner) — nested-virt "không hỗ trợ chính
  thức", ARM/macOS không có `/dev/kvm`.
- `reactivecircus/android-emulator-runner` — pattern "Enable KVM" (udev rule) dùng
  `ubuntu-latest` x64 ở quy mô lớn ⇒ `/dev/kvm` đa dụng, không chỉ Android.
- Thực hành headless boot-test ISO trong QEMU CI (nhiều repo OS cộng đồng): boot
  `-display none` + serial console, phát hiện desktop bằng
  `systemctl is-system-running --wait` / marker serial, `screendump` qua monitor khi
  fail; openQA (SUSE/Fedora) cho needle-based GUI/visual test.
- Tài liệu QEMU: QMP (`screendump`, `query-status`, `send-key`), OVMF pflash
  (`OVMF_CODE*.fd` + bản copy `OVMF_VARS*.fd` ghi được), `accel=kvm:tcg` fallback.

### File repo liên quan (đọc trước khi triển khai)
- `scripts/boot-test-qemu.sh` — UEFI/OVMF, chỉ `-cdrom`, KVM-else-TCG (tái dùng).
- `.github/workflows/iso-shoot.yml` — pattern build+boot TCG + screendump qua
  socat/HMP (nâng lên UEFI+KVM+QMP+assert).
- `.github/workflows/build-iso.yml`, `build-release.yml` — nơi chèn step boot-test.
- `distro/live-build/auto/config` — `--bootappend-live` (điểm thêm `console=ttyS0`).
- `distro/live-build/ci-build.sh` — danh sách `NAMIOS_MUST_HAVE_PACKAGES` (sddm,
  task-kde-desktop, kwin-x11, dolphin, calamares, konsole, plasma-nm...).
- `distro/live-build/config/hooks/normal/0400-qemu-desktop-autologin.hook.chroot`,
  `0410-console-startx-x11.hook.chroot`, `0420-installed-sddm-restore.hook.chroot` —
  autologin `user`, software-GL, gate `boot=live` (nơi beacon P3 móc vào).
- `docs/runbooks/BUILD-HOST-SETUP.md` — IT build-host (boot thật/Secure Boot/Wine).
```
