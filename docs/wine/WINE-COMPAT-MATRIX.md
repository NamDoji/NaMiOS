# NaMiOS — Ma trận tương thích Wine cho phần mềm Windows Việt Nam (WINE-COMPAT-MATRIX)

- **Trạng thái:** `specified` — phân tích + kỳ vọng dựa trên bằng chứng repo
  (ADR-0015, COMPAT-ROUTING.md, WINE-CAPSULE.md, DAC_TA_HE_DIEU_HANH.md,
  `catalog/services/*.json`) + kiến thức công khai về Wine/MISA/HTKK, **CHƯA
  chạy thử BẤT KỲ app nào trong danh sách dưới đây**. `verified_on_host: NO`
  cho toàn bộ file.
- **Ngày:** 2026-11-10, cập nhật 2026-11-11 (khảo sát web thật cho
  HTKK/eTax/USB token/ký số từ xa — xem ô "Cập nhật 11/11/2026" trong các
  dòng liên quan ở §2 + file chi tiết mới `docs/wine/KY-SO-PKCS11-RESEARCH.md`).
  Cập nhật này **thay thế** vài kết luận `unknown` cũ bằng kết luận cụ thể
  hơn (vẫn `specified`, chưa test thật trên máy) — KHÔNG đổi bất kỳ verdict
  nào thành `ready`.
- **Mở rộng 2026-11-11 (đợt đồ hoạ/tiêu dùng):** thêm §1.1 (vocab mức-hỗ-trợ
  gọn), §3.1 (phần mềm tiêu dùng phổ thông — phần lớn nên đi `native`/`web`,
  KHÔNG Wine), §3.2 (game/app **DirectX** qua **DXVK/vkd3d** → Vulkan) +
  file mới `docs/wine/DIRECTX-DXVK-VKD3D.md` và template
  `docs/wine/recipes/directx-game-dxvk-template.json`. Tất cả vẫn `specified`/
  chưa kiểm chứng; KHÔNG verdict nào thành `ready`.
- **Mở rộng 2026-11-11 (đợt FINAL — tổng hợp category):** thêm dòng **ngân
  hàng điện tử doanh nghiệp / token ngân hàng** trong §2, và **§3.3 — bảng
  tổng hợp theo CATEGORY** (trình xem văn phòng, tiện ích đơn giản, app .NET,
  game DXVK, app cần USB-token/driver, game anti-cheat, MISA/token ngân hàng)
  quy về **6 nhãn mức-hỗ-trợ** §1.1. Thêm hai template recipe theo category:
  `docs/wine/recipes/dotnet-app-template.json` (app .NET, route-mono-trước)
  và `docs/wine/recipes/generic-installer-template.json` (bộ cài tổng quát,
  chẩn đoán từng bước). **MỌI dòng vẫn `specified` / "chưa kiểm chứng",
  `verified_on_host: NO`, KHÔNG verdict nào thành `ready`. KHÔNG nói "chạy
  mọi phần mềm Windows" ở bất kỳ đâu.**
- **Mở rộng 2026-11-12 (đợt .NET readiness — ưu tiên owner #3):** thêm **§3.4**
  (chuẩn bị .NET: **Wine-Mono tự có mỗi prefix** vs **.NET Framework THẬT** cài
  theo-app qua winetricks) + công cụ mới `namios-wine-capsule prepare-dotnet`
  (báo trạng thái Mono + opt-in cài .NET Framework thật) và bước **opt-in** hỏi
  chuẩn bị .NET trong `nRun`. **Mọi dòng vẫn `specified` / "chưa kiểm chứng",
  `verified_on_host: NO`, KHÔNG verdict nào thành `ready`.** "Chuẩn bị .NET
  thành công" KHÔNG đồng nghĩa app .NET chạy được.
- **Mở rộng 2026-12-01 (đợt prep-recipe app VN/Windows hay dùng — T6 Wine/Dev):**
  thêm **§3.5** — bảng *công thức chuẩn bị (prep recipe)* cho các app VN/Windows
  phổ biến **CHƯA có hàng riêng** ở §2/§3.1 (UltraViewer, TeamViewer/AnyDesk/
  RustDesk, EVKey, phần mềm kế toán VN ngoài MISA như Fast/Bravo/AccNet, IDM,
  Foxit/Acrobat theo tên, AutoCAD/CAD, file `.exe` nhỏ/portable) + dòng tra
  nhanh prep-recipe cho các app ĐÃ có hàng (HTKK/UniKey/MISA/PDF/Notepad++).
  Thêm **§5.1** — "Cách báo cáo app Windows đã thử" (trỏ form cộng đồng có sẵn
  `.github/ISSUE_TEMPLATE/compatibility_report.yml` + `docs/community/
  COMPATIBILITY-CONTRIBUTION.md`). Mở rộng allowlist `prepare-dotnet` của
  `namios-wine-capsule` thêm hai verb .NET Framework CÓ THẬT trong winetricks
  (`dotnet461`, `dotnet481`) — vẫn **opt-in, Mono-first, không tự chạy**.
  **Mọi dòng mới VẪN `specified` / "chưa kiểm chứng trên host",
  `verified_on_host: NO`, KHÔNG verdict nào thành `ready`. KHÔNG nói "chạy
  mọi phần mềm Windows".**
- **Mở rộng 2026-12-09 (đợt Wine-Mono OFFLINE + sửa theo boot-test host —
  T6 Wine/Dev):** theo phát hiện boot-test thật (`NaMi_OS_Test_Report`): (a)
  **BUG-03/TC-12** KeePass 2.62 (.NET Framework 4.0 WinForms) + **WINE-01**
  HTKK báo *"Wine Mono is not installed"* vì ảnh KHÔNG bó sẵn Wine-Mono; (b)
  **TC-11** bộ cài Adobe CC 2021 làm chính bước TẠO PREFIX của capsule báo
  *"Không tạo được môi trường Wine"*. Ba thay đổi (vùng T6 Wine):
  1. **`namios-wine-capsule create` dựng prefix bền hơn** — chạy `wineboot
     --init` ĐẦU TIÊN với `WINEDLLOVERRIDES="mscoree,mshtml="` (tắt tạm cầu
     Mono/Gecko) để prompt/treo cài addon KHÔNG chặn app KHÔNG cần .NET; và
     coi là thất bại CHỈ khi prefix thật sự chưa khởi tạo (thiếu
     `system.reg`/`drive_c/windows`), còn mã thoát khác 0 mà prefix đã dựng
     thì tiếp tục best-effort + cảnh báo (sửa TC-11).
  2. **Bó Wine-Mono OFFLINE** — hook build mới
     `distro/.../hooks/normal/0661-wine-mono-bundle.hook.chroot` tự DERIVE
     version Wine-Mono mà bản `wine` trên máy mong đợi (trích chuỗi hằng
     `wine-mono-<ver>-x86.msi` nhúng sẵn trong `appwiz.cpl`), rồi TẢI
     `https://dl.winehq.org/wine/wine-mono/<ver>/wine-mono-<ver>-x86.msi` từ
     mirror CHÍNH THỨC WineHQ vào `/usr/share/wine/mono/` lúc build (build
     host có mạng). Fail-safe: thiếu wine/không derive được/offline/tải lỗi →
     BỎ QUA + log, KHÔNG abort `lb build`. Nhờ đó app .NET tự nạp Mono
     **offline** khi chạy lần đầu (kể cả trong sandbox bwrap). Wine-Mono là
     MIT, phân phối lại tự do; KHÔNG commit binary vào repo (tải lúc build).
  3. **`prepare-dotnet <app-id> --mono`** — nạp Wine-Mono chủ động, ưu tiên
     bộ cài offline (không mạng), nếu không có thì để Wine tự tải (online);
     mono-first theo ADR-0015.
  **TRẠNG THÁI TRUNG THỰC:** KeePass/.NET + HTKK (phần lập tờ khai) nay là
  **"cần Wine-Mono — ĐÃ bổ sung bó offline, CHỜ KIỂM CHỨNG HOST"** (bó Mono
  mới chỉ làm .NET *có cơ hội* chạy, CHƯA chứng minh app chạy đúng). **Adobe
  CC 2021 (Illustrator/InDesign/Photoshop)** = **Known Limitation**: rất
  khó/không hỗ trợ trên Wine (installer/DRM/đồ hoạ nặng) — khuyến nghị THAY
  THẾ: **GIMP/Krita/Inkscape** (native) hoặc **Photopea** (web). **Mọi dòng
  vẫn `verified_on_host: NO`, KHÔNG verdict nào thành `ready`; "bó được
  Wine-Mono" KHÔNG đồng nghĩa app .NET chạy được.**
- **Mở rộng 2026-12-17 (đợt SỬA NGUYÊN NHÂN GỐC Wine 32-bit — T6 Wine):**
  boot-test thật (tester report) cho thấy **Nhóm 3 Wine hỏng 100%** KHÔNG phải
  vì thiếu Wine-Mono, mà vì ảnh **THIẾU RUNTIME WINE 32-BIT**: ISO cài `wine`
  64-bit nhưng `--no-install-recommends` khiến `wine32:i386` (+ thư viện WoW64
  i386) KHÔNG được kéo về → log `wine32 is missing` +
  `C:\windows\syswow64\rundll32.exe: c0000135` → **BUG-01** tạo prefix hỏng
  100% `.exe`, **WINE-01/02/03** mọi (sub)installer 32-bit sập (Adobe 32-bit,
  Inno/Squirrel/NDP58e2), và Wine-Mono (hook 0661) KHÔNG cài nổi
  (*"mono runtime not found"*) vì MSI 32-bit không chạy được khi thiếu
  syswow64. Hai thay đổi (cộng thêm, fail-safe):
  1. **Hook build mới `0409-wine-i386-multiarch.hook.chroot`** — `dpkg
     --add-architecture i386` + `apt-get update` + `apt-get install -y
     --no-install-recommends` thử lần lượt `wine32:i386` → `libwine:i386`,
     thành công ở gói ĐẦU TIÊN cài được; không gói nào được → CẢNH BÁO TO cho
     operator build host, KHÔNG abort `lb build`. Đây là **ĐIỀU KIỆN TIÊN
     QUYẾT** cho cả bước khởi tạo prefix lẫn MSI Wine-Mono 32-bit của hook 0661
     (0409 < 0661 nên chạy trước).
  2. **Làm rõ giới hạn .NET Core/5–8 (ví dụ ILSpy)** — Wine-Mono CHỈ thay
     *.NET Framework*; **KHÔNG** cung cấp *.NET Core/5–8*. ILSpy (log
     *"App host version 6.0.24"*, *"You must install .NET to run this
     application"*, kiến trúc x64) cần **.NET Desktop Runtime (Windows) của
     Microsoft** cài vào prefix, HOẶC chạy **native `dotnet`** trên Linux —
     KHÔNG phải việc của Mono. Ghi rõ đây là **GIỚI HẠN**, KHÔNG nói "Mono chạy
     được Core". (Xem dòng cập nhật ở §3.1 + §3.4.)
  **Mọi dòng vẫn `verified_on_host: NO`, KHÔNG verdict nào thành `ready`.
  "Cài được wine32" KHÔNG đồng nghĩa app .NET/Windows chạy đúng.**
- **Phạm vi:** lớp thân thiện U13-10 ("Chạy phần mềm Windows",
  `usr/local/bin/namios-windows-app`) — tài liệu này là phần CÒN THIẾU mà
  `ADR-0015`/`COMPAT-ROUTING.md`/`WINE-CAPSULE.md` CHƯA có: một ma trận **cụ
  thể theo tên phần mềm thật**, trả lời "nên thử cái nào trước, cái nào gần
  như chắc chắn không đáng công".
- **KHÔNG thay thế** schema hồ sơ chính thức của `COMPAT-ROUTING.md` §3 (per-
  app record với `verdict: ready|partial|blocked`, bắt buộc evidence thật).
  Tài liệu này dùng một cột RIÊNG — "Kỳ vọng trước khi test" — KHÔNG phải
  verdict chính thức, xem mục 1 dưới.

## 0. Đọc trước — vì sao owner (chủ dự án) cần đọc kỹ mục này

Chủ dự án muốn phần mềm kế toán/tài chính Việt Nam (MISA, HTKK/eTax, hóa đơn
điện tử, ký số USB token) có **cơ hội tốt nhất có thể**. Kết luận trung thực
sau khi rà toàn bộ bằng chứng đã có trong repo (không phải suy đoán mới):

> **Phần lớn khối "kế toán/thuế/ký số" sẽ KHÔNG chạy đầy đủ qua Wine ở bản
> alpha, không phải vì NaMiOS "làm chưa đủ cố gắng", mà vì Wine về kiến trúc
> không cấp driver kernel Windows** — USB token chữ ký số, in nghiệp vụ cần
> driver đặc thù, và SQL Server (MISA SME) đều cần thứ Wine không có (xem
> `docs/adr/ADR-0015-dotnet-windows-compat-strategy.md`, dẫn WineHQ [2]; và
> `WIN-008` trong `DAC_TA_HE_DIEU_HANH.md`: *"Không được giao nhiệm vụ 'bảo
> đảm 100% tương thích' như thể một mức cố gắng lập trình có thể giải quyết
> chắc chắn."*). Đây **không phải** giới hạn riêng của NaMiOS — nó đúng với
> MỌI bản Linux + Wine, kể cả các bản Linux dùng Wine đã có từ lâu.

Tin tốt: (1) một phần việc kế toán/văn phòng (xem/nhập dữ liệu thử, xem báo
cáo không cần ký) có cơ hội thật qua Wine hoặc qua web; (2) nhiều dịch vụ
VN hiện đã có đường **web** thay cho app Windows (AMIS Kế toán, eTax, Hóa
đơn điện tử tra cứu) — đường web **không cần Wine, không cần đánh giá Wine
gì cả**, và nên luôn được thử TRƯỚC (đúng thứ tự `native → web → ... → wine
→ blocked` của ADR-0015).

## 1. Vocabulary — "Kỳ vọng trước khi test" KHÔNG phải verdict chính thức

| Giá trị | Nghĩa |
| --- | --- |
| `works-likely` | Dựa trên kiến thức công khai về Wine + bản chất app, NHIỀU KHẢ NĂNG mở và dùng được phần lớn tính năng chính. |
| `partial-likely` | Phần cốt lõi (mở app, nhập/xem dữ liệu) nhiều khả năng được, nhưng MỘT bước quan trọng (in, ký số, kết nối thiết bị/DB) nhiều khả năng KHÔNG được. |
| `blocked-likely` | Nhiều khả năng không dùng được cho mục đích nghiệp vụ thật, do thiếu driver/middleware Windows hoặc phụ thuộc hạ tầng Windows (SQL Server, dịch vụ nền). |
| `unknown` | Chưa đủ dữ liệu công khai/repo để ước lượng — cần khảo sát thật trước khi đoán (ECO-005/WIN-001). |
| `not-applicable-not-wine` | Đây là web/app di động, KHÔNG phải file .exe/.msi — Wine không liên quan, đừng tốn công thử qua Wine. |

**Quy tắc bắt buộc (không được lách):** cột trên là **suy đoán có cơ sở**,
dùng để QUYẾT ĐỊNH có đáng thử hay không. Nó **không bao giờ** được dùng để
tự động gán `verdict: ready` trong hồ sơ `COMPAT-ROUTING.md` §3. Verdict
chính thức CHỈ được nâng sau khi có `workflow_tested` thật trên máy +
`qa_independent` ký duyệt (COMPAT-ROUTING.md §4; WINE-CAPSULE.md §7).

### 1.1 Bảng quy đổi sang vocab trạng-thái-hỗ-trợ ngắn gọn

Để nói nhanh với người dùng/owner "cái này ở mức nào", quy đổi cột "Kỳ vọng
trước test" + tuyến gợi ý sang **6 nhãn mức-hỗ-trợ** (đây VẪN là kỳ vọng,
KHÔNG phải verdict đã test — mọi dòng chưa test vẫn là **"chưa kiểm chứng"**):

| Nhãn mức-hỗ-trợ | Nghĩa | Tương ứng cột cũ |
| --- | --- | --- |
| `works-native` | Có bản/đường **Linux native hoặc web** — KHÔNG cần Wine, nên dùng cái đó. | `not-applicable-not-wine` (web) + các app có native Linux |
| `wine-good` | Qua Wine, nhiều khả năng **chạy phần lớn tính năng chính**. | `works-likely` |
| `wine-partial` | Qua Wine, phần cốt lõi có thể được nhưng **một bước quan trọng (in/ký/thiết bị/DB/hiệu năng) nhiều khả năng không**. | `partial-likely` |
| `wine-broken` | Qua Wine, **nhiều khả năng không dùng được cho mục đích thật** dù GUI mở. | `blocked-likely` (do bản chất app, chưa phải rào kiến trúc tuyệt đối) |
| `web-route` | Cách đúng là **dùng bản web** (Firefox), không phải Wine. | `not-applicable-not-wine` (web) |
| `blocked` | **Giới hạn kiến trúc** (driver kernel/anti-cheat/USB-token/SQL Server) — Wine không có đường, toàn cầu. | `blocked-likely` (do rào kiến trúc) |

**Lưu ý:** `wine-broken` và `blocked` khác nhau ở **lý do**: `wine-broken` =
"app này quá nặng/vỡ trên Wine" (có thể cải thiện theo thời gian); `blocked`
= "Wine về kiến trúc không làm được" (anti-cheat kernel, USB-token, SQL
Server — không phải chuyện cố thêm sẽ xong). Cả hai đều KHÔNG nên tin cho
nghiệp vụ thật ở bản alpha.

## 2. Ma trận — phần mềm/dịch vụ kế toán, thuế, bảo hiểm, hóa đơn (ưu tiên của owner)

| Phần mềm/dịch vụ | Loại | Kỳ vọng trước test | Vì sao | Cần test gì trước khi tin | Tuyến gợi ý (COMPAT-ROUTING) |
| --- | --- | --- | --- | --- | --- |
| **MISA SME** (`sme.misa.vn`) | Desktop .NET + SQL Server + USB token | `blocked-likely` (cho workflow đầy đủ: nhập liệu + báo cáo + ký nộp) | Client .NET có thể mở qua `wine+dotnet-framework`, nhưng **SQL Server** (catalog: `windows_mode: windows_vm`) không có đường Wine hợp lệ — MISA không hỗ trợ SQL Server trên Linux; chữ ký số USB token mặc định `blocked` theo ADR-0015. Xem `APP-MIS-002/003/008` (`DAC_TA_HE_DIEU_HANH.md`). | Cài thử client trong capsule riêng với dữ liệu GIẢ, kiểm GUI mở được tới đâu; **không mở dữ liệu thật** (APP-MIS-005). Nếu GUI không mở đúng → dừng, ghi `blocked`. Nếu mở được → vẫn cần DB (bản sao/test, KHÔNG sản xuất) để đi xa hơn. **Lưu ý 32-bit (17/12/2026):** phần client .NET cần **runtime Wine 32-bit** (như HTKK) — nay hook `0409-wine-i386-multiarch` cài sẵn + `create` tự tiền-kiểm/báo rõ nếu thiếu; nhưng điều này **không** đổi verdict SQL Server/USB-token (vẫn `blocked`). | `wine+dotnet-framework` (client) — **không đủ**, cần đánh giá SQL Server riêng theo `APP-MIS-002` (đề xuất: SQL Server trên VM Windows có phép, KHÔNG cài qua Wine). |
| **MISA AMIS Kế toán** (`amis.misa.vn`) | Web SaaS | `works-likely` cho duyệt/nhập liệu qua trình duyệt; `partial-likely` cho bước ký số | Là web — chạy trên Firefox ESR có sẵn, **không cần Wine** (APP-MIS-006: "không suy ra web nên tất cả chức năng chạy Linux"). Bước ký hóa đơn/báo cáo có thể cần plugin trình duyệt Windows-only. | Mở thật bằng Firefox, đăng nhập tài khoản thử, thử đúng bước cần ký — ghi lại plugin nào được yêu cầu (nếu có). | `web` — không phải việc của Wine/`namios-windows-app`. |
| **HTKK — Hỗ trợ kê khai thuế** (`gdt.gov.vn/.../hotrokekhai`) | Desktop, offline (lập tờ khai + xuất XML) | `partial-likely` cho RIÊNG bước lập tờ khai/xuất XML offline (không ký, không nộp) | **Cập nhật 11/11/2026 (xem `docs/wine/KY-SO-PKCS11-RESEARCH.md` §2 cho nguồn đầy đủ):** nhiều trang hướng dẫn cài đặt công khai (bên thứ ba, không phải tài liệu kỹ thuật chính thức `gdt.gov.vn`) hội tụ về cùng một yêu cầu hệ thống: **Windows 7 SP1+ và .NET Framework 3.5** — tức HTKK dùng **.NET Framework cổ điển (WinForms kiểu cũ)**, KHÔNG phải Java (câu hỏi "Java hay .NET" trong bản ma trận trước đã được làm rõ: không có nguồn nào nhắc tới Java cho HTKK). Vì là desktop WinForms .NET Framework thường (không có dấu hiệu dùng WPF trong các mô tả tìm được), theo cây quyết định ADR-0015 → thử `mono` TRƯỚC, hạ xuống `wine+dotnet-framework` nếu Mono không đủ. **Quan trọng:** HTKK tự nó KHÔNG ký số — việc lập/xuất XML tờ khai xảy ra offline trong HTKK, còn bước **ký + nộp** xảy ra RIÊNG trên cổng web `thuedientu.gdt.gov.vn` (xem dòng eTax dưới + `KY-SO-PKCS11-RESEARCH.md` §4) — nên verdict `partial-likely` này CHỈ áp dụng cho phần lập/xuất tờ khai, không bao giờ suy rộng ra "HTKK dùng được trọn vẹn". | Cài thử bằng preset có sẵn `includes.chroot/etc/skel/.config/namios-wine/app-presets/htkk.json` (route `mono` trước, fallback `wine+dotnet-framework` qua `dotnet35sp1`) với bộ cài HTKK thật + dữ liệu GIẢ; kiểm GUI mở, nhập một tờ khai mẫu, xuất XML, đối chiếu XML đó với bản xuất từ Windows thật (nếu có). KHÔNG thử bước ký/nộp trong capsule — bước đó không thuộc phạm vi Wine (xem mục ký số). **Điều kiện tiên quyết 32-bit (cập nhật 17/12/2026):** HTKK là WinForms .NET Framework và bộ cài Wine-Mono là MSI **32-bit** → cần **runtime Wine 32-bit** (syswow64). Hook `0409-wine-i386-multiarch` nay cài `wine32:i386` (+ GL/font i386 tối thiểu) nên điều kiện này **đã được đáp ứng khi ISO build trên host có mạng**; nếu không, `namios-wine-capsule create` nay **TỰ tiền-kiểm** và báo bằng tiếng Việt rõ ràng (thay cho lỗi thô c0000135) rằng ISO thiếu wine32 + cách admin khắc phục. `verified_on_host: NO`. | `mono` trước → `wine+dotnet-framework` (preset đã ship, `untested`) cho RIÊNG phần lập tờ khai; phần ký/nộp xem dòng "Ký số từ xa" trong §2 dưới. |
| **Thuế điện tử / eTax** (`thuedientu.gdt.gov.vn`) | Web (nộp tờ khai, ký số, nộp thuế) | `not-applicable-not-wine` cho phần web; `blocked-likely` cho ký qua **USB Token + plugin cũ**; `works-likely` cho ký qua **dịch vụ ký số TỪ XA** (xem cột bên) | **Cập nhật 11/11/2026** (`docs/wine/KY-SO-PKCS11-RESEARCH.md` §3-4, nguồn bên thứ ba hướng dẫn kê khai thuế): hai công cụ ký truyền thống của eTax — **"CT Signing"/TCT SigningHub** và **"eSigner Java"** (dù tên có chữ "Java", bộ cài phát hành thực tế là `eSigner_<version>_setup.exe`, kèm yêu cầu .NET Framework 4.8/4.8.1 phía Windows) — được một trang hướng dẫn pháp lý ghi rõ: **"Nếu sử dụng macOS hoặc Linux, phần mềm CT Signing không tương thích, cần chuyển sang máy Windows."** Đây là xác nhận cụ thể nhất từ trước tới giờ cho nhánh USB-Token-cũ. NHƯNG eTax **cũng** cho đăng ký loại CA "ký số **từ xa**" (VNPT SmartCA, Viettel MySign…) song song với USB Token — loại này ký qua web + app điện thoại, **không cần phần mềm Windows nào trên máy tính cả** (xem `KY-SO-PKCS11-RESEARCH.md` §4). | Mở trang thật bằng Firefox, thử đăng nhập; nếu tài khoản CA hiện tại là USB-Token-truyền-thống, xác nhận lại với kế toán/CA xem có thể đổi/đăng ký thêm "ký số từ xa" không — đó là bước quyết định thật, không phải bước kỹ thuật Wine. | `web` cho mọi thao tác không ký; ký qua USB Token cũ → `blocked`; ký qua **dịch vụ từ xa** → `web`, khuyến nghị đây là tuyến chính (xem `KY-SO-PKCS11-RESEARCH.md` §5). |
| **Ký số từ xa / Cloud signing** (VNPT SmartCA, Viettel-CA Cloud "MySign", FPT-CA tương đương `unknown`) | Dịch vụ web + app điện thoại, khóa bí mật lưu trên HSM của CA | `works-likely` — **đây là phát hiện quan trọng nhất của đợt khảo sát này** | Cơ chế: máy tính chỉ hiển thị trang web yêu cầu ký, việc ký thật xảy ra giữa server HSM của CA và app điện thoại (PIN/sinh trắc học) — **máy tính không bao giờ chạm vào khóa bí mật**, nên không liên quan Wine/PKCS11/driver USB gì cả. Xác nhận công khai: cả cổng eTax lẫn cổng BHXH đều cho chọn nhà cung cấp "ký số từ xa" khi đăng ký (`KY-SO-PKCS11-RESEARCH.md` §4, nguồn bên thứ ba + trang tích hợp `doitac-smartca.vnpt.vn`). | Mở Firefox, đăng nhập cổng thật, thử bước "chọn loại chữ ký" xem có tùy chọn ký-từ-xa không; nếu công ty/kế toán hiện CHỈ có USB Token, đây là quyết định đổi/đăng ký dịch vụ với CA — không phải việc kiểm thử kỹ thuật NaMiOS. | `web` — không phải Wine, không cần `namios-windows-app`/capsule gì cả. Xem chi tiết đầy đủ ở `docs/wine/KY-SO-PKCS11-RESEARCH.md`. |
| **iTaxViewer** (công cụ xem/đối chiếu tờ khai XML, hay đi kèm HTKK) | Desktop, Java + (bản mới) thành phần WebView2 | `blocked-likely` cho bản mới nhất | **Cập nhật 11/11/2026:** nguồn công khai (trang hướng dẫn cài đặt bên thứ ba) ghi rõ "iTaxViewer hiện chỉ hỗ trợ Windows... chưa có bản macOS", và bản mới đòi hỏi thêm **.NET Framework 4.0+ và WebView2 Runtime** (thành phần trình duyệt Microsoft Edge nhúng, **chỉ có trên Windows**, Wine không có con đường hợp lý để giả lập WebView2). Lõi Java không đủ để kết luận "chạy được qua OpenJDK" vì phần UI mới phụ thuộc WebView2. | Nếu cần, kiểm tra **bản iTaxViewer cũ hơn** (trước khi thêm WebView2, thường là bản Java thuần) xem có chạy trực tiếp bằng OpenJDK có sẵn không — **chưa thử**, không khẳng định bản cũ chạy được, chỉ là hướng đáng thử rẻ hơn Wine. | Bản mới: `blocked` (WebView2 không có đường Wine đáng tin). Bản Java thuần cũ hơn (nếu còn tải được): hướng thử `dotnet-native`-kiểu-Java tức chạy thẳng bằng OpenJDK, KHÔNG qua Wine — `unknown`, chưa test. |
| **eTax Mobile** (`canhan.gdt.gov.vn`) | App di động (Android/iOS) | `not-applicable-not-wine` | Không phải app Windows — chạy trên điện thoại, không liên quan gì tới Wine/NaMiOS desktop. | Không áp dụng cho `namios-windows-app`. | Không áp dụng. |
| **Hóa đơn điện tử — tra cứu** (`hoadondientu.gdt.gov.vn`) | Web (tra cứu công khai/đăng nhập) | `not-applicable-not-wine` (tra cứu) | Là web. | Mở bằng Firefox, thử tra cứu + đăng nhập. | `web`. |
| **Phần mềm hóa đơn điện tử bên thứ 3** (ví dụ M-Invoice, VNPT Invoice, Viettel S-Invoice, Bkav eHoaDon…) | Đa số web, một số có client Windows cho nhập/ký hàng loạt | `unknown` | **CHƯA khảo sát từng vendor** — roadmap (`§1.4`) yêu cầu khảo sát thật trước khi chốt (ECO-005/WIN-001), repo hiện KHÔNG có entry catalog riêng cho các vendor này (chỉ có `ketoan.hoadondientu` = cổng tra cứu của Tổng cục Thuế, không phải phần mềm của 4 vendor kể trên). KHÔNG suy đoán chi tiết cho từng vendor khi chưa có dữ liệu thật — tránh nói sai tên sản phẩm cụ thể. | Lấy đúng tên bản + bộ cài từ đơn vị pilot thật (WIN-001), test riêng theo app. | Chưa xác định cho tới khi khảo sát. |
| **Công cụ ký số BHXH cài cục bộ** (`bhxh.cong-cu-ky-so`, catalog) | Desktop, cầu nối trình duyệt↔USB token qua localhost | `blocked-likely` | USB token + browser-plugin-qua-localhost thường cần enumerate CSP/middleware Windows thật (APP-MIS-007: "nhánh kiểm chứng riêng theo hãng/model/driver"); Wine không cấp driver kernel cho token (ADR-0015). | Cài thử trong capsule, xác nhận có nhận diện được token cắm vào (USB qua Wine không có driver kernel — dự đoán KHÔNG nhận được thiết bị thật ngay từ bước này). | `blocked` cho tới khi có middleware Linux chính thức từ vendor. |
| **Cổng giao dịch BHXH** (`dichvucong.baohiemxahoi.gov.vn`) | Web | `not-applicable-not-wine` cho phần nộp/xem hồ sơ; `blocked-likely` cho bước ký (phụ thuộc công cụ ký số ở trên) | Web portal. | Mở bằng Firefox, thử các bước không cần ký trước. | `web`. |
| **I-VAN (ví dụ TS24/eBH `ebh.vn`, hoặc BKAV/VNPT/Viettel/MISA/EFY/Thái Sơn…)** | Đa số web, phụ thuộc vendor | `unknown` | Chỉ 1/14 nhà cung cấp I-VAN được BHXH công nhận có entry khảo sát trong catalog (`bhxh.ivan-ts24-ebh`), và entry đó cũng ghi `not_inventoried`. Không đủ dữ liệu để nói chung cho cả nhóm. | Khảo sát theo vendor cụ thể khi có pilot thật. | Chưa xác định. |
| **VNACCS/VCIS hải quan** (qua phần mềm khai báo trung gian như ECUS) | Desktop, cần VPN/mạng hải quan + chữ ký số | `blocked-likely` | Catalog NaMiOS tự gắn `windows_mode: windows_vm` cho entry này — tức đánh giá nội bộ sẵn có đã nghiêng về cần máy Windows thật, không phải Wine. Kết hợp với yêu cầu chữ ký số + kênh mạng chuyên dụng → rủi ro cao. | Nếu cần đánh giá: xác nhận phần mềm khai báo trung gian cụ thể (ECUS hay khác) + thử mở GUI trong capsule, KHÔNG dùng VPN/tài khoản hải quan thật để test. | `windows_vm` (đã ghi sẵn trong catalog) — không ưu tiên Wine cho nhóm này. |
| **Token ngân hàng điện tử doanh nghiệp** (USB token/khoá bảo mật của Internet Banking doanh nghiệp: VCB-iB@nking, BIDV iBank, VietinBank eFAST…, kèm plugin trình duyệt cũ) | Desktop/plugin + USB token hoặc applet Java/ActiveX cũ trong trình duyệt | `blocked-likely` cho nhánh token cứng + plugin; `not-applicable-not-wine`/`works-likely` cho nhánh **web + xác thực điện thoại** | Giống bài toán USB-token chữ ký số: token ngân hàng dùng **CSP/middleware/driver Windows** hoặc **applet NPAPI/ActiveX trình duyệt cũ** — Wine không cấp driver kernel, mà applet NPAPI cũng đã bị hầu hết trình duyệt hiện đại (kể cả trên Windows) khai tử. **Nhưng** phần lớn ngân hàng VN nay có **Internet Banking web + OTP/Smart OTP qua app điện thoại** (soft token) — nhánh này **không cần Wine, không cần token cứng**, chạy trên Firefox. **CHƯA khảo sát per-bank** (không có entry catalog riêng) — không suy đoán tên sản phẩm cụ thể từng ngân hàng. | Nhánh web+app điện thoại: mở Firefox, đăng nhập Internet Banking, dùng Smart OTP trên điện thoại — xác nhận không cần phần mềm Windows nào. Nhánh token cứng/plugin: dự đoán KHÔNG nhận token qua Wine (như USB-token ký số). | Nhánh web+Smart OTP → `web` (khuyến nghị, không phải Wine). Nhánh token cứng + plugin trình duyệt → `blocked` qua Wine. |
| **USB token chữ ký số (Viettel-CA, VNPT-CA, FPT-CA, CA2, Safe-CA, …) dùng qua app Windows trong Wine** | Driver + middleware Windows | `blocked-likely` | Nguyên tắc kiến trúc ADR-0015: *"USB token/chữ ký số... cần driver + middleware Windows của nhà cung cấp (CSP/minidriver)... Wine KHÔNG cung cấp driver kernel này."* Đây là giới hạn kiến trúc, không phải "chưa làm đủ". **Cập nhật 11/11/2026 — khảo sát chi tiết theo TỪNG hãng (Viettel-CA/VNPT-CA/FPT-CA) + một công cụ cộng đồng (MacSigner, có build Linux) + tuyến ký-số-từ-xa (khả năng thật, không cần Wine) đã chuyển sang file riêng `docs/wine/KY-SO-PKCS11-RESEARCH.md` — đọc file đó trước khi kết luận "hết đường".** | **[ĐÃ KIỂM TRA CÔNG KHAI — xem `KY-SO-PKCS11-RESEARCH.md`]** Cả 3 hãng owner nêu tên đều CHƯA thấy middleware Linux chính hãng công khai (độ tin cậy trung bình, nguồn bên thứ ba — nên hỏi thẳng hotline vendor nếu cần chắc 100%). Tuyến thật đáng thử trước: **ký số từ xa** (không cần driver/Wine gì cả, xem dòng "Ký số từ xa / Cloud signing" ở mục trên). | `blocked` qua Wine (không đổi); `web` qua ký-số-từ-xa (khuyến nghị thử trước); công cụ cộng đồng MacSigner = `unverified`, không khuyến nghị cho nghiệp vụ thật. |

## 3. Ma trận — phần mềm Windows chung (không phải nghiệp vụ thuế/kế toán), để đối chiếu

| Loại app | Ví dụ | Kỳ vọng trước test | Vì sao |
| --- | --- | --- | --- |
| Win32 thuần, nhẹ, không DB/driver/in đặc thù | Notepad++ (đã có template minh họa `docs/compat/recipes/notepadplusplus-template.json`, `untested`) | `works-likely` | Đúng kiểu app Wine chạy tốt nhất trong lịch sử Wine: không cần .NET, không cần driver, không cần DB. Đây là trường hợp tốt nhất để **thử đầu tiên** trên máy thật, trước khi thử bất kỳ app kế toán nào — dùng để xác nhận chuỗi `namios-wine-capsule`/`namios-windows-app` hoạt động đúng cơ bản. |
| .NET Framework WinForms, không DB/in đặc thù | App nội bộ tự viết dạng console/WinForms đơn giản | `partial-likely`→`works-likely` | Theo `mono` trước (nhẹ hơn), hạ xuống `wine+dotnet-framework` nếu Mono không đủ (ADR-0015). |
| .NET Framework dùng WPF | — | `blocked-likely` trên `mono`, `partial-likely` trên Wine | Mono không hỗ trợ WPF (ADR-0015) — phải thử Wine, vẫn không chắc đủ. |
| App cần in hóa đơn/khổ đặc thù/máy in nhiệt | — | `blocked-likely` | Driver in đặc thù qua Wine chưa test trên phần cứng thật (roadmap §1.2); "mở được hộp thoại In" không chứng minh "in ra tờ đúng" (ADR-0015 "quy tắc vàng"). |
| App cần SQL Server/dịch vụ nền Windows | — | `blocked-likely` | Không có đường Wine hợp lệ cho SQL Server; cần máy/VM Windows riêng (`APP-MIS-002`). |

### 3.1 Phần mềm tiêu dùng/phổ thông thường gặp (ngoài nghiệp vụ)

Owner muốn "chạy mọi phần mềm Windows" — nhưng với **nhiều app phổ thông,
câu trả lời trung thực là ĐỪNG dùng Wine** vì đã có bản Linux native hoặc
web **tốt hơn, ổn định hơn** (đúng thứ tự `native → web → ... → wine` của
ADR-0015). Dưới đây dùng vocab §1.1. Mọi dòng là **kỳ vọng, chưa kiểm
chứng**.

| Phần mềm | Nhãn mức-hỗ-trợ | Vì sao (trung thực) | Tuyến đúng |
| --- | --- | --- | --- |
| **UniKey** (gõ tiếng Việt) | `works-native` | Chạy `unikey.exe` trong Wine chỉ gõ được tiếng Việt **bên trong các app của chính prefix Wine đó**, KHÔNG gõ được vào app Linux (Wine không bơm bàn phím ra toàn hệ Linux). NaMiOS gõ tiếng Việt toàn hệ bằng **IME native** (`ibus-bamboo`/`ibus-unikey`). Dùng Wine cho UniKey gần như vô nghĩa. Vì là tuyến **native**, UniKey **KHÔNG** liên quan tới runtime Wine 32-bit (hook 0409) — bản sửa 32-bit không áp dụng và cũng không cần. | **native** (ibus-bamboo/ibus-unikey), KHÔNG Wine |
| **Zalo PC** | `web-route` → `wine-broken` | Zalo PC là app Electron/CEF nặng; CEF trên Wine lịch sử bất ổn. Bản **web `chat.zalo.me`** chạy trên Firefox sẵn có; cộng đồng có bản Linux không chính thức (`unverified`, tự chịu rủi ro). | **web** (chat.zalo.me) trước; bản Linux cộng đồng = chưa kiểm chứng |
| **Microsoft Office** (Word/Excel/PowerPoint bộ đầy đủ) | `wine-broken` | MS Office bản mới (2016+) nổi tiếng vỡ/bất ổn trên Wine (installer Click-to-Run, activation). NaMiOS **đã có NaMiOffice (nền LibreOffice) native**. | **native NaMiOffice**; KHÔNG khuyến nghị Wine cho Office đầy đủ |
| **Mở/xem file Office** (.docx/.xlsx/.pptx) | `works-native` | NaMiOffice/LibreOffice mở trực tiếp, không cần Wine. | **native** |
| **Đọc/soạn PDF** (Foxit/Adobe Reader bản Windows) | `works-native` | Okular/Firefox đọc PDF native. | **native** |
| **Trình duyệt Windows** (Chrome/Edge `.exe`) | `works-native` | Firefox native sẵn có; không lý do gì chạy trình duyệt Windows qua Wine. | **native Firefox** |
| **WinRAR / 7-Zip** (`.exe`) | `works-native` | Chạy được qua Wine nhưng **thừa**: Ark/file-roller/`p7zip` mở `.rar`/`.7z`/`.zip` native. | **native** (Ark/p7zip) |
| **Notepad++ + tiện ích Win32 nhỏ** (không in/USB/DB) | `wine-good` | Đúng kiểu app Wine chạy tốt nhất; đã có template `docs/compat/recipes/notepadplusplus-template.json` (`untested`). Dùng để **thử đầu tiên** xác nhận chuỗi capsule hoạt động. | **wine** (capsule) |
| **Phần mềm sáng tạo nặng** (Photoshop/CorelDraw bản Windows) | `wine-partial` → `wine-broken` | Vài bản CŨ (ví dụ Photoshop CS6) có báo cáo cộng đồng chạy một phần; Creative Cloud hiện đại `blocked` (installer/DRM). NaMiOS có GIMP/Krita/Inkscape native. | **native** (GIMP/Krita); Wine = chưa kiểm chứng, không khuyến nghị |
| **Adobe Creative Cloud 2021** — Illustrator / InDesign / Photoshop CC 2021 (`.exe`) | `blocked` — **Known Limitation** | **Boot-test host (TC-11):** chính bước TẠO PREFIX của capsule còn báo lỗi với các bộ cài này. Adobe CC hiện đại gắn chặt installer Creative Cloud + DRM/activation online + đồ hoạ nặng → **rất khó/không hỗ trợ trên Wine** (giới hạn toàn cầu của Wine, không riêng NaMiOS). ĐỪNG tốn công cố cho nghiệp vụ thật. | **native**: GIMP (ảnh bitmap thay Photoshop), Krita (vẽ số), Inkscape (vector thay Illustrator), Scribus (dàn trang thay InDesign); hoặc **web**: Photopea (`photopea.com`, giao diện kiểu Photoshop, mở file `.psd`). Wine = KHÔNG khuyến nghị. |
| **Postman / Slack / Skype** (bộ cài `.exe` Windows — Electron/Squirrel) | `blocked` — **Known Limitation** | Bộ cài kiểu Squirrel/Electron (cùng họ NDP58e2/Squirrel gặp ở **WINE-02/03**) nặng, hay cần WoW64 32-bit + tự-cập-nhật online → trên Wine thường vỡ ngay bước cài/tự-cập-nhật (installer phức tạp, WoW64 còn thực nghiệm). KHÔNG đáng ép cho nghiệp vụ thật. | **native/web**: Postman → bản Linux native hoặc web `go.postman.co`; Slack → web `app.slack.com` hoặc client Linux; Skype → web `web.skype.com`. Wine = KHÔNG khuyến nghị. |
| **App .NET Framework WinForms/console** (ví dụ KeePass 2.62; HTKK phần lập tờ khai) | `wine-partial` (có thể lên `wine-good`) — **cần runtime Wine 32-bit + Wine-Mono (cả hai nay đã bó), chờ kiểm chứng host** | **Boot-test host (BUG-03/TC-12, WINE-01 + BUG-01):** ban đầu tưởng chỉ thiếu Wine-Mono (*"Wine Mono is not installed"*), nhưng log cho thấy **NGUYÊN NHÂN GỐC là thiếu runtime Wine 32-bit** (`wine32 is missing` / `syswow64\rundll32.exe: c0000135`) → prefix hỏng + MSI Mono 32-bit không cài nổi. Nay hook **`0409-wine-i386-multiarch`** cài `wine32:i386` (điều kiện tiên quyết) + hook **`0661-wine-mono-bundle`** bó Wine-Mono offline (`/usr/share/wine/mono`) → Wine tự nạp khi app .NET chạy lần đầu, KHÔNG cần mạng (kể cả trong sandbox). KeePass 2.62 khai `supportedRuntime v4.0 / v2.0.50727` = **.NET Framework** → KỲ VỌNG chạy qua Wine-Mono **khi đã đủ runtime 32-bit + Mono**. **Mono KHÔNG tương đương 100% .NET Framework** (thiếu WPF + vài API) → "có Mono" CHƯA chứng minh app chạy đúng. | **wine** (capsule) — mono-first; nếu báo thiếu .NET: `prepare-dotnet <app-id> --mono` (offline) → chỉ `--framework dotnet48` khi Mono không đủ. `verified_on_host: NO`. |
| **Game launcher/Store** (Steam, Epic, GOG `.exe`) | `works-native` → `wine-partial` | **Steam có bản Linux native** — cài bản Linux, đừng chạy Steam Windows qua Wine. (Bản thân game trong Steam là chuyện khác — xem §3.2.) | **native Steam Linux** cho launcher |

### 3.2 Game / app DirectX — tuyến DXVK/vkd3d (DirectX → Vulkan)

Chi tiết thiết kế tuyến này ở **`docs/wine/DIRECTX-DXVK-VKD3D.md`** (đọc
trước). Tóm tắt verdict kỳ vọng (vocab §1.1, **chưa kiểm chứng**):

| Nhóm game/app | Nhãn mức-hỗ-trợ | Vì sao (trung thực) |
| --- | --- | --- |
| Game **DirectX 9–11 nhẹ/cũ**, KHÔNG anti-cheat, KHÔNG DRM chặn Linux | `wine-partial` | Đây là ca Wine làm **tốt nhất** trong thực tế: Wine + **DXVK** (D3D9–11 → Vulkan) chạy mượt NHIỀU game loại này — **NẾU** máy có **driver Vulkan thật cho GPU**. Không có Vulkan ICD → DXVK vô dụng. Có template `docs/wine/recipes/directx-game-dxvk-template.json`. |
| Game **Direct3D 12** | `wine-partial` | Qua **vkd3d-proton** (D3D12 → Vulkan), kém trưởng thành hơn DXVK; cần Vulkan 1.1+ và GPU mới hơn. |
| Game có **chống gian lận chạy ở kernel** (EAC/BattlEye chế độ kernel, Riot **Vanguard**, nProtect **GameGuard**) | `blocked` | Anti-cheat nạp **driver kernel Windows** và/hoặc **cố ý phát hiện + từ chối Wine**. Wine chạy user-space, không nạp `.sys` kernel → **không có đường kỹ thuật**. Đây là **giới hạn kiến trúc TOÀN CẦU của Wine**, không riêng NaMiOS, DXVK/vkd3d KHÔNG sửa được. |
| Game có **Denuvo** / DRM/launcher chặn Linux (một số tựa) | `wine-partial` → `blocked` | Tùy tựa; nhiều bản Denuvo + launcher chặn phát hiện Wine. |
| App đồ hoạ **chuyên nghiệp cần CUDA/driver GPU đặc thù** | `blocked` | CUDA/driver tính toán GPU của Windows không có đường Wine; cần driver Linux tương ứng (native). |

**Quy tắc vàng vẫn áp dụng:** "game khởi động / vào menu" **≠** "chơi được".
Chỉ nâng verdict sau khi **chơi thật, ổn định, trên GPU thật** (ADR-0015).

### 3.3 Bảng tổng hợp theo CATEGORY (quy về 6 nhãn mức-hỗ-trợ §1.1)

Đây là **bảng một-trang** để owner/người dùng nắm nhanh "nhóm phần mềm này ở
mức nào". **Mọi dòng là KỲ VỌNG trước test — "chưa kiểm chứng",
`verified_on_host: NO`, KHÔNG dòng nào là verdict `ready`.** Cột "Recipe
template" chỉ tới khung THỬ tương ứng (đều `untested`). Nhãn dùng vocab §1.1:
`works-native` / `web-route` / `wine-good` / `wine-partial` / `wine-broken` /
`blocked`.

| Category | Ví dụ điển hình | Nhãn kỳ vọng | Lý do trung thực (một dòng) | Tuyến đúng / Recipe template |
| --- | --- | --- | --- | --- |
| **Trình xem/sửa văn phòng** (.docx/.xlsx/.pptx, PDF) | Word/Excel/PowerPoint, Foxit/Adobe Reader bản Windows | `works-native` | NaMiOffice/Okular/Firefox mở trực tiếp; Wine cho Office đầy đủ nổi tiếng vỡ (Click-to-Run/activation). | **native** (NaMiOffice/Okular) — KHÔNG Wine |
| **Tiện ích Win32 đơn giản** (không DB/driver/USB/in đặc thù) | Notepad++, công cụ chuyển đổi file nhỏ | `wine-good` | Đúng ca Wine chạy tốt nhất lịch sử; dùng để **thử đầu tiên** xác nhận chuỗi capsule. | **wine** (capsule) — `generic-installer-template.json`; app nhẹ cụ thể: `docs/compat/recipes/notepadplusplus-template.json` |
| **App .NET Framework (WinForms/console)** | App nội bộ tự viết, HTKK (phần lập tờ khai) | `wine-partial` (có thể lên `wine-good`) | Thử **Wine-Mono trước**, hạ xuống `dotnet40/48` nếu thiếu runtime (ADR-0015). | **wine** — `dotnet-app-template.json` (mono-first); preset HTKK: `app-presets/htkk.json` |
| **App .NET dùng WPF** | App .NET giao diện hiện đại | `wine-broken` trên Mono → `wine-partial` trên Wine | **Mono KHÔNG hỗ trợ WPF**; phải thử Wine, vẫn không chắc đủ. | **wine** (bỏ route mono) — `dotnet-app-template.json` + thêm dotnet4x |
| **Game/app DirectX 9–11 nhẹ/cũ** (không anti-cheat, không DRM chặn Linux) | Game đơn cũ | `wine-partial` | Wine + **DXVK** (D3D9–11 → Vulkan) chạy mượt NHIỀU game — **NẾU** có driver Vulkan thật cho GPU. | **wine** — `directx-game-dxvk-template.json` (+ tiền-kiểm Vulkan) |
| **Game Direct3D 12** | Game mới hơn | `wine-partial` | Qua **vkd3d-proton**, kém trưởng thành hơn DXVK; cần Vulkan 1.1+ + GPU mới. | **wine** — template DXVK, đổi verb `dxvk`→`vkd3d` |
| **App cần USB-token/driver phần cứng** (ký số, scanner/thiết bị đo đặc thù) | App ký số qua token; app điều khiển thiết bị | `blocked` | Wine **không cấp driver kernel Windows** (ADR-0015) — giới hạn kiến trúc toàn cầu. | **web** (ký số từ xa SmartCA/MySign) nếu có; nếu không → `blocked`. Xem `KY-SO-PKCS11-RESEARCH.md` |
| **Game có anti-cheat chạy ở kernel** | Vanguard, GameGuard, EAC/BattlEye chế độ kernel, nhiều tựa Denuvo | `blocked` | Anti-cheat nạp **driver kernel `.sys`** và/hoặc **cố ý từ chối Wine** — DXVK/vkd3d KHÔNG vượt được. | **blocked** (kiến trúc toàn cầu) — không có recipe |
| **Phần mềm kế toán đầy đủ (MISA SME) + token ngân hàng** | MISA SME; token Internet Banking doanh nghiệp | `blocked` (workflow đầy đủ) | Cần **SQL Server** (Wine không chạy) + **USB-token/driver/plugin** Windows; xem §2. | Client: thử GUI với dữ liệu GIẢ; DB cần VM Windows (`APP-MIS-002`); ký/ngân hàng → web+app điện thoại nếu có |
| **App có bản web/native sẵn** | AMIS web, eTax web, Zalo web, trình duyệt, giải nén | `web-route` / `works-native` | Đã có đường tốt hơn, ổn định hơn — đừng mở Wine (thứ tự `native → web → …`). | **web** (Firefox) / **native** — KHÔNG Wine |

### 3.4 Chuẩn bị .NET — Wine-Mono (tự có mỗi prefix) vs .NET Framework THẬT (winetricks, theo app)

Mục tiêu owner (ưu tiên #3): khi người dùng mở app Windows **cần .NET**, NaMiOS
nên **"luôn đáp ứng được yêu cầu"** — tức tự chuẩn bị runtime .NET trong prefix
để app .NET **có cơ hội** chạy. Cơ chế đã có + ma trận trung thực dưới đây.
**Mọi dòng vẫn `specified` / "chưa kiểm chứng", `verified_on_host: NO`.**

**Hai lớp runtime .NET trong một prefix Wine (thứ-tự-rẻ-trước ADR-0015):**

| Lớp | Nó là gì | Vào prefix KHI NÀO | Giới hạn thật (không nói khác) |
| --- | --- | --- | --- |
| **Wine-Mono** (ưu tiên, rẻ nhất) | Bản .NET Framework **thay thế miễn phí** do Wine cung cấp | **Thiết kế NaMiOS (cập nhật 12/09):** `create` chạy `wineboot --init` với `mscoree` TẮT nên prefix mới KHÔNG nạp Mono ngay (tránh treo/chặn app không cần .NET). Mono nạp **khi app .NET chạy lần đầu** — Wine tự lấy từ bộ cài **offline** đã bó sẵn ở `/usr/share/wine/mono` (hook `0661-wine-mono-bundle`), KHÔNG cần mạng; thiếu bộ cài + không mạng → prefix **thiếu Mono**. Chủ động: `prepare-dotnet --mono`. | KHÔNG tương đương 100% .NET Framework của Microsoft; **không hỗ trợ WPF đầy đủ**; thiếu vài API + nhiều P/Invoke Win32. "Có Mono" **≠** "app chạy đúng". |
| **.NET Framework THẬT của Microsoft** (chỉ khi Mono không đủ) | Bản redistributable chính của Microsoft (dotnet48/40/35sp1…) | Cài **theo-app, có chủ đích** qua `winetricks dotnetXX` vào **riêng** prefix đó; **tải payload từ máy chủ Microsoft** lúc chạy (cần Internet). | Nặng, **dễ vỡ** theo version; phải **pin + retest theo hash** (U13-10); 'cài xong' KHÔNG chứng minh app chạy đúng. |

**Công cụ (đã ship, `untested`):**

- `namios-wine-capsule create <app-id>` — dựng prefix với `mscoree,mshtml=`
  (không để cài Mono/Gecko chặn app không-.NET) + best-effort (chỉ báo thất
  bại khi prefix thật sự chưa khởi tạo); sau đó **tự BÁO** trạng thái Wine-Mono
  và liệu có bộ cài **offline** (`/usr/share/wine/mono`) để tự nạp khi cần hay
  không — trung thực, không hứa app .NET nào chạy được. **Cập nhật 17/12/2026:**
  `create` nay **TỰ tiền-kiểm runtime Wine 32-bit** trước khi dựng prefix; nếu
  thiếu (ISO build không có `wine32:i386`), nó in **thông báo tiếng Việt rõ
  ràng + cách admin khắc phục** thay cho lỗi thô `c0000135` — và nếu wineboot
  vẫn hỏng vì lý do đó, thông báo tương tự xuất hiện ở bước báo lỗi (biến "sập
  không rõ lý do" thành notice hành-động-được). Fail-safe: vẫn tạo prefix.
- `namios-wine-capsule prepare-dotnet-core <app-id>` — tuyến **trung thực cho
  app .NET Core/.NET 5–8** (ILSpy-class), KHÁC `prepare-dotnet` (vốn Mono-first
  cho .NET Framework). Không cờ: CHỈ hướng dẫn (ưu tiên chạy `dotnet` **native**
  trên Linux, KHÔNG Wine; báo máy có `dotnet` chưa) — **không cài gì**.
  `--prefix-runtime <verb>` (opt-in, allowlist riêng `dotnetdesktop6/7/8`,
  `dotnet6/7/8`, `dotnetcore*`) mới cài .NET Runtime **Windows** của Microsoft
  vào prefix qua winetricks (tải lúc chạy, KHÔNG bó trong ISO). Wine-Mono KHÔNG
  dùng cho Core. Chi tiết: `docs/wine/DOTNET-CORE-WINE.md`.
- `namios-wine-capsule prepare-dotnet <app-id>` — **chỉ ĐỌC + báo** trạng thái
  Mono của prefix; `--mono` **nạp Wine-Mono** (ưu tiên bộ cài offline đã bó,
  không mạng; nếu không có thì Wine tự tải online) — mono-first; `--framework
  dotnet48` (allowlist) mới **cài .NET Framework THẬT** (opt-in, tải từ
  Microsoft, theo-app); `--list-frameworks` liệt kê các bản .NET cài được.
- Hook build `0661-wine-mono-bundle.hook.chroot` — bó sẵn bộ cài Wine-Mono
  **offline** vào ISO (derive version từ `appwiz.cpl`, tải từ mirror WineHQ
  chính thức lúc build, fail-safe). Là cơ chế để .NET chạy được KHÔNG cần
  Internet. `verified_on_host: NO`.
- `nRun` (lớp thân thiện `namios-windows-app`) — khi cài app, **hỏi tuỳ chọn**
  (opt-in) có chuẩn bị .NET không, dùng gợi ý của `namios-compat-assessor` để
  đặt mặc định; mặc định **mono-first** (KHÔNG cài .NET Framework thật nếu
  người dùng không chọn). Cũng có ở "Quản lý → Chuẩn bị .NET" cho app đã cài.

**Ma trận .NET: Mono-đủ vs cần-.NET-thật (kỳ vọng, CHƯA kiểm chứng):**

| Loại app .NET | Mono (Wine-Mono) đủ? | Kỳ vọng | Hành động |
| --- | --- | --- | --- |
| **.NET hiện đại (Core/5–8)** — có `*.runtimeconfig.json`/`*.deps.json` (ví dụ **ILSpy**: log *"App host version 6.0.24"*, *"You must install .NET to run this application"*, kiến trúc x64) | **KHÔNG** — Wine-Mono CHỈ thay .NET Framework, **không cung cấp .NET Core/5–8** | `works-native` qua `dotnet` (nếu không gọi API Windows); nếu CHỈ có Mono trong Wine → `wine-broken` | Tuyến `dotnet-native`, **không Wine**: chạy bằng `dotnet` trên Linux. KHÔNG dùng `prepare-dotnet --mono` (Mono vô dụng với Core). Nếu buộc chạy `.exe` Windows trong prefix: phải cài **.NET Desktop Runtime (Windows) của Microsoft** vào prefix (nặng, theo-app) — KHÔNG phải Mono. **Công cụ (17/12/2026):** `namios-wine-capsule prepare-dotnet-core <app-id>` — không cờ chỉ **hướng dẫn** TUYẾN A (dotnet native, báo máy có `dotnet` chưa); `--prefix-runtime <dotnetdesktop8\|dotnet8\|…>` mới cài .NET Runtime Windows vào prefix (opt-in, winetricks tải từ Microsoft lúc chạy, KHÔNG bó trong ISO). Chi tiết: `docs/wine/DOTNET-CORE-WINE.md`. Đây là **GIỚI HẠN ghi rõ**, không bịa "Mono chạy được Core". |
| **.NET Framework WinForms/console, không DB/in/USB** | **Nhiều khả năng ĐỦ** với Wine-Mono | `wine-partial` → có thể `wine-good` | Thử chạy trên Wine-Mono trước; chỉ `prepare-dotnet --framework dotnetXX` nếu app báo thiếu .NET. |
| **.NET Framework dùng WPF** | **KHÔNG** (Mono không làm WPF) | `wine-broken` trên Mono → `wine-partial` trên Wine+.NET thật | Bỏ qua Mono; `prepare-dotnet --framework dotnet48` — vẫn không chắc đủ. |
| **.NET Framework cần P/Invoke Win32 sâu / COM đặc thù** | Thường **KHÔNG** | `wine-partial` | Thử Mono; nếu lỗi assembly/P-Invoke → `dotnet48`/`dotnet40` theo đúng version app cần. |
| **App .NET cần USB-token/ký số/in nghiệp vụ/SQL Server** | Không liên quan — **rào kiến trúc** | `blocked` | .NET có đủ cũng KHÔNG cứu: Wine không cấp driver kernel / không chạy SQL Server (§2, ADR-0015). |

**Known-working vs unverified — SỰ THẬT ở bản alpha:**

- **Known-working (đã chạy thật, có evidence + qa_independent):** **KHÔNG CÓ
  dòng nào.** Chưa app .NET nào được chứng nhận `ready` trên máy thật.
- **Unverified (declared, not verified on host):** **TẤT CẢ** dòng trên. Toàn
  bộ là **kỳ vọng dựa trên bản chất .NET + hành vi Wine/Mono công khai**, chưa
  chạy thật. Preset có sẵn `app-presets/htkk.json` + template
  `recipes/dotnet-app-template.json` đều `verdict.status: untested`. **Bó
  Wine-Mono offline (hook 0661) cũng `verified_on_host: NO`:** chưa xác nhận
  trên build host rằng (a) `appwiz.cpl` nằm đúng đường dò + grep ra version,
  (b) tải được `.msi` lúc build, (c) app .NET trong capsule TỰ nạp Mono từ bộ
  cài offline và chạy đúng công việc thật. "Bó được Mono" KHÔNG nâng verdict.

> **Quy tắc trạng thái .NET (bắt buộc, không lách):** mọi dòng .NET ở trên mang
> trạng thái **`declared, not verified on host`** cho tới khi test với **đúng
> app thật** (app + version + hash), chạy **công việc thật** (không chỉ "mở
> GUI"/"cài xong"), trên **máy/phần cứng thật**, có **qa_independent** ký —
> theo `COMPAT-ROUTING.md` §4. "Chuẩn bị .NET thành công" (Wine-Mono có mặt
> hoặc `winetricks dotnet48` báo mã 0) **tuyệt đối KHÔNG** được tự nâng verdict
> lên `ready`. NaMiOS **không** tuyên bố "chạy mọi app .NET/Windows".

### 3.5 Prep-recipe nhanh cho app VN/Windows hay dùng (công thức chuẩn bị)

Đây là bảng **"cầm tay chỉ việc"** cho người dùng/pilot: với mỗi app VN/Windows
hay gặp, ghi **loại runtime cần**, **công thức chuẩn bị (prep recipe)** cụ thể
(dùng template/preset nào, verb nào, cờ nào), **nhãn kỳ vọng §1.1** và **trạng
thái**. **Mọi dòng dưới đây là "chưa kiểm chứng trên host" (`verified_on_host:
NO`) — KHÔNG dòng nào là verdict `ready`; cột "Nhãn kỳ vọng" chỉ để quyết định
có đáng thử không, KHÔNG được tự nâng thành verdict chính thức (§1 quy tắc bắt
buộc).** Ưu tiên tuyến RẺ HƠN trước (`native → web → … → wine`, ADR-0015): nếu
cột prep-recipe nói "native/web" thì **đừng mở Wine**.

| App VN/Windows (chưa có hàng riêng) | Loại runtime cần | Prep recipe (cách chuẩn bị cụ thể) | Nhãn kỳ vọng §1.1 | Trạng thái |
| --- | --- | --- | --- | --- |
| **UltraViewer** (hỗ trợ/điều khiển từ xa — rất phổ biến ở SME VN) | Win32 + .NET Framework + **mạng** (không có bản Linux) | **Ưu tiên native/web:** dùng RustDesk/AnyDesk/TeamViewer bản Linux (xem dòng dưới). Nếu buộc dùng UltraViewer: `generic-installer-template.json` (prefix sạch), thử Wine-Mono trước (route mono); BẮT BUỘC **bật `--network` (opt-in, công bố ngoại lệ SEC-004)**. Điều khiển từ xa thật cần đầu kia online để kiểm. | `wine-partial` → `unknown` (chưa rõ điều khiển/clipboard/truyền file có chạy) | chưa kiểm chứng trên host |
| **TeamViewer / AnyDesk / RustDesk** (điều khiển từ xa có bản Linux) | Native Linux (KHÔNG cần Wine) | Cài **bản Linux chính thức** của hãng (TeamViewer .deb, AnyDesk .deb, RustDesk) — đừng chạy bản `.exe` Windows qua Wine. | `works-native` | chưa kiểm chứng trên host |
| **EVKey** (gõ tiếng Việt, thay UniKey) | Native IME (KHÔNG cần Wine) | Như UniKey (§3.1): dùng **IME native** `ibus-bamboo`/`ibus-unikey` toàn hệ; chạy `evkey.exe` trong Wine chỉ gõ được trong app của chính prefix đó, vô nghĩa. | `works-native` | chưa kiểm chứng trên host |
| **Phần mềm kế toán VN khác MISA** (Fast Accounting, Bravo, AccNet, Effect, SAS INNOVA…) | .NET Framework (client) + **thường kèm CSDL (SQL Server/MSSQL)** + có thể in nghiệp vụ/USB-token | `dotnet-app-template.json` (mono-first) cho RIÊNG client, chạy với **dữ liệu GIẢ** để xem GUI mở tới đâu (APP-MIS-005). **CSDL SQL Server KHÔNG có đường Wine** → cần máy/VM Windows riêng (APP-MIS-002), như MISA SME §2. **CHƯA khảo sát per-vendor** — không suy đoán tên bản/phiên bản cụ thể. | `wine-partial` (chỉ GUI/dữ liệu giả) → `blocked` (workflow đầy đủ cần SQL Server/in/ký) | chưa kiểm chứng trên host |
| **IDM — Internet Download Manager** (`.exe`) | Win32 + tích hợp bắt link trình duyệt (BHO/extension Windows) | **Ưu tiên native:** uGet/aria2/`wget` tải tốt trên Linux. Nếu vẫn muốn IDM: `generic-installer-template.json` — nhưng **tích hợp bắt-link với Firefox Linux KHÔNG hoạt động** (extension Windows không bơm ra Firefox native). | `works-native` (uGet/aria2) → `wine-partial` (IDM thiếu tích hợp trình duyệt) | chưa kiểm chứng trên host |
| **Foxit Reader / Adobe Acrobat** (bản Windows, theo tên) | Win32/.NET (đọc PDF) | **Ưu tiên native:** Okular/Firefox đọc PDF (§3.1). Chỉ khi cần tính năng RIÊNG (điền form phức tạp, ký PDF theo chuẩn, so sánh bản) mới cân nhắc Wine: `generic-installer-template.json`, thêm phụ thuộc theo lỗi thật; ký số PDF bằng USB-token thì xem mục ký số §2 (`blocked`). | `works-native` (đọc/in thường) → `wine-partial`/`unknown` (tính năng riêng) | chưa kiểm chứng trên host |
| **AutoCAD / phần mềm CAD kỹ thuật** (bản Windows) | Nặng: DirectX/OpenGL + licensing online + (bản mới) .NET | **Ưu tiên native:** FreeCAD/LibreCAD/QCAD (hoặc BricsCAD có bản Linux). Bản mới AutoCAD licensing online + đồ hoạ nặng → Wine nhiều khả năng vỡ; cần tiền-kiểm Vulkan (§3.2) nếu thử `directx-game-dxvk-template.json`-kiểu. | `wine-broken` → `blocked` (bản mới licensing/đồ hoạ) | chưa kiểm chứng trên host |
| **File `.exe` nhỏ / portable không rõ phụ thuộc** | Win32 thuần (có thể cần VC++ runtime `vcrun` hoặc .NET) | `generic-installer-template.json` — **prefix sạch, verbs rỗng**; chạy thử, chỉ thêm phụ thuộc TỪNG BƯỚC theo **thông điệp lỗi thật**. Nếu lỗi thiếu .NET → chuyển `dotnet-app-template.json` (Wine-Mono trước). Nếu lỗi thiếu VC++ runtime (`vcrun…`) → đi lối "thư viện phổ biến" opt-in của `nRun` (`recommended-winetricks-verbs.txt`), KHÔNG cài bừa "cho chắc". | `wine-good` (nếu Win32 nhẹ, không in/USB/DB) | chưa kiểm chứng trên host |

**Tra nhanh prep-recipe cho app ĐÃ có hàng riêng** (đừng lặp lại — xem hàng gốc
để biết lý do đầy đủ):

| App | Hàng gốc | Prep recipe một dòng |
| --- | --- | --- |
| **HTKK** (lập/xuất tờ khai) | §2 + §3.3 | Preset `app-presets/htkk.json` (route `mono` trước → `wine+dotnet-framework` qua `dotnet35sp1`); phần ký/nộp KHÔNG qua Wine (web/ký-số-từ-xa). |
| **UniKey** | §3.1 | **native** IME `ibus-bamboo`/`ibus-unikey` — KHÔNG Wine. |
| **MISA SME** | §2 | Client: `dotnet-app-template.json` (mono-first) + dữ liệu GIẢ; SQL Server cần VM Windows (APP-MIS-002). AMIS = web. |
| **PDF (Foxit/Adobe đọc)** | §3.1 | **native** Okular/Firefox — KHÔNG Wine. |
| **Notepad++ + tiện ích Win32 nhỏ** | §3.1 | `docs/compat/recipes/notepadplusplus-template.json` (Win32 nhẹ) — app "thử đầu tiên" để xác nhận chuỗi capsule. |

**Verb .NET trong `prepare-dotnet` (opt-in, Mono-first):** allowlist của
`namios-wine-capsule prepare-dotnet --framework <verb>` gồm các bản .NET
Framework/.NET CÓ THẬT trong winetricks — nay thêm `dotnet461` và `dotnet481`
(.NET Framework 4.6.1 / 4.8.1). **Có trong allowlist KHÔNG nghĩa là sẽ tự cài:**
công cụ chỉ cài khi người dùng gọi tường minh `--framework`, luôn **thử
Wine-Mono trước** (ADR-0015). Xem danh sách đầy đủ bằng `prepare-dotnet
--list-frameworks`. VC++ runtime (`vcrun2015`/`vcrun2019`…) KHÔNG nằm trong
allowlist .NET này — nó thuộc lối "thư viện phổ biến" opt-in của `nRun`
(`recommended-winetricks-verbs.txt`), hỏi trước khi cài, cũng không tự chạy.

**Cho app .NET Core / .NET 5–8 (KHÁC .NET Framework):** dùng lệnh riêng
`namios-wine-capsule prepare-dotnet-core <app-id>` — ưu tiên hướng dẫn chạy
`dotnet` **native** trên Linux (không Wine); chỉ `--prefix-runtime
<dotnetdesktop8|dotnet8|…>` (allowlist Core riêng) mới cài .NET Runtime Windows
vào prefix (opt-in). **Wine-Mono KHÔNG chạy được .NET Core** nên `prepare-dotnet
--mono` vô dụng với loại app này. Chi tiết: `docs/wine/DOTNET-CORE-WINE.md`.

## 4. Những gì CHẮC CHẮN không claim ở bản alpha (nhắc lại từ ADR-0015, không lặp lại tranh luận)

- Ký số **USB token** qua app Windows chạy trên Wine → `blocked` mặc định.
- **In nghiệp vụ** (hóa đơn, máy in nhiệt, khổ đặc thù) qua app Wine → chưa
  chứng minh = `partial`/`blocked`, không `ready`.
- **MISA/HTKK/HĐĐT/BHXH** cụ thể → chưa tuyên bố hỗ trợ; từng app cần hồ sơ
  riêng + người nghiệp vụ ký duyệt (U13-13, P2).
- App .NET Framework dùng **WPF** trên **Mono** → không chạy.
- App cần **driver phần cứng Windows** (scanner đặc thù, thiết bị đo, khóa
  cứng ngoài USB-token đã nêu) → Wine không cấp driver kernel.
- **Game có chống gian lận chạy ở kernel** (EAC/BattlEye kernel, Vanguard,
  GameGuard) và nhiều tựa Denuvo → `blocked`. **DXVK/vkd3d KHÔNG vượt được
  anti-cheat** — nó chỉ dịch đồ hoạ DirectX→Vulkan, không đụng tới tầng
  kernel mà anti-cheat yêu cầu (xem `docs/wine/DIRECTX-DXVK-VKD3D.md` §0).
  Đây là giới hạn Wine toàn cầu, không riêng NaMiOS.

## 5. Cách tự kiểm tra một app cụ thể (quy trình, không phải lời hứa kết quả)

1. Thử tuyến RẺ HƠN trước (ADR-0015 §"Quyết định" mục 1): có web không? có
   bản native Linux/middleware Linux của vendor không? Nếu có, dùng tuyến đó
   — đừng mở Wine ra nếu không cần.
2. Nếu phải dùng Wine: dùng `namios-windows-app` (lớp thân thiện) hoặc
   `namios-wine-capsule` trực tiếp (lớp cách ly, cho người rành kỹ thuật) để
   tạo một capsule RIÊNG cho app đó — không dùng chung prefix với app khác.
3. Điền một **hồ sơ app** theo đúng schema `COMPAT-ROUTING.md` §3 — đặc
   biệt mục `workflow_tested` phải là **công việc thật** (xuất file đúng, in
   ra tờ đúng, ký ra chữ ký hợp lệ đối chiếu được), không phải "mở được GUI".
4. Theo danh sách test cần máy thật ở `docs/specs/WINE-CAPSULE.md` §7 (hai
   app không xung đột DLL, đổi hash phải retest, malware fixture không đọc
   toàn bộ home) trước khi tin cách ly đã đạt.
5. Verdict cuối (`ready|partial|blocked`) CHỈ được nâng theo quy tắc
   `COMPAT-ROUTING.md` §4 — không bao giờ tự nâng vì "mở được"/"cài xong"/
   "test trong máy ảo".

### 5.1 Cách báo cáo app Windows đã thử (form cộng đồng — để pilot ghi nhận)

Khi pilot/người dùng đã thử một app Windows (chạy được, chạy một phần, hay
không chạy), **hãy ghi nhận lại** để cộng đồng và lab NaMiOS có test case thật
— đây là đóng góp quý nhất. Đã có sẵn **form báo cáo tương thích**, KHÔNG cần
tạo mới:

- **Form issue (khuyến nghị):** `.github/ISSUE_TEMPLATE/compatibility_report.yml`
  — mở issue trên GitHub, chọn mẫu *"🧩 Báo cáo tương thích / Compatibility
  report"*. Form hỏi đúng những gì cần: **app + phiên bản CHÍNH XÁC**, mode đã
  thử (native/web/Wine/VM), **kết quả so với Windows**, **workflow đo được**
  (KHÔNG chỉ "mở được"), môi trường (bản NaMiOS/Wine/máy in/USB token), và log
  **đã che nhạy cảm**. Issue tự gắn nhãn `community-unverified`.
- **Hướng dẫn đầy đủ:** `docs/community/COMPATIBILITY-CONTRIBUTION.md`.

**Trung thực (bắt buộc, khớp chính form):** báo cáo cộng đồng được ghi là
**"CHƯA kiểm chứng"** — nó **gợi ý test case**, **KHÔNG** tự thành "đã chứng
nhận/`ready`". Chứng nhận chỉ đến từ lab NaMiOS + bằng chứng tool +
`qa_independent` ký (COMPAT-ROUTING §4). **ĐỪNG gửi** dữ liệu kế toán/khách
hàng thật, PIN/khóa ký số, thông tin cá nhân — che hết trước khi gửi. Lỗ hổng
bảo mật thì KHÔNG mở issue công khai (xem `config.yml` → `docs/SECURITY.md`).

## 6. Nguồn

- `docs/adr/ADR-0015-dotnet-windows-compat-strategy.md` — chiến lược tuyến,
  dẫn WineHQ [2] cho giới hạn driver kernel.
- `docs/specs/COMPAT-ROUTING.md` — taxonomy 7 tuyến + schema hồ sơ.
- `docs/specs/WINE-CAPSULE.md` — mô hình cách ly, giới hạn đã biết (§8).
- `distro/.../usr/local/bin/namios-wine-capsule` — runner cách ly; nay có
  `prepare-dotnet <app-id> [--framework <verb>] [--list-frameworks]` (báo trạng
  thái Wine-Mono + opt-in cài .NET Framework thật của Microsoft qua winetricks,
  theo-app) và tự báo trạng thái .NET khi `create`. Là cơ sở cho §3.4/§3.5.
  Allowlist `prepare-dotnet` nay gồm thêm `dotnet461`/`dotnet481` (.NET
  Framework 4.6.1/4.8.1, verb winetricks CÓ THẬT) — vẫn opt-in, Mono-first,
  không tự chạy; `verified_on_host: NO`.
- `.github/ISSUE_TEMPLATE/compatibility_report.yml` + `docs/community/
  COMPATIBILITY-CONTRIBUTION.md` — form báo cáo tương thích cộng đồng (nhãn
  `community-unverified`) dùng ở §5.1; `.github/ISSUE_TEMPLATE/config.yml` trỏ
  lỗ hổng bảo mật sang `docs/SECURITY.md` (KHÔNG mở issue công khai).
- `distro/.../package-lists/0660-dotnet-compat.list.chroot` §(C.1) — ghi chú
  trung thực về wine-mono: ứng viên tên gói ĐỂ COMMENT chờ `apt-cache show`
  xác minh trên trixie (chưa bịa tên), + 3 đường trung thực nếu trixie không
  đóng gói (Wine tự tải / winetricks dotnetXX / nhúng MSI cần ADR nguồn-gói).
- `distro/.../hooks/normal/0661-wine-mono-bundle.hook.chroot` (mới,
  2026-12-09) — hiện thực đường (3) của 0660 §(C.1) một cách fail-safe: derive
  version Wine-Mono từ `appwiz.cpl` của wine đã cài, tải
  `wine-mono-<ver>-x86.msi` từ `dl.winehq.org` (mirror chính thức, Wine-Mono
  giấy phép MIT phân phối lại tự do) vào `/usr/share/wine/mono/` lúc build để
  .NET chạy OFFLINE; thiếu wine/không derive/offline/file lỗi → bỏ qua + log,
  KHÔNG abort build; không commit binary vào repo. `verified_on_host: NO`.
- `docs/spec-package/specs/DAC_TA_HE_DIEU_HANH.md` (`APP-MIS-001..008`,
  `WIN-008`) — phân tích MISA/kế toán chi tiết nhất đã có trong repo.
- `docs/specs/PHU-LUC-02-HE-SINH-THAI-VN.md` (`ECO-003/ECO-005/ECO-009`),
  `docs/STATUS.md` — 8 trạng thái công bố, danh bạ ngành thật.
- `catalog/services/*.json` — 12 entry danh bạ ngành (MISA SME/AMIS, HTKK,
  eTax/eTax Mobile, hóa đơn điện tử, BHXH + công cụ ký số + I-VAN TS24,
  VNACCS hải quan) — mọi entry hiện `not_inventoried` (host build không mở
  được domain .gov.vn/vendor nào, xem `source_check` trong từng file).
- `docs/wine/KY-SO-PKCS11-RESEARCH.md` (mới, 11/11/2026) — khảo sát web thật
  per-vendor (Viettel-CA/VNPT-CA/FPT-CA), công cụ cộng đồng MacSigner, và
  phát hiện "ký số từ xa" (SmartCA/MySign) là tuyến `web` không cần Wine —
  nguồn đầy đủ (URL, ngày truy cập, loại nguồn) ở §6 của file đó. Các dòng
  HTKK/eTax/USB token/iTaxViewer trong §2-3 ở trên đã cập nhật theo khảo sát
  này, đánh dấu rõ "Cập nhật 11/11/2026" để phân biệt với bản phân tích gốc
  10/11/2026.
- `includes.chroot/etc/skel/.config/namios-wine/app-presets/htkk.json` —
  capsule recipe (`untested`) cho riêng bước lập/xuất tờ khai HTKK, dùng
  route `mono` → `wine+dotnet-framework` theo kết luận HTKK dùng .NET
  Framework 3.5 (không phải Java) ở §2 trên.
- `docs/wine/DIRECTX-DXVK-VKD3D.md` (mới, 11/11/2026) — thiết kế tuyến đồ
  hoạ/game DirectX→Vulkan (DXVK cho D3D9–11, vkd3d-proton cho D3D12): điều
  kiện tiên quyết Vulkan ICD, gói Debian trixie cần `apt-cache show`, đường
  install-from-release, và danh sách game `blocked` vì anti-cheat kernel.
  Là nguồn cho §3.2 trên.
- `docs/wine/recipes/directx-game-dxvk-template.json`,
  `docs/wine/recipes/dotnet-app-template.json` (app .NET, route-mono-trước),
  `docs/wine/recipes/generic-installer-template.json` (bộ cài tổng quát,
  chẩn đoán từng bước) + `docs/wine/recipes/README.md` — template capsule
  recipe theo category (tất cả `untested`), ánh xạ 1-1 với các dòng §3.3.
  Template DirectX kèm bước tiền-kiểm Vulkan.
