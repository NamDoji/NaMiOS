# Compat Verdict DB — ghi chú triển khai (LEVEL-UP 03 §5, P0)

> **Loại:** ghi chú kỹ thuật cho đội Wine/compat. **verified_on_host: NO** cho
> mọi dòng nói "chạy được" — chưa chạy app/USB thật trên máy NaMiOS nào.
> Ngày: 17/12/2026.

## Mục đích

Một **nguồn-sự-thật-duy-nhất máy-đọc-được** cho tương thích app Windows, để ba
mặt tiền — **nRun** (chạy app), **nServices** (Cổng Dịch vụ + Trung tâm Ký số),
**nAssistant** (hỏi-đáp) — không thể nói lệch nhau (§5.1 có 4 từ vựng trạng
thái song song). Cơ chế chống-lệch: hai nhãn mặt tiền (`support_label`,
`realistic_status`) **luôn DẪN-XUẤT** từ `(route, verdict)` qua một hàm thuần,
không mặt tiền nào được nhập tay lệch.

## Vị trí (lệch có chủ đích so với bản nháp §5.2)

- **Thực tế:** `catalog/compat/verdicts/<app-id>.json` + `catalog/compat/verdicts/index.json`.
- **Bản nháp §5.2 ghi:** `catalog/compat/<app-id>.json` (đặt THẲNG trong `catalog/compat/`).
- **Vì sao đặt vào thư mục con `verdicts/`:** `catalog/compat/` ĐÃ thuộc chủ
  khác — loader COMP-050 `src/namios_cli/compat_catalog_loader.py` và test
  `tests/unit/compat/test_schema.py`. CẢ HAI `glob("*.json")` **KHÔNG đệ quy**
  và **từ chối** mọi file không theo schema "workflow" (`workflow_id`/`routes`/
  `certification`) của chúng. Đặt file verdict thẳng vào `catalog/compat/` sẽ
  làm loader runtime raise `CompatCatalogLoadError` + làm `test_schema.py` fail
  — đó là owner NGOÀI phạm vi wave này (không được sửa). Thư mục con
  `verdicts/` nằm ngoài glob không-đệ-quy đó → an toàn tuyệt đối, vẫn trong
  phạm vi `catalog/compat/*`. Đã xác minh cả hai glob đều không-đệ-quy.

## Schema mỗi file `verdicts/<app-id>.json`

Mở rộng từ hồ sơ `COMPAT-ROUTING.md` §3. Trường gốc (nhập tay khi khảo sát):
`app_id`, `app`, `category` (`thue|bhxh|ketoan|hoadon|kyso|vanphong|khac`),
`version`, `input_kind` (`exe|msi|web|native`), `dotnet_world`
(`none|dotnet-framework|dotnet-core`), `route` (7 tuyến), `verdict`
(`ready|partial|blocked|n/a`), `verified_on_host` (`NO|QEMU-only|real-hardware`),
`qa_independent`, `scope_covered`, `scope_excluded[]`, `workflow_tested[]`
(`{task,result,evidence_id}`), `device_needs[]`, `blockers[]`, `recipe_ref`,
`sources[]`, `notes_vi`.
Trường **DẪN-XUẤT** (không nhập tay lệch): `support_label`, `realistic_status`.

`index.json` = object `{schema_version, generated_at, verified_on_host,
derivation_rule, apps:[ {app_id, app, category, route, verdict, support_label,
realistic_status, verified_on_host, qa_independent, blockers, notes_vi} ]}` —
để mặt tiền nạp nhanh MỘT file.

## Bảng dẫn-xuất một chiều (§5.3) — mã tại `namios_dichvu/verdict_db.py: derive()`

| route | verdict | → support_label | → realistic_status |
| --- | --- | --- | --- |
| `native` | `n/a` | `works-native` | `works-native` |
| `web` | `n/a` | `web-route` | `works-web` |
| `dotnet-native` | `partial`/`ready` | `works-native` | `works-native` |
| `mono`/`wine`/`wine+dotnet-framework` | `partial` | `wine-partial` | `wine-candidate` |
| `mono`/`wine`/`wine+dotnet-framework` | `ready` | `wine-good` | `wine-candidate` |
| `mono`/`wine`/`wine+dotnet-framework` | `blocked` | `wine-broken` | `blocked` |
| `blocked` | `blocked` | `blocked` | `blocked` |

Cặp ngoài bảng → `DerivationError` (không đoán nhãn "tốt"). `validate_entry()`
thực thi: enum hợp lệ + `support_label`/`realistic_status` KHỚP `derive()` +
quy tắc trung thực §5.4 (`ready` chỉ khi `verified_on_host=real-hardware` +
`qa_independent` thật → **hôm nay không entry nào `ready`**).

## Nội dung hiện có (13 app, tất cả `verified_on_host: NO`)

`htkk` (mono/partial → wine-candidate), `misa-sme` (wine+dotnet-framework/
blocked → blocked), `misa-amis` (web → works-web), `unikey`/`evkey`/
`foxit-reader`/`remote-desktop-native` (native → works-native), `zalo-pc`
(blocked), `fast-accounting` (wine+dotnet-framework/blocked → blocked),
`itaxviewer` (blocked), `etax` (web → works-web), `ultraviewer` (wine/partial →
wine-candidate), `win32-utility` (wine/partial → wine-candidate).

Ký số từ xa (SmartCA/MySign), ký `.p12`, USB-token PKCS#11 KHÔNG nằm trong DB
app-verdict này — chúng là **phương thức ký** (service), giữ trong
`services_vn.json` của nServices. Test `test_verdict_db.py` kiểm CHÉO: với app
có mặt ở cả DB lẫn `services_vn.json` (`htkk`, `misa-sme`, `misa-amis`, `etax`),
`realistic_status` phải trùng giá trị dẫn-xuất → chứng minh không nói-lệch.

## Chưa làm (còn phần, không giả vờ đã xong)

- **nServices/nRun/nAssistant đọc THẲNG `index.json`** thay realistic_status
  nhập tay (§5.5): đây là P2. Hiện `verdict_db.py` đã sẵn hàm
  `realistic_status_for(app_id)` để P2 nối vào; test đã chứng minh giá trị nhập
  tay hiện tại KHỚP DB (không mâu thuẫn), nhưng chưa thay đường dẫn đọc live.
- **Đóng gói `catalog/compat/verdicts/` vào ảnh** (hook) để runtime đọc được —
  P2 (đổi hook ngoài phạm vi wave này). Hiện `load_verdict_db` fail-safe về DB
  rỗng khi không thấy thư mục (trong ảnh), không crash.
- **Recipe per-app** (app-presets mono-first) — P2, chưa thêm ở wave này.

## Chạy test

```
PYTHONPATH="$(mktemp -d)" ... # hoặc chạy thẳng (file tự bootstrap gói)
python3 distro/live-build/config/includes.chroot/opt/namios/namios_dichvu-src/tests/test_verdict_db.py
```
