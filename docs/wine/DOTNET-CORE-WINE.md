# NaMiOS — .NET Core / .NET 5–8 trên NaMiOS (tuyến trung thực cho ILSpy-class)

> **Trạng thái:** `verified_on_host: NO`. Mọi điều dưới đây là **thiết kế + kỳ
> vọng dựa trên bản chất .NET + hành vi Wine/winetricks công khai**, CHƯA chạy
> thật trên build host / máy thật có qa_independent. "Cài được runtime" **KHÔNG**
> chứng minh app chạy đúng (ADR-0015 "quy tắc vàng": cài/mở ≠ dùng được).

## 0. Vì sao có file này

Boot-test host ghi nhận **ILSpy** (trình dịch ngược .NET) KHÔNG chạy, log:
*"You must install .NET to run this application"*, *"App host version 6.0.24"*,
kiến trúc x64. Đây là app **.NET Core / .NET 5–8**, **KHÁC hẳn** .NET Framework
cổ điển (HTKK/KeePass). Nhầm lẫn nguy hiểm nhất ở đây là tưởng `prepare-dotnet
--mono` (Wine-Mono) sẽ cứu được — **KHÔNG**.

**Sự thật cốt lõi, không nói khác:**

- **Wine-Mono CHỈ thay thế .NET Framework** (WinForms/console kiểu cũ). Nó
  **KHÔNG** cung cấp .NET Core / .NET 5–8. Với app .NET Core, Wine-Mono vô dụng.
- Vì vậy NaMiOS **không** đi đường Mono cho app .NET Core, và **không** bịa rằng
  "Mono chạy được Core".

## 1. Hai tuyến trung thực (và thứ tự ưu tiên)

Theo thứ-tự-rẻ-trước của ADR-0015 (`native → web → … → wine`):

### TUYẾN A (ƯU TIÊN) — chạy `dotnet` NATIVE trên Linux, KHÔNG qua Wine

.NET Core / .NET 5–8 vốn **đa nền tảng** — Microsoft phát hành .NET cho Linux
chính thức. Nếu app **không** gọi API chỉ-có-trên-Windows (WPF, WinForms, Win32
P/Invoke, COM Windows), tuyến đúng là chạy thẳng bằng `dotnet` trên Linux:

```
dotnet <ứng-dụng>.dll          # app framework-dependent
./<ứng-dụng>                   # app self-contained đã publish cho Linux
```

- Ổn định hơn Wine rất nhiều cho .NET đa nền tảng; **không** cần prefix, không
  cần winetricks, không tải runtime Windows.
- NaMiOS **không bó sẵn** .NET SDK/Runtime cho Linux (giữ ISO gọn). Admin cài
  theo nhu cầu (gói `dotnet-sdk` / `dotnet-runtime` của Microsoft hoặc Debian).
- **Giới hạn thật:** ILSpy cụ thể là app **WPF** (giao diện Windows) → **không**
  chạy bằng `dotnet` Linux. Với app loại đó, xem TUYẾN B (hoặc dùng công cụ
  thay thế native, ví dụ `ilspycmd`/`monodis`/`ikdasm` cho nhu cầu dịch ngược
  dòng lệnh — tự đánh giá, chưa kiểm chứng).

### TUYẾN B (opt-in, nặng) — cài .NET Runtime cho WINDOWS vào prefix

Chỉ khi **BUỘC** chạy đúng file `.exe` .NET Core/5–8 **của Windows** trong prefix
(ví dụ app có giao diện WPF/WinForms không có bản Linux):

- Cần cài **.NET Desktop Runtime (Windows) của Microsoft** vào prefix — **KHÔNG
  phải Mono**. WinForms/WPF cần bản *Desktop* Runtime.
- NaMiOS **KHÔNG bó sẵn** bản này trong ISO và **KHÔNG tự tải**. Chỉ cài khi
  người dùng gọi **tường minh**:

```
namios-wine-capsule prepare-dotnet-core <app-id> --prefix-runtime <verb>
```

  Lúc đó `winetricks` **tải payload từ máy chủ Microsoft** (cần Internet),
  theo-app, nặng, có thể thất bại một phần. Đây là **opt-in có chủ đích**, không
  phải mặc định.

## 2. Lệnh `namios-wine-capsule prepare-dotnet-core`

```
namios-wine-capsule prepare-dotnet-core <app-id> [--prefix-runtime <verb>] [--list-runtimes]
```

- **Không cờ:** CHỈ in sự thật + hướng dẫn (TUYẾN A ưu tiên; báo máy có `dotnet`
  native hay chưa). **Không cài gì.**
- `--list-runtimes`: liệt kê allowlist verb .NET Core cài được qua TUYẾN B.
- `--prefix-runtime <verb>`: cài `<verb>` (TUYẾN B) vào riêng prefix `<app-id>`
  qua winetricks. `<verb>` phải nằm trong allowlist (chống verb tuỳ ý).

**Allowlist verb .NET Core (TUYẾN B)** — các verb .NET Core/5–8 trong winetricks:

| Verb | Dùng cho |
| --- | --- |
| `dotnetdesktop6` / `dotnetdesktop7` / `dotnetdesktop8` | app .NET 6/7/8 **CÓ GIAO DIỆN Windows** (WinForms/WPF) — gồm Desktop Runtime |
| `dotnet6` / `dotnet7` / `dotnet8` | runtime nền .NET 6/7/8 (console/ASP.NET), nhẹ hơn desktop |
| `dotnetcore2` / `dotnetcore3` / `dotnetcoredesktop3` | .NET Core 2.x/3.x (app cũ hơn) |

> "Có trong allowlist" **KHÔNG** nghĩa winetricks chắc chắn có verb đó trên bản
> hiện tại, **càng KHÔNG** nghĩa app sẽ chạy đúng. Allowlist chỉ chặn verb tuỳ
> ý; winetricks vẫn có thể từ chối verb lạ và công cụ báo trung thực (mã khác 0).

## 3. Phân biệt nhanh: app của tôi là Core hay Framework?

| Dấu hiệu | Loại | Tuyến |
| --- | --- | --- |
| Có `*.runtimeconfig.json` / `*.deps.json` cạnh `.exe`; log "App host version X.Y" hoặc "You must install .NET to run this application" | **.NET Core / 5–8** | file này (A trước, B nếu buộc) |
| Khai `supportedRuntime v4.0 / v2.0.50727` trong `.exe.config`; cài vào `C:\Windows\Microsoft.NET\Framework` | **.NET Framework** | `prepare-dotnet` (Mono-first) — xem WINE-COMPAT-MATRIX §3.4 |

## 4. Những gì KHÔNG claim

- **Không** tuyên bố ILSpy (hay app .NET Core bất kỳ) chạy được trên Wine.
- **Không** auto-download runtime .NET Core nào vào ISO; TUYẾN B chỉ chạy khi
  người dùng gọi `--prefix-runtime` tường minh.
- **Không** dùng Wine-Mono cho .NET Core (Mono không hỗ trợ Core).
- Mã khác 0 của winetricks **không** được coi là thành công; mã 0 cũng **không**
  tự chứng minh app chạy đúng (phải chạy công việc thật, có qa_independent).

## 5. Cần build-host / máy thật để xác minh

- (a) TUYẾN A: trên máy có `dotnet` Linux, chạy thử một app .NET đa nền tảng
  thật bằng `dotnet <app>.dll` — xác nhận chạy đúng công việc thật.
- (b) TUYẾN B: xác nhận `winetricks` trên trixie CÓ các verb `dotnetdesktop8`/
  `dotnet8`/… và cài được vào prefix; rồi chạy một app WPF/WinForms .NET Core
  thật xem có render + làm đúng việc không (dự kiến khó — kém trưởng thành).
- (c) Xác nhận lệnh `prepare-dotnet-core` không cài gì khi không có cờ, và từ
  chối verb ngoài allowlist.
