# Cam kết NaMi — Hệ điều hành của người Việt

> Hướng "Chất Việt + miễn phí" (Cuong #19424). Đây là **nguồn nội dung chuẩn**
> cho cam kết; sẽ gắn vào màn Chào mừng (namios_welcome) + website ở đợt build
> tới. Mỗi dòng cam kết dưới đây đều phải **đúng sự thật, có thể kiểm chứng** —
> KHÔNG viết khẩu hiệu không làm được.

## 5 cam kết

1. **Miễn phí trọn đời.** NaMi không thu phí bản quyền, không bản "Pro" trả tiền,
   không khoá tính năng sau dùng thử. Tải về, cài, dùng — cho cá nhân, gia đình,
   trường học, doanh nghiệp.
2. **Không quảng cáo.** Không chèn quảng cáo vào desktop, menu Start, trình duyệt
   hay ứng dụng mặc định. (Trình duyệt mặc định Firefox đã **tắt** ô tin tài trợ —
   xem `etc/firefox-esr/policies/policies.json`.)
3. **Không thu thập — không bán dữ liệu.** NaMi không gắn máy chủ theo dõi người
   dùng. Telemetry/thu-thập-dữ-liệu của trình duyệt mặc định đã **tắt**; cập nhật
   lấy từ kho Debian/NaMi, không kèm hồ sơ hành vi.
4. **Tiếng Việt là mặc định.** Giao diện, giờ Việt Nam, gõ tiếng Việt, lịch âm,
   Cổng Dịch vụ công — ưu tiên người Việt ngay từ lần mở máy đầu tiên.
5. **Mã nguồn mở, cộng đồng cùng làm.** Nền Debian + KDE (tự do); mã NaMi công
   khai tại `github.com/NamDoji/NaMiOS`. Ai cũng xem được bên trong máy mình chạy
   gì — minh bạch, không hộp đen.

## Trung thực (bản alpha)

NaMi đang ở giai đoạn **alpha / dùng thử**: còn lỗi, còn thiếu, một số phần mềm
Windows chạy qua Wine **tuỳ app**. Cam kết ở trên là về **giá trị & quyền của
người dùng** (miễn phí, riêng tư, mở) — không phải lời hứa "hoàn hảo". Chúng tôi
ghi đúng cái chạy được và cái còn giới hạn.

## Trạng thái triển khai

- [x] Trình duyệt mặc định tắt telemetry + quảng cáo tài trợ + bật chống theo dõi
  (`etc/firefox-esr/policies/policies.json`) — `verified_on_host: NO`.
- [ ] Gắn 5 cam kết vào màn Chào mừng (namios_welcome) — đợt build tới.
- [ ] Trang "Cam kết" trên website NaMi.
- [ ] Rà soát toàn hệ: không còn thành phần nào gọi về máy chủ theo dõi mặc định.
