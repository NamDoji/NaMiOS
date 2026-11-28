# NaMi — Kế hoạch & Chiến lược Sprint (28–29/11/2026)

> Cuong #19443: "Cứ nâng cấp… hết ngày mai thì chúng ta build. Làm việc một
> cách khoa học, phải có kế hoạch, chiến lược rõ ràng."
> **Mốc BUILD: cuối ngày 29/11/2026** (ISO `iso-20261129`). Trước đó là 2 ngày
> các team nâng cấp theo đúng vùng phụ trách, lead review + commit từng mẻ.

## 1. Mục tiêu bản build 29/11
Một ISO alpha "dày" cho pilot: **đẹp hơn · quen tay Windows hơn · nhiều tiện ích
hơn · đậm chất Việt–miễn phí hơn** so với `iso-20261128`. Mọi thay đổi phải
code-verified (test xanh) + trung thực (`verified_on_host: NO` tới khi boot thật).

## 2. Nguyên tắc làm việc KHOA HỌC (bắt buộc với mọi team)
1. **Vùng file riêng (disjoint)** cho mỗi team → không giẫm nhau, merge sạch.
2. Mỗi thay đổi **additive · reversible · fail-safe**; không ghi đè cả file.
3. **Không gán mù**: lệnh/nút/kcm/kwin id nào chưa chắc → đối chiếu nguồn KDE;
   không chắc thì ĐỂ-DOC chờ xác minh trên host, KHÔNG tạo nút chết.
4. **Không bịa** URL/tên gói; nguồn phải apt/flatpak/.deb chính chủ.
5. Mỗi code có kiểm thử PASS **trước** commit (py_compile · json.load · unit · sh -n).
6. **Lead review từng mẻ** rồi mới commit + push; không team nào tự commit/build.
7. Không đụng firewall/partition theo kiểu mặc-định-mù; thay đổi nhạy cảm phải
   qua nút có xác nhận hoặc chờ test VM.

## 3. Cơ cấu 8 team + vùng phụ trách (chủ đề cố định)
| Team | Chủ đề | Vùng file |
|---|---|---|
| T1 UI/UX (Đẹp) | Start menu Win11, đồng bộ design-token, polish | appletsrc/kwinrc/plasma theme |
| T2 Hành vi Windows | Snap Layouts, Focus/DND, notification center, Win+V pin | kwinrc/kglobalshortcutsrc |
| T3 Trợ lý (nAssistant) | +việc click-được, +app, OneDrive→Nextcloud honest | namios_assistant-src/data |
| T4 Office/Văn phòng | round-trip Office, mẫu .docx/.xlsx, phông Việt | libreoffice hook/mimeapps |
| T5 Chất Việt+miễn phí | dịch tiếng Việt toàn hệ, lịch âm sâu, Cam kết→website | namios_i18n/namios_lich-src/web |
| T6 Wine/Dev | nút mở-cổng KDE Connect, dev toolkit, ma trận Wine | wine scripts/docs |
| T7 An toàn/Cập nhật | nSecurity 1-chạm cho KDE Connect firewall, polish nClean | namios_antoan-src/namios_dondep-src |
| T8 Trình cài/QA | chia-ổ (chờ VM), build-gate + pre-build QA | calamares/CI |

## 4. Lịch trình (sprint 2 ngày)
### Hôm nay 28/11 — Sprint 1 (ĐÃ XONG, đã push, HEAD 7e1018f)
- ✅ KDE Connect (Phone Link) · Cam kết vào màn Chào mừng · Night light · Win+.
  emoji · "Mở Terminal tại đây" · app Dọn dẹp (nClean) · Trợ lý +2 việc.
### Hôm nay 28/11 (tối) — Sprint 1b (đang chạy)
- T7: nSecurity "Cho phép Kết nối điện thoại" (mở cổng 1714–1764 có xác nhận).
- T5: lịch âm sâu hơn (giờ hoàng đạo / ngày tốt–xấu / thêm tiết–lễ).
- T3: OneDrive/Cloud → gợi Nextcloud (trung thực "bản thay thế").
### Mai 29/11 (sáng→chiều) — Sprint 2
- T1/T2: Start menu Win11 polish · Snap Layouts · Focus/DND (đối chiếu nguồn,
  không gán mù) · notification center.
- T5: hoàn thiện lớp dịch tiếng Việt (mở rộng phủ app) · trang Cam kết website.
- T8: chạy pre-build QA (tổng rà test + junk).
### Mai 29/11 (cuối ngày) — FREEZE → BUILD
- Build-gate (mục 5) PASS → dựng **ISO `iso-20261129`** → gửi link + checklist
  boot-test cho Cuong.

## 5. BUILD-GATE (điều kiện mới được build — T8 gác cổng)
- [ ] Tất cả test suite PASS (assistant · nClean · welcome/i18n · lịch · an toàn).
- [ ] `git` junk-check sạch (loại boot-evidence/isoshoot/icons/out/.part/__pycache__).
- [ ] Changelog "vào bản này" đầy đủ, mỗi mục ghi verified_on_host + cần-boot-test.
- [ ] Không có thay đổi firewall/partition kiểu mặc-định-mù.
- [ ] `git pull --rebase` + build từ `main` sạch.

## 6. Sổ rủi ro
| Rủi ro | Giảm thiểu |
|---|---|
| Config blind (shortcut/kwin sai id) → nút chết | chỉ gán khi đối chiếu nguồn KDE; else để-doc |
| Firewall KDE Connect mở cổng | qua nút xác nhận ở nSecurity, KHÔNG mở mặc định |
| Build chưa boot-test | alpha honest; boot-test máy thật là cổng cuối |
| Nhiều team giẫm file | phân vùng file disjoint (mục 3) |
| Dịch máy sai nghĩa | ưu tiên chuỗi đã có; rà tay chuỗi mới |

## 7. Việc còn mở (chưa đưa vào build 29/11 — honest)
- Chia-ổ C/D/E (DATA-CRITICAL, chờ test VM máy có Windows thật).
- Win+V pin GROUP (Meta+V chạy sẵn; chỉ pin khi xác minh host).
- Wine .NET: wine-mono trên trixie cần build-host xác minh; app thật để test.
- Round-trip Office + hiệu năng + render UI: chốt sau boot-test pilot.
