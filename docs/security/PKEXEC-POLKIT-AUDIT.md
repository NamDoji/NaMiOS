# Audit bề mặt đặc quyền pkexec / polkit — NaMiOS ISO

- **Người thực hiện:** Tổ 4 (Hiệu năng / Bảo mật / Tương thích phần cứng).
- **Ngày:** 17/12/2026.
- **Phạm vi đọc:** `distro/live-build/config/includes.chroot/**` (usr/local/bin,
  opt/namios, usr/libexec, etc/polkit-1, usr/share/polkit-1), các hook
  `distro/live-build/config/hooks/**`, `packaging/debian/`, `src/`.
- **Tính chất:** CHỈ ĐỌC (read-only audit). Không sửa mã của tổ khác.
- **verified_on_host: NO** — review bằng đọc mã + `bash -n`/`py_compile` sẵn có;
  hành vi polkitd/pkexec THẬT cần boot-test desktop.

## 0. Kết luận nhanh

Bề mặt đặc quyền được thiết kế TỐT và nhất quán. **Không phát hiện lỗ hổng
nghiêm trọng (Critical/High).** Cụ thể, **lớp lỗi mà nAssistant vừa vá** —
(a) dùng action generic `org.freedesktop.policykit.exec` với thông báo thô
nhúng dòng lệnh, (b) "chạy bất kỳ gì bằng root", (c) thiếu kiểm tham số,
(d) dựng chuỗi shell — **KHÔNG tái diễn** ở các app được audit:

- Mọi lệnh đặc quyền đi qua `pkexec` với **argv TĨNH** (mảng `list[str]`,
  `shell=False`), không ghép chuỗi, không `eval`/`os.system`/`sh -c` (xác nhận
  `namios_security/safe_exec.py`).
- `run_argv` (`_validate_argv`) BẮT BUỘC argv[0] là **đường dẫn tuyệt đối tồn
  tại + thực thi được**, chặn NUL byte, chặn thư mục → tên lệnh không kiểm soát
  không chạy được.
- Redaction audit log **fail-closed** (không passthrough thô khi che lỗi) —
  `namios-smartai-policy.sh:109-112`.
- Phân biệt mã thoát polkit 126 (user từ chối) / 127 (sai mật khẩu) → thông
  báo đúng, không nói dối "thành công".
- `namios_dondep` có **nhiều lớp rào đường dẫn** trước khi xoá (`_is_safe_purge_root`/
  `_is_safe_trash_dir`, chặn `$HOME`/Documents/`/`…).
- **Không** có `NOPASSWD`, `sudoers.d`, `.pkla`, `setuid/setgid`, `chmod u+s`,
  `sudo` gọi từ script ở bất kỳ đâu trong phạm vi.

## 1. Bảng findings (xếp theo mức độ)

| # | Mức | File:dòng | Vấn đề | Xử lý |
|---|-----|-----------|--------|-------|
| F1 | **Medium** | `includes.chroot/etc/polkit-1/rules.d/49-nami-calamares-installer.rules:22-27` | Rule cấp `polkit.Result.YES` (KHÔNG mật khẩu) cho `com.github.calamares.calamares.pkexec.run` với mọi phiên `local+active`. Rule này ship trong `includes.chroot` → **còn nguyên trên máy ĐÃ CÀI**, không chỉ bản Live. ĐÃ XÁC NHẬN: gói `calamares` cài qua `package-lists/0700-installer.list.chroot` và KHÔNG hook nào gỡ calamares/rule sau cài (0420 chỉ dọn autologin SDDM) → trên máy đã cài, calamares + rule passwordless đều CÒN. Hệ quả: người dùng ngồi tại máy (local+active) có thể **chạy lại trình cài hệ thống KHÔNG cần mật khẩu** (repartition/cài đè — phá huỷ). Chỉ local+active (không từ xa), và là thao tác hiển nhiên chứ không lén — nhưng là mối lo least-privilege với triển khai pilot trường học/nhiều người dùng. | **DEFER (đội Cài đặt)** — fix đề xuất: giới hạn rule chỉ cho bản Live. Thêm `hooks/binary` (hoặc bước post-install của Calamares) XOÁ `49-nami-calamares-installer.rules` trên hệ đã cài; HOẶC gỡ gói calamares sau cài. KHÔNG tự sửa ở đây vì đụng chính sách đặc quyền + quy trình cài của tổ khác. |
| F2 | **Low** | `usr/local/bin/namios-smartai:404,438,552`; `namios-chan-doan:322`; `namios_antoan-src/actions.py:105`; `namios_dondep-src/actions.py:229` | Các lời gọi `pkexec <công-cụ>` (systemctl/ufw/apt-get/journalctl/timeshift/freshclam/aa-status) dùng **action generic ngầm** `org.freedesktop.policykit.exec` (mặc định `auth_admin` — hỏi mật khẩu MỖI lần, KHÔNG passwordless). An toàn cơ bản nhưng: (a) thông báo polkit do pkexec tự sinh (tiếng Anh, nhúng dòng lệnh) — đúng lớp UX mà nAssistant đã bỏ; (b) sau khi xác thực, cấp root cho đúng-lệnh-đó nhưng là bề mặt rộng hơn action-per-method. | **DEFER / nâng cấp (từng đội app)** — không phải lỗ hổng. Khuyến nghị dần theo mẫu đã-vá: định nghĩa action polkit riêng + helper cố định cho từng thao tác hay dùng (như `org.namios.assistant.pkg-install` → `namios-pkg-helper`), để có thông báo tiếng Việt tĩnh + least-privilege. |
| F3 | **Low** | `namios_antoan-src/actions.py:304-305` (`run_clamav_scan`) | `clamscan -r <folder>` nhận `folder` từ UI; truyền `str(folder_path)` làm argv positional. Nếu thư mục có tên bắt đầu bằng `-` (vd `--remove`), clamscan có thể hiểu nhầm là TÙY CHỌN (argument injection, KHÔNG phải shell injection). Giảm nhẹ: phải là thư mục tồn tại; chạy bằng quyền user (không root). | **DEFER (đội An toàn/antoan)** — fix đề xuất: chèn `--` chặn-tùy-chọn trước đường dẫn (`[clamscan_bin, "-r", "--", str(folder_path)]`) hoặc từ chối path bắt đầu bằng `-`. Tác động thực tế rất thấp (cần người dùng tự chọn đúng thư mục tên lạ, chạy không-root). |
| F4 | Info | `namios_manchieu-src/backend.py:128` (`apply_mode`) | `argv = [bin_path, *display_plan.tokens]` — tokens dựng từ `display.plan(mode, outputs)`. `mode` đối chiếu `MODE_LABELS_VI[mode]` (tập đóng) + outputs do chính `kscreen-doctor` trả về; không nội suy free-text người dùng. KHÔNG dùng pkexec. | **Đã review — không cần hành động.** Xác nhận `display.plan` chỉ sinh token từ `mode` thuộc enum + tên output đã đọc. |

## 2. Đã xử lý trước (ghi nhận — KHÔNG đụng vào)

Đây đúng là bản vá cho lớp lỗi được giao audit — xác nhận ĐÃ ĐÚNG, không sửa thêm:

- **`usr/share/polkit-1/actions/org.namios.assistant.policy`** — action
  `org.namios.assistant.pkg-install` trỏ `org.freedesktop.policykit.exec.path`
  vào helper CỐ ĐỊNH `/usr/libexec/namios/namios-pkg-helper`, `<message>` TĨNH
  tiếng Việt, `auth_admin`/`auth_admin_keep` (KHÔNG nới quyền, KHÔNG nhúng dòng
  lệnh thô). Đây là bản sửa đúng cho "popup mật khẩu không ổn định".
- **`usr/libexec/namios/namios-pkg-helper`** — whitelisted: kiểm từng token
  theo `^[A-Za-z0-9][A-Za-z0-9+._-]*$`, từ chối tham số bắt đầu `-`, kiểm magic
  bytes `.deb`, `exec apt-get install -y "$@"` dạng mảng (không shell/eval).
- **`packaging/debian/org.namios.SystemHelper1.policy` + `src/namios_helper/policy.py`**
  — action-per-method (`get-capabilities`/`get-update-status`/`plan-package`/
  `apply-package`), mặc định **TỪ CHỐI MỌI THỨ**; đọc = `allow_active yes`
  (read-only, hợp lý), ghi = `auth_admin_keep`. D-Bus policy
  `org.namios.SystemHelper1.conf` deny-by-default, không có `RunCommand`.

## 3. Điểm mạnh cần GIỮ (không hồi quy)

1. `namios_security.safe_exec.run_argv` là CỔNG chung — mọi app đặc quyền đều
   qua nó; đừng thêm đường chạy lệnh nào vòng qua cổng này.
2. Audit log + redaction fail-closed; nên GIỮ `/opt/namios` + `python3` trong
   ISO để nhánh redaction đầy đủ (`namios_security`) luôn chạy được.
3. Rule Calamares là **lối cấp-root-không-mật-khẩu DUY NHẤT** trong hệ, lại được
   thu hẹp đúng 1 action + local+active — mẫu live-installer chuẩn. Chỉ cần xử
   lý F1 (phạm vi "Live-only").

## 4. Việc Tổ 4 đã/không làm

- **Không FIX mã nào** trong các app được audit: hoặc đã đạt chuẩn, hoặc thuộc
  sở hữu tổ khác (antoan/dondep/smartai/chan-doan, assistant, installer) và các
  sửa đề xuất đụng chính sách đặc quyền — nên REPORT + đề xuất, để tổ sở hữu áp.
- Ưu tiên xử lý: **F1 (Medium)** trước (thu hẹp rule Calamares về Live-only),
  rồi F3 (một dòng, dễ), rồi F2 (nâng cấp dài hạn theo mẫu helper).
