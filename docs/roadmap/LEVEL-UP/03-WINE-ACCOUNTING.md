# NaMiOS LEVEL-UP 03 — "Bấm là chạy" cho kế toán/văn phòng + Ký số từ xa 1-click

> **Loại tài liệu:** KẾ HOẠCH (research + design). **KHÔNG** phải mã nguồn, **KHÔNG**
> đổi code OS, **KHÔNG** commit/build. Chỉ tạo đúng file này.
>
> **Trạng thái sự thật:** `specified` / **`verified_on_host: NO`** cho mọi dòng
> nói "chạy được/dùng được". Chưa cắm USB token thật, chưa chạy HTKK/MISA thật
> trên máy NaMiOS nào. Tài liệu này **xây TRÊN** nền đã có (capsule, hook
> `0409`/`0661`, nRun, nServices "Trung tâm Ký số", compat-assessor,
> `COMPAT-ROUTING.md`), **không** làm lại các thứ đó.
>
> **Ngày khảo sát web:** 17/12/2026 (bổ sung cho khảo sát 11/11/2026 ở
> `docs/wine/KY-SO-PKCS11-RESEARCH.md`). Nguồn ở §9.
>
> **Quy tắc vàng (ADR-0015, COMPAT-ROUTING §0):** *GUI mở ra ≠ app dùng được.*
> Không bao giờ map "mở được"/"cài xong"/"thoát mã 0" thành verdict `ready`.

---

## 0. Vì sao đây là "make-or-break" cho giữ chân người dùng

Đối tượng chính của NaMiOS là **kế toán/văn phòng Việt**. Hai việc quyết định họ
ở lại hay bỏ về Windows:

1. **Phần mềm Windows nghiệp vụ "bấm-là-chạy"** — HTKK, MISA, phần mềm kế toán
   khác, tiện ích văn phòng. Hiện nay người dùng phải tự gõ CLI, tự viết recipe
   JSON, tự đoán `--arch` — quá sức với kế toán.
2. **Ký số (chữ ký số)** — nếu không ký được tờ khai/hoá đơn thì toàn bộ NaMiOS
   vô dụng với nghề kế toán, bất kể desktop đẹp tới đâu.

**Phát hiện cốt lõi (đã có bằng chứng, không suy đoán):** điểm nghẽn ký số
**KHÔNG** nằm ở Wine — nó nằm ở driver USB token. Và **đã có đường vòng thật**:
ký số **từ xa** (VNPT SmartCA / Viettel MySign) ký qua **trình duyệt + app điện
thoại**, máy tính không bao giờ chạm khoá bí mật → **chạy ngay trên Firefox của
NaMiOS**, không cần Wine, không cần driver (§4, `KY-SO-PKCS11-RESEARCH.md` §4).

Vì vậy chiến lược LEVEL-UP này là: **biến những mảnh rời đã có thành một trải
nghiệm liền mạch 1-click**, cộng thêm **recipe dẫn-từng-bước cho từng app**, cộng
một **CSDL verdict máy-đọc-được** để Trợ lý (nAssistant) + nRun + nServices đều
nói **cùng một sự thật trung thực** về từng app.

---

## 1. Nền đã có — xây TRÊN cái này, đừng làm lại

| Thành phần | Đường dẫn | Vai trò trong LEVEL-UP này |
| --- | --- | --- |
| **nRun** (lớp thân thiện Wine) | `.../usr/local/bin/namios-windows-app` + `.desktop` `Name[vi]=Chạy phần mềm Windows` | Mặt tiền 1-click cho cài/chạy app Windows. Sẽ **gắn recipe per-app** + đọc verdict DB. |
| **Wine Capsule** (lõi cách ly) | `.../usr/local/bin/namios-wine-capsule` | Backend: `create`/`run`/`prepare-dotnet`/`prepare-dotnet-core`/`snapshot`/`list`. **Không sửa.** |
| **Hook `0409-wine-i386-multiarch`** | `.../hooks/normal/0409-...hook.chroot` | ĐÃ cài `wine32:i386` + GL/font i386 → hết `c0000135`/`syswow64`. **Điều kiện tiên quyết đã xong** — mọi recipe .NET/32-bit dựa vào đây. |
| **Hook `0661-wine-mono-bundle`** | `.../hooks/normal/0661-...hook.chroot` | ĐÃ bó Wine-Mono offline vào `/usr/share/wine/mono` → app .NET Framework tự nạp Mono không cần mạng. |
| **nServices — "Trung tâm Ký số"** | `.../opt/namios/namios_dichvu-src/` (`ui.py`, `envcheck.py`, `catalog.py`, `services_vn.json`) + `.desktop` `Name[vi]=Cổng Dịch vụ Việt` | **ĐÃ có** 1-click mở cổng SmartCA/MySign/eTax + dò PKCS#11 + ký `.p12` qua Okular/LibreOffice. Cần **nâng cấp/hợp nhất**, không viết lại. |
| **nAssistant** (Trợ lý) | `.../opt/namios/namios_assistant-src/` (`engine/`, `kb/`, `data/`) | AI chat sửa lỗi theo subsystem (có `wine`). Sẽ **surface verdict DB** để trả lời "app X chạy được không trên NaMi?". |
| **compat-assessor** | `.../usr/local/bin/namios-compat-assessor` | Phân tích tĩnh 1 file → `--json` trả `dotnet_world` + `recommended_route` + `final_verdict=REQUIRES_REAL_RUN`. nRun đã gọi qua `dotnet_hint_for_exe()`. |
| **COMPAT-ROUTING.md** | `docs/specs/COMPAT-ROUTING.md` | Taxonomy 7 tuyến + schema hồ sơ §3 + quy tắc verdict §4. **Nguồn luật** cho verdict DB. |
| **app-presets** | `.../etc/skel/.config/namios-wine/app-presets/` (hiện chỉ `htkk.json`) | Nơi ship recipe điền-sẵn per-app. Sẽ **mở rộng** (mono-first, trung thực). |
| **catalog/services/** | `catalog/services/*.json` (12 entry, đa số `not_inventoried`) | Hồ sơ khảo sát dịch vụ VN cấp repo. |

**Ba "mặt tiền" cần nói cùng một sự thật:** nRun (cài/chạy), nServices (cổng
dịch vụ + ký số), nAssistant (hỏi-đáp). Hôm nay mỗi cái có từ vựng trạng thái
RIÊNG (xem §5) → nguy cơ nói lệch nhau. LEVEL-UP này **hợp nhất** chúng qua một
verdict DB.

> **Lưu ý tên gọi:** đề bài nhắc "nWine" — trong repo **không có** tool tên nWine.
> Tool người dùng cuối cho Wine là **nRun** (`namios-windows-app`). Tài liệu này
> dùng "nRun" cho đúng thực tế.

---

## 2. PHẦN A — "Bấm là chạy": recipe dẫn-từng-bước per-app

### 2.1 Bảng recipe + verdict (kỳ vọng, CHƯA kiểm chứng host)

Cột **Nhãn kỳ vọng** dùng vocab `WINE-COMPAT-MATRIX.md` §1.1 (6 nhãn). Cột
**Verdict** dùng vocab `COMPAT-ROUTING.md` §4 (`ready`/`partial`/`blocked`) — ở
đây mọi dòng tối đa là `partial`/`blocked` vì **chưa có `qa_independent` + chưa
`real-hardware`**. Ký hiệu ✦ = có bằng chứng web 17/12/2026 (§9).

| App | Loại thật | Tuyến đúng | Recipe (tóm tắt — chi tiết §2.2) | Nhãn kỳ vọng | Verdict (alpha) | Caveat trung thực |
| --- | --- | --- | --- | --- | --- | --- |
| **HTKK** (kê khai thuế) ✦ | Desktop .NET Framework WinForms (yêu cầu .NET 3.5 hoặc 4.5+ tùy bản; bản hiện hành ~5.5–5.6.x) | `mono` → `wine+dotnet-framework` | Preset `htkk.json`: thử `mono HTKK.exe` trực tiếp trước; nếu thiếu → capsule `create --recipe htkk.json` (`dotnet35sp1`+`msxml3/6`). **CHỈ** phủ lập/xuất XML offline. | `wine-partial` | `partial` (lập tờ khai) / `blocked` (ký+nộp — xảy ra trên web eTax) | Ký/nộp KHÔNG trong HTKK → đi §4. Số phiên bản .NET mâu thuẫn giữa các nguồn (3.5 vs 4.5+) → recipe phải thử `dotnet35sp1` trước, hạ `dotnet48` nếu bản mới cần. |
| **MISA SME** (client) ✦ | Desktop .NET + **SQL Server Express bắt buộc** (bundle 2019/2022, TCP 1433) + có nhánh USB token | `wine+dotnet-framework` (chỉ GUI) — **không đủ** | capsule riêng, dữ liệu GIẢ, xem GUI mở tới đâu. **KHÔNG** cài SQL Server qua Wine. | `wine-broken` → `blocked` (workflow đầy đủ) | `blocked` | SQL Server không có đường Wine hợp lệ → cần VM Windows (APP-MIS-002). KHÔNG ship preset (tránh ngụ ý "chạy được"). |
| **MISA AMIS Kế toán** | Web SaaS | `web` | nServices → mở `amis.misa.vn` trên Firefox | `web-route`/`works-native` | n/a (web) | Bước ký hoá đơn có thể cần ký-số-từ-xa (§4). Không phải việc Wine. |
| **UniKey** (gõ tiếng Việt) | Native IME tốt hơn | `native` | **KHÔNG Wine.** Dùng `ibus-bamboo`/`ibus-unikey` toàn hệ. | `works-native` | n/a | `unikey.exe` trong Wine chỉ gõ được trong app của chính prefix đó — vô nghĩa. Không liên quan hook 0409. |
| **EVKey** | Native IME | `native` | Như UniKey: dùng IME native. | `works-native` | n/a | Giống UniKey. |
| **Foxit Reader** (bản Windows) ✦ | Đọc/điền/ký PDF | `native` (đọc) / `wine` (tính năng riêng) | **Ưu tiên native:** Okular/Firefox đọc + LibreOffice điền form; ký PDF mềm `.p12` → Okular/LibreOffice (§4.3). Chỉ Wine khi cần tính năng Foxit riêng. | `works-native` → `wine-partial` | `partial` (nếu Wine) | Foxit **native Linux đã cũ** (bản Linux cuối ~2.4.5, 2022, distro cũ) → đừng dựa vào bản Linux Foxit; dùng Okular. Ký USB-token trong PDF = `blocked`. |
| **Zalo PC** ✦ | Electron/CEF nặng | `web` | nServices → `chat.zalo.me` (đã có `.desktop` `namios-zalo-web`). | `web-route` → `wine-broken` | `blocked` (qua Wine) | Zalo **không có bản Linux chính thức** (chỉ Win/macOS/Web). Bản cộng đồng (`zalos` Qt6, AppImage) = `unverified`, tự chịu rủi ro, **không** bó vào ISO. |
| **Fast Accounting / Bravo / AccNet / Effect / SAS INNOVA** | .NET Framework client + **thường SQL Server** + in/USB | `wine+dotnet-framework` (chỉ GUI) | `dotnet-app-template.json` (mono-first), dữ liệu GIẢ. CSDL SQL Server → VM Windows. | `wine-partial` → `blocked` | `blocked` (workflow đầy đủ) | CHƯA khảo sát per-vendor → không nói tên bản/phiên bản cụ thể. Giống MISA SME về rào SQL Server. |
| **iTaxViewer** (xem tờ khai XML) ✦ | Java + (bản mới) WebView2 | `blocked` (bản mới) / thử OpenJDK (bản cũ) | Bản mới: không thử Wine. Bản Java thuần cũ: thử `java -jar` native, KHÔNG Wine. | `blocked` (bản mới) | `blocked` | WebView2 (Edge nhúng) chỉ có trên Windows — Wine không giả lập đáng tin. |
| **eTax / Thuế điện tử** ✦ | Web (nộp, ký) | `web` + ký-số-từ-xa | nServices → `thuedientu.gdt.gov.vn`. Ký: chọn CA ký-số-từ-xa (§4). | `works-web` | n/a | Ký qua **USB token + "CT Signing"/"eSigner"** = `blocked` trên Linux (nguồn công khai ghi rõ "không tương thích macOS/Linux"). Ký-số-từ-xa = `works-web`. |
| **UltraViewer** (điều khiển từ xa) | Win32 + .NET + mạng, không có bản Linux | `native`/`web` thay thế → `wine` nếu buộc | Ưu tiên **RustDesk/AnyDesk/TeamViewer bản Linux**. Nếu buộc UltraViewer: `generic-installer-template.json` + `--network` (công bố ngoại lệ SEC-004). | `wine-partial` → `unknown` | `partial`/`unknown` | Clipboard/truyền file/điều khiển qua Wine chưa rõ. |
| **TeamViewer / AnyDesk / RustDesk** | Có bản Linux chính thức | `native` | Cài `.deb` Linux của hãng — đừng chạy `.exe` qua Wine. | `works-native` | n/a | — |
| **Tiện ích Win32 nhỏ** (Notepad++, convert file) | Win32 thuần | `wine` | `generic-installer-template.json` (prefix sạch). App **thử đầu tiên** để xác nhận chuỗi capsule. | `wine-good` | `partial` (chờ QA) | Không in/USB/DB → ca Wine tốt nhất. |

### 2.2 Công thức capsule CHÍNH XÁC (per-app, trung thực)

Mỗi recipe = một file theo schema "capsule recipe" (`docs/specs/WINE-CAPSULE.md`
§5 — KHÁC `contracts/app-manifest.schema.json`): `schema_version`, `capsule_id`,
`app{}`, `source{}`, `runner{}`, `winetricks_verbs[]`, `scope{filesystem,
network,usb}`, `test_workflow[]`, `verdict{}`. Dùng qua
`namios-wine-capsule create <id> --recipe <file>`.

**(a) HTKK — đã ship `htkk.json`, giữ nguyên tinh thần, bổ sung fallback .NET:**

```
# Bước 0 (RẺ NHẤT — thử trước, KHÔNG Wine): mono-complete trên Linux
mono /đường-dẫn/HTKK.exe           # nếu GUI mở + nhập/xuất XML OK → DỪNG

# Bước 1 (nếu Mono thiếu control/P-Invoke): capsule + .NET Framework thật
namios-wine-capsule create htkk --arch win64 \
  --recipe ~/.config/namios-wine/app-presets/htkk.json   # dotnet35sp1 + msxml3/6
namios-wine-capsule run htkk /đường-dẫn/HTKK_setup.exe    # cài
namios-wine-capsule run htkk "C:\Program Files\HTKK\HTKK.exe"  # chạy

# Bước 1b (nếu bản HTKK mới đòi .NET 4.x — nguồn web mâu thuẫn 3.5 vs 4.5+):
namios-wine-capsule prepare-dotnet htkk --framework dotnet48
```
*Caveat:* phủ **chỉ** lập/xuất XML offline. Ký + nộp → §4 (web eTax). Đối chiếu
XML xuất ra với bản Windows (nếu có) — "mở được" không đủ.

**(b) MISA SME — KHÔNG ship preset, chỉ cho "xem GUI" với dữ liệu giả:**

```
namios-wine-capsule create misa-sme-xem --arch win64
namios-wine-capsule prepare-dotnet misa-sme-xem --mono        # mono-first offline
namios-wine-capsule run misa-sme-xem /đường-dẫn/MISASME_setup.exe
# KHÔNG cài SQL Server qua Wine. Nếu GUI đòi kết nối SQL Server → DỪNG, verdict blocked.
```
*Caveat:* SQL Server Express (bundle của MISA, TCP 1433) **không** có đường Wine
→ workflow đầy đủ `blocked`; cần VM Windows (APP-MIS-002). Chỉ dùng dữ liệu GIẢ
(APP-MIS-005).

**(c) App .NET Framework WinForms chung (Fast/Bravo/app nội bộ):**

```
# dùng template mono-first có sẵn
namios-wine-capsule create <app-id> --arch win64 \
  --recipe docs/wine/recipes/dotnet-app-template.json   # winetricks_verbs rỗng
namios-wine-capsule run <app-id> /đường-dẫn/setup.exe
# chỉ khi báo thiếu .NET:
namios-wine-capsule prepare-dotnet <app-id> --framework dotnet48   # hoặc dotnet40
```

**(d) Tiện ích Win32 nhỏ / bộ cài lạ:**

```
namios-wine-capsule create <app-id> --arch win64 \
  --recipe docs/wine/recipes/generic-installer-template.json   # prefix sạch
namios-wine-capsule run <app-id> /đường-dẫn/app.exe
# thêm phụ thuộc TỪNG BƯỚC theo lỗi thật (vcrun… qua recommended-winetricks-verbs.txt)
```

**(e) App có bản web/native (AMIS, eTax, Zalo, trình duyệt, giải nén, IME):**
→ **không mở Wine.** nServices/nRun hướng người dùng sang tuyến `web`/`native`.

### 2.3 .NET Framework qua Wine-Mono — cập nhật caveat late-2026 ✦

Khảo sát 17/12/2026 (GitLab/GitHub wine-mono, §9):

- **Wine-Mono vẫn là tuyến rẻ nhất** cho app .NET Framework WinForms/console — và
  NaMi đã bó offline (hook 0661). Giữ **mono-first**.
- **WPF đang tiến bộ nhưng CHƯA đủ:** Wine-Mono 10.3 thêm Line/Page Services
  (một phần `System.Windows.Documents`); **11.1.0** thêm RTL text cơ bản cho WPF
  + sửa crash; **11.2.0** thêm stub `SpellCheck`. **Nhưng** app **.NET Framework
  4.x dùng WPF vẫn hỗ trợ HẠN CHẾ** (issue `wine-mono#223` phân tích gap thực
  tế). → Giữ kết luận cũ: **app WPF trên Mono = `wine-broken`**, phải thử
  `wine+dotnet-framework` (`dotnet48`), vẫn không chắc đủ.
- **`.NET Core/.NET 5–8` KHÁC hẳn** — Mono KHÔNG chạy được Core. Dùng
  `prepare-dotnet-core` (tuyến A = `dotnet` native Linux; tuyến B opt-in =
  `--prefix-runtime dotnetdesktop8`). Xem `DOTNET-CORE-WINE.md`.
- **Quy tắc không đổi:** "có Mono" / "winetricks dotnet48 mã 0" **≠** app chạy
  đúng. Verdict chỉ lên sau công việc thật + `qa_independent`.

---

## 3. (gộp vào §2) — xem bảng §2.1 cho "một trang"

*(Bảng category-level đầy đủ đã có ở `WINE-COMPAT-MATRIX.md` §3.3; không lặp lại.)*

---

## 4. PHẦN B — Ký số từ xa 1-click (make-or-break thật sự)

### 4.1 Sự thật kiến trúc (quyết định toàn bộ thiết kế)

| Tuyến ký | Khoá bí mật ở đâu | Cần gì trên máy NaMi | Verdict |
| --- | --- | --- | --- |
| **Ký số TỪ XA** (SmartCA/MySign) ✦ | HSM Cloud của CA (EAL4+) | **Chỉ Firefox** + app điện thoại của người dùng | `works-web` — **tuyến chính khuyến nghị** |
| **Chứng thư mềm `.p12`/`.pfx`** | File trên máy người dùng | Okular / LibreOffice (native) | `works-native` (ký PDF/ODF) |
| **USB token vật lý** (CSP/PKCS#11) ✦ | Trong token | Driver/middleware **Windows** kernel — Wine KHÔNG có | `blocked` (cả qua Wine lẫn PKCS#11 chuẩn, theo khảo sát 3 CA) |

**Bằng chứng web 17/12/2026 (§9):** trang chính thức VNPT SmartCA xác nhận ký
PDF/Word/Excel **qua trình duyệt**, khoá trên "HSM Cloud EAL4+", duyệt bằng app
điện thoại, **"không cần thiết bị chuyên dụng"**. Viettel MySign: "chỉ cần điện
thoại + Internet, không cần USB Token/SIM CA", khoá trên HSM Viettel-CA. → Tuyến
`web` chạy trên bất kỳ máy nào mở được trình duyệt, **gồm NaMiOS + Firefox**.

### 4.2 Luồng 1-click — nâng cấp "Trung tâm Ký số" của nServices (ĐÃ có phôi)

nServices (`namios-dichvu`) **đã** có sẵn trong `services_vn.json`:
`kyso.vnpt-smartca` (`open_web`, `works-web`), `kyso.viettel-mysign`
(`open_web`, `works-web`), `kyso.p12-local-sign` (`open_app`, `works-native`),
`kyso.usb-token-pkcs11` (`probe_pkcs11`, `blocked`), + `thue.thuedientu`,
`thue.htkk`. Thiết kế 1-click **polished** = hoàn thiện cái này, KHÔNG viết mới:

```
Người dùng mở nServices → thẻ "Trung tâm Ký số"
│
├─ [Bước 1 — nServices tự dò năng lực máy qua envcheck.py, CHỈ ĐỌC]
│    • Firefox? (ký từ xa cần)  • Okular/LibreOffice? (.p12 cần)
│    • pkcs11-tool + `--list-slots` (KHÔNG PIN) → works/unknown/blocked
│
├─ [Câu hỏi 1 câu, tiếng Việt] "Bạn ký bằng cách nào?"
│    ┌─ "Ký số từ xa (SmartCA/MySign/FPT…)"  ← KHUYẾN NGHỊ, hiện ĐẦU
│    │     → 1-click: xdg-open đúng cổng (smartca.vnpt.vn / viettelca.vn/mysign)
│    │       + 1 màn hình "cách ký": đăng nhập web → bấm Ký → mở app ĐT duyệt.
│    │       NaMi KHÔNG lưu đăng nhập, KHÔNG chạm khoá. (works-web)
│    ├─ "Chứng thư mềm .p12/.pfx (file)"
│    │     → 1-click mở Okular/LibreOffice để ký PDF/ODF. (works-native)
│    └─ "USB token cắm vào máy"
│          → chạy probe_pkcs11 (đọc, không PIN) → BÁO THẲNG:
│            "Token của bạn hiện KHÔNG dùng được trên NaMi vì chưa có
│             driver Linux chính hãng (xem KY-SO-PKCS11-RESEARCH.md).
│             Cách ký được NGAY: đăng ký 'ký số từ xa' với CA của bạn →
│             [nút] Mở hướng dẫn SmartCA/MySign". (blocked → chuyển hướng web)
│
└─ [Ghi nhận] mỗi lần mở cổng/ probe → ghi log cục bộ (không gửi đi) để
     nAssistant trả lời "máy này ký được kiểu gì".
```

**Nguyên tắc an toàn (giữ từ bản đang có):** chỉ `xdg-open` URL **allowlist**
(`_is_safe_external_url()`), **không** tự đăng nhập, **không** phát tán lại bộ
cài, probe PKCS#11 **không** nhập PIN.

### 4.3 Xử lý USB token trung thực (không giả vờ "sắp chạy")

- `probe_pkcs11` = `pkcs11-tool --list-slots`/`--list-objects` (chỉ đọc). Nếu dò
  thấy slot/đối tượng → **vẫn KHÔNG** tự nâng "works": báo `unknown`, mời người
  dùng thử ký một file **không quan trọng** trước.
- Nếu `CKR_TOKEN_NOT_RECOGNIZED`/không thấy slot → `blocked`, nói rõ nguyên nhân
  (token VN format minidriver `mscp`, không PKCS#15; chưa có middleware Linux
  chính hãng — 3 CA đã khảo sát, độ tin cậy trung bình).
- **MacSigner** (cộng đồng, có build Linux) = `unverified`, **không** khuyến
  nghị cho nghiệp vụ thật, **không** bó ISO alpha (cần ADR nguồn-gói). Chỉ ghi
  là "hướng người dùng tự tìm hiểu, rủi ro tự chịu".

### 4.4 Ký trong HTKK? — Không. Ranh giới rõ ràng

HTKK **tự nó không ký**. Lập/xuất XML offline (capsule, §2.2a) → **ký + nộp trên
`thuedientu.gdt.gov.vn`** (web) bằng ký-số-từ-xa (§4.2). nRun sau khi chạy HTKK
xong nên hiện 1 nút: **"Ký & nộp tờ khai → mở Cổng Thuế điện tử"** (gọi nServices
đúng cổng) — nối liền hai mảnh thành trải nghiệm 1 mạch.

---

## 5. PHẦN C — "Compat Verdict DB" máy-đọc-được (hợp nhất 3 từ vựng)

### 5.1 Vấn đề: hôm nay có BA từ vựng trạng thái song song

| Từ vựng | Giá trị | Ai dùng |
| --- | --- | --- |
| **support-label** (6) | `works-native`/`wine-good`/`wine-partial`/`wine-broken`/`web-route`/`blocked` | `WINE-COMPAT-MATRIX.md` §1.1 (tài liệu) |
| **route** (7) | `native`/`web`/`dotnet-native`/`mono`/`wine`/`wine+dotnet-framework`/`blocked` | COMPAT-ROUTING + compat-assessor |
| **verdict** (3) | `ready`/`partial`/`blocked` | COMPAT-ROUTING §4 (luật verdict) |
| **realistic_status** (4) | `works-web`/`works-native`/`wine-candidate`/`blocked` | nServices `services_vn.json` + `catalog.py` (ép về `blocked` nếu lạ) |

→ Nguy cơ ba mặt tiền **nói lệch nhau** về cùng một app. Verdict DB giải quyết
bằng **một nguồn-sự-thật-duy-nhất** + bảng dẫn-xuất sang từng từ vựng mặt tiền.

### 5.2 Schema đề xuất — `catalog/compat/<app-id>.json` (một file / app)

Mở rộng **trực tiếp** từ hồ sơ `COMPAT-ROUTING.md` §3 (đã là chuẩn), thêm các
trường dẫn-xuất cho mặt tiền. **Mọi trường trạng thái phải suy ra được, không
nhập tay mâu thuẫn.**

```jsonc
{
  "schema_version": "1.0",
  "app": "HTKK",
  "app_id": "htkk",                       // khớp capsule app-id + app-presets
  "aliases": ["ho tro ke khai", "thue"],  // để nAssistant/nServices tìm (có/không dấu)
  "category": "thue",                     // thue|bhxh|ketoan|hoadon|kyso|vanphong|khac
  "version": "5.6.x",                     // verdict GẮN với version này
  "hash_sha256": null,                    // null tới khi chốt bản cài
  "input_kind": "exe",                    // exe|msi|web|native
  "dotnet_world": "dotnet-framework",     // none|dotnet-framework|dotnet-core
  "route": "mono",                        // 7-route (route_source dưới)
  "route_source": "tester-manual",        // assessor-heuristic|tester-manual
  "recipe_ref": "app-presets/htkk.json",  // recipe dùng (nếu có)
  "scope_covered": "lap-xuat-xml-offline",// phần workflow preset PHỦ (trung thực)
  "scope_excluded": ["ky-so", "nop-to-khai"], // phần KHÔNG phủ → chỉ sang web §4
  "workflow_tested": [
    { "task": "nhap + xuat XML to khai mau (du lieu GIA)", "result": "not-tested", "evidence_id": null }
  ],
  "device_needs": [],                     // {type:"usb-token|printer", model, status}
  "verdict": "partial",                   // ready|partial|blocked — THEO §5.4
  "verified_on_host": "NO",               // NO|QEMU-only|real-hardware
  "qa_independent": "NO",
  "blockers": ["ky+nop xay ra tren web eTax, khong thuoc Wine"],
  "support_label": "wine-partial",        // DẪN-XUẤT (§5.3) — không nhập tay lệch
  "realistic_status": "wine-candidate",   // DẪN-XUẤT cho nServices (§5.3)
  "last_updated": "2026-12-17",
  "sources": ["docs/wine/WINE-COMPAT-MATRIX.md#htkk", "web:gdt.gov.vn"],
  "notes_vi": "Chi phu lap/xuat XML offline; ky+nop → ky so tu xa §4."
}
```

**Index cuộn tất cả:** `catalog/compat/index.json` = mảng `{app_id, app,
category, verdict, support_label, realistic_status, route, verified_on_host}` —
để nRun/nServices/nAssistant nạp nhanh một file, không đọc 100 file.

### 5.3 Bảng DẪN-XUẤT (một chiều, máy làm được, chống nói lệch)

`verdict` + `route` → `support_label` → `realistic_status`:

| route | verdict | → support_label | → realistic_status (nServices) |
| --- | --- | --- | --- |
| `native` | (n/a) | `works-native` | `works-native` |
| `web` | (n/a) | `web-route` | `works-web` |
| `mono`/`wine`/`wine+dotnet-framework` | `partial` | `wine-partial` | `wine-candidate` |
| `mono`/`wine`/`wine+dotnet-framework` | `ready` | `wine-good` | `wine-candidate` |
| `mono`/`wine`/`wine+dotnet-framework` | `blocked` | `wine-broken` | `blocked` |
| `dotnet-native` | `partial`/`ready` | `works-native` | `works-native` |
| `blocked` | `blocked` | `blocked` | `blocked` |

> `realistic_status` chỉ có 4 giá trị (catalog.py ép `blocked` nếu lạ) → bảng
> trên **không bao giờ** sinh giá trị ngoài enum. `wine-good`/`wine-partial` đều
> gom về `wine-candidate` ở nServices (nServices không phân biệt mức Wine — đúng
> vai trò "gợi ý thử", không phải verdict).

### 5.4 Quy tắc verdict (nhắc lại, BẮT BUỘC — COMPAT-ROUTING §4)

- `ready` **chỉ khi** đủ CẢ: (a) `verified_on_host=real-hardware`; (b) mọi
  `workflow_tested` bắt buộc `result=ok` + evidence; (c) mọi `device_needs`
  `status=ok`; (d) `qa_independent` có người/AI độc lập ký.
- Thiếu bằng chứng → **mặc định tụt** `partial`/`blocked`, không bao giờ tự lên
  `ready`. → **Hôm nay mọi app_id trong DB = `partial` hoặc `blocked`.**

### 5.5 Ba mặt tiền surface verdict DB thế nào

- **nRun**: trước khi `create`, đọc `catalog/compat/index.json` theo `app_id`
  (slug tên người dùng gõ). Nếu có entry → hiện **nhãn + caveat + recipe gợi ý**
  ("HTKK: nhiều khả năng lập được tờ khai, KHÔNG ký được ở đây — ký trên web").
  Nếu không có → gọi compat-assessor (như hiện tại) cho gợi ý tĩnh.
- **nServices**: thay vì `realistic_status` nhập tay trong `services_vn.json`,
  **đồng bộ** từ `index.json` (trường dẫn-xuất) → một nguồn sự thật. Dịch vụ web
  thuần (không app) vẫn giữ trong `services_vn.json`.
- **nAssistant**: khi người dùng hỏi "chạy được X không?", tra `index.json` +
  đọc `notes_vi`/`blockers` → trả lời trung thực + nút mở nRun/nServices đúng
  tuyến. (nAssistant đã có `app_catalog`/`task_catalog` — gắn thêm nguồn này.)

---

## 6. PHẦN D — CODE-NOW vs HOST-VERIFY (ranh giới trung thực)

### 6.1 CÓ THỂ làm bằng code NGAY (không cần máy build/USB/app thật)

| Hạng mục | Nội dung | Ghi chú |
| --- | --- | --- |
| **Recipe per-app** | Thêm app-presets mono-first trung thực: `fast-accounting.json`(khung), `dotnet-winforms-*` dựa template; giữ "xem-GUI" cho MISA **không** ship preset | Chỉ là JSON + `test_workflow`, `installer_sha256:null`, `verdict:untested` |
| **Verdict DB** | Tạo `catalog/compat/*.json` + `index.json` + bảng dẫn-xuất §5.3; mọi entry `verdict:partial/blocked`, `verified_on_host:NO` | Dữ liệu tĩnh, không chạy gì |
| **1-click ký số** | Hoàn thiện "Trung tâm Ký số" nServices: 1 câu hỏi → mở đúng cổng; màn "cách ký" SmartCA/MySign; nút "Ký & nộp" sau HTKK trong nRun | nServices đã có `open_web`/`open_app`/`probe_pkcs11` — chỉ thêm UX + wiring |
| **Đồng bộ từ vựng** | nServices đọc `realistic_status` dẫn-xuất từ `index.json` thay vì nhập tay | Chống nói-lệch |
| **nAssistant tra DB** | Gắn `index.json` vào engine để trả lời "app X?" | |
| **Tài liệu người dùng** | `CHAY-PHAN-MEM-WINDOWS.md` + hướng dẫn ký số 1-click (tiếng Việt, ảnh bước) | |
| **compat-assessor** | Đã đủ; có thể bổ sung tra `index.json` trước khi đoán tĩnh | |

### 6.2 BẮT BUỘC cần build-host + app/USB thật mới xác minh (verified_on_host: NO cho tới khi đó)

| Hạng mục | Cần gì | Vì sao chưa làm được từ đây |
| --- | --- | --- |
| HTKK lập/xuất XML qua Mono/Wine | Bộ cài HTKK thật + máy có wine/mono | Chưa chạy; XML phải đối chiếu bản Windows |
| MISA SME GUI mở tới đâu | Bộ cài MISA + dữ liệu GIẢ | Xác nhận rào SQL Server xuất hiện ở đâu |
| Wine-Mono tự nạp offline (hook 0661) | Build host có mạng + boot ISO | Xác nhận `appwiz.cpl` grep ra version + .msi nạp vào prefix |
| `wine32:i386` (hook 0409) hết `c0000135` | Build host Debian 13 trixie + mirror i386 | Xác nhận `dpkg -l` thấy wine32/libwine + `wineboot` dựng `syswow64` |
| Ký số từ xa thật | Tài khoản CA + app điện thoại người dùng | Ký một file thật, đối chiếu chữ ký hợp lệ |
| USB token probe | Token VN thật cắm vào máy Linux | `pkcs11-tool --list-slots` ra gì (chưa ai làm) |
| In hoá đơn/khổ nhiệt qua Wine | Máy in thật | "Mở hộp thoại In" ≠ "in ra tờ đúng" |
| Nâng bất kỳ verdict → `ready` | real-hardware + workflow thật + qa_independent | Luật §5.4 |

---

## 7. PHẦN E — Kế hoạch theo pha

| Pha | Mục tiêu | Hạng mục (code-now trừ khi ghi khác) | Điều kiện "xong" |
| --- | --- | --- | --- |
| **P0 — Verdict DB nền** | Một nguồn sự thật | `catalog/compat/` schema §5.2 + `index.json` + ~12 entry (các app §2.1), bảng dẫn-xuất §5.3 | DB validate; mọi entry `partial`/`blocked` + `verified_on_host:NO` |
| **P1 — Ký số 1-click (ưu tiên CAO nhất)** | Kế toán ký được NGAY qua web | Hoàn thiện "Trung tâm Ký số" nServices (§4.2); nút "Ký & nộp" nối HTKK→eTax; màn hướng dẫn SmartCA/MySign | Từ nServices, ≤2 click tới đúng cổng ký; USB-token báo `blocked` + chuyển hướng web |
| **P2 — Recipe per-app + nRun đọc DB** | "Bấm là chạy" có hướng dẫn | Thêm app-presets mono-first; nRun đọc `index.json` hiện nhãn+caveat+recipe trước khi cài | nRun gợi ý đúng recipe + caveat cho ≥6 app ưu tiên |
| **P3 — nAssistant + tài liệu** | Trả lời trung thực "app X?" | nAssistant tra DB; tài liệu người dùng (ký số, chạy app) tiếng Việt có ảnh | Hỏi "HTKK/MISA/ký số" → trả lời đúng + nút mở đúng tuyến |
| **P4 — HOST-VERIFY (cần máy thật)** | Nâng verdict có bằng chứng | Theo §6.2: chạy HTKK/MISA/Mono/Wine-Mono thật; probe token; ký thật; QA độc lập ký | Từng app lên `partial→ready` theo §5.4 với evidence_id |

**Thứ tự ưu tiên:** P1 (ký số) trước P2 (chạy app) — vì không ký được thì chạy
được HTKK cũng vô nghĩa với kế toán; và P1 **hầu như không có rào kỹ thuật** (web
+ Firefox sẵn có), cho "chiến thắng nhanh" giữ chân người dùng. P4 chạy song song
ngay khi có build-host.

---

## 8. Rủi ro & nguyên tắc không-bịa

- **KHÔNG** map "GUI mở"/"cài xong"/"mã 0"/"probe thấy slot" thành `ready`/"works".
- **KHÔNG** ship preset cho app mà rào là **kiến trúc** (MISA SME SQL Server,
  iTaxViewer WebView2, công cụ ký USB token) — ship preset ngụ ý sai "chỉ thiếu
  winetricks verb".
- **KHÔNG** bó MacSigner / bản Zalo cộng đồng vào ISO (cần ADR nguồn-gói).
- **KHÔNG** tự đăng nhập hộ / lưu khoá / phát tán lại bộ cài (nServices đã giữ).
- Ký-số-từ-xa là **quyết định hợp đồng** của người dùng với CA (đăng ký dịch vụ)
  — NaMi chỉ mở đúng cổng + hướng dẫn, không hứa thay CA.
- Mọi dòng "chạy được" = `verified_on_host: NO` cho tới khi có §6.2 + QA độc lập.

---

## 9. Nguồn (truy cập 17/12/2026 trừ khi ghi khác)

**Trong repo:**
- `docs/wine/WINE-COMPAT-MATRIX.md` (§1.1 vocab, §2 kế toán/thuế, §3.3 category,
  §3.4 .NET, §3.5 prep-recipe), `docs/wine/KY-SO-PKCS11-RESEARCH.md` (per-vendor
  + ký-số-từ-xa, khảo sát 11/11/2026), `docs/wine/DOTNET-CORE-WINE.md`.
- `docs/specs/COMPAT-ROUTING.md` (7 tuyến + schema §3 + verdict §4),
  `docs/specs/WINE-CAPSULE.md` §5 (schema recipe), `docs/adr/ADR-0015-*`.
- `.../usr/local/bin/{namios-wine-capsule,namios-windows-app,namios-compat-assessor}`.
- `.../hooks/normal/{0409-wine-i386-multiarch,0661-wine-mono-bundle}.hook.chroot`.
- `.../opt/namios/namios_dichvu-src/{ui.py,envcheck.py,catalog.py,services_vn.json}`
  (nServices "Trung tâm Ký số"), `.../namios_assistant-src/` (nAssistant).
- `.../etc/skel/.config/namios-wine/app-presets/htkk.json`,
  `docs/wine/recipes/{dotnet-app,generic-installer,directx-game-dxvk}-template.json`.
- `catalog/services/*.json` (12 entry khảo sát dịch vụ VN).

**Web (xác nhận late-2026):**
- VNPT SmartCA — ký PDF/Word/Excel qua trình duyệt, HSM Cloud EAL4+, duyệt bằng
  app điện thoại, "không cần thiết bị chuyên dụng": https://smartca.vnpt.vn/
- Viettel MySign — ký từ xa, không cần USB Token/SIM CA, khoá trên HSM Viettel-CA:
  https://viettelca.vn/chu-ky-so-tu-xa-mysign-viettel ; https://mysignviettel.vn/
- HTKK — Windows-only, yêu cầu .NET Framework (nguồn nêu 3.5 hoặc 4.5+), bản hiện
  hành ~5.5–5.6.x; trang gốc Tổng cục Thuế gdt.gov.vn/.../hotrokekhai.
- MISA SME — bộ cài tự cài Microsoft SQL Server Express (2019/2022), instance
  `MISASME*`, mở TCP 1433/UDP 1434; Windows 10/11/Server: helpsme.misa.vn.
- Wine-Mono — WPF tiến bộ nhưng .NET Framework 4.x WPF vẫn hạn chế (10.3 Line/Page
  Services; 11.1 RTL text; 11.2 SpellCheck stub): gitlab.winehq.org/mono/wine-mono,
  github.com/wine-mono/wine-mono (issue #223).
- Foxit — bản native Linux cũ (~2.4.5, 2022, distro cũ) → dùng Okular/Firefox.
- Zalo — không có bản Linux chính thức (chỉ Windows/macOS/Web); tuyến chính thức
  trên Linux = Zalo Web `chat.zalo.me`; bản cộng đồng `unverified`.
```
