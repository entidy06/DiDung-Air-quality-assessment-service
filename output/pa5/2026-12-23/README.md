# DiDung · Nhóm 10 · PA5 · 23/12/2026

**[Gói nộp 10.zip](10.zip)** · [Video YouTube 06:59](https://youtu.be/aGbkBDe1i1k) · [Ứng dụng](https://didung-air-quality.vercel.app) · Chưa nộp Moodle.

## Hai tệp ở thư mục gốc của ZIP

- [10-PA5.pdf](10/10-PA5.pdf) — 18 trang tiếng Anh. Link video ở trang PDF 3 và 16. §4.3 có sáu mốc bấm được; §6 phân bổ 15 phút cho bốn thành viên.
- [src.zip](10/src.zip) — 443 tệp từ [6b7d006](https://github.com/entidy06/DiDung-Air-quality-assessment-service/tree/6b7d006): ứng dụng, kiểm thử, cấu hình, lockfile, migration, script, mã nghiên cứu ngập và `docs/reports`. Có `.env.example`; loại cấu hình riêng, thư mục cài đặt và bản build. Đã kiểm tra danh sách tệp, SHA nguồn và tính toàn vẹn cả hai ZIP. Chưa build lại từ bản giải nén.

SHA-256 của `10.zip`: `acb1ec896b5ab9e3b09c4a09916b276e18de9c59471b1759b773fe6d14667610`.

## Tài liệu ngoài ZIP

- [DOCX chỉnh sửa được](doi-chieu/10-PA5.docx) — cập nhật ngoại tuyến từ [Google Docs nhóm](https://docs.google.com/document/d/1s3f8w0kwpWyAgqMwN6V7FojXWpLVFCXLqXEu658bB-8/edit?tab=t.0). Hai ZIP cũ trong `doi-chieu/` chỉ dùng tra cứu.
- 16 slide tiếng Anh (bản thuyết trình chính): [PowerPoint EN](../slides/DiDung-PA5-Presentation-EN.pptx) · [PDF EN](../slides/DiDung-PA5-Presentation-EN.pdf) · [Speaker Notes & Q&A EN](../slides/presentation-guide-en.md) · [MP4 dự phòng](../video/DiDung-PA5-Nhom-10-Nhac-nen.mp4).
- Bản tiếng Việt (tham khảo): [PowerPoint VN](../slides/DiDung-PA5-Presentation-VN.pptx) · [PDF VN](../slides/DiDung-PA5-Presentation-VN.pdf) · [Lời dẫn VN](../slides/huong-dan-thuyet-trinh-product.md).
- [QA ngày 23/12](https://github.com/entidy06/DiDung-Air-quality-assessment-service/blob/457e512/docs/test/pa5/ket-luan-qa.md): BA, QA và PM duyệt GO cho `6b7d006`, chưa gắn Git tag. 33/33 Must đạt qua nhiều phiên bản. [CI](https://github.com/entidy06/DiDung-Air-quality-assessment-service/actions/runs/51344590089): Vitest 137/137; Chromium 36 đạt, 1 bỏ qua. [R7 local](https://github.com/entidy06/DiDung-Air-quality-assessment-service/tree/457e512/docs/test/pa5/evidence/6b7d006): PA4 API 17 đạt, 1 bỏ qua; PA4 Web 13/13.

## Xác nhận của nhóm

- **Hiếu:** kiểm tra quy định Moodle về tên, dung lượng và slide đính kèm; lưu biên nhận sau khi nộp. Cấu trúc ZIP theo PA4. Chưa xác minh SHA production, phiên sau đăng nhập và bàn giao tài khoản giảng viên.
- **Tiến:** xác nhận quy tắc D7 khi PM2.5 `null`. Cả tám lỗi đã sửa qua PR; D4 đã đóng trên bản live.
- **Cả nhóm:** xác nhận đóng góp thực tế và khai báo AI cá nhân. Mỗi người 25% là tỷ lệ phân công theo kế hoạch. [Checklist PA5](../../../docs/specs/2026-12-13-pa5/15-kiem-tra-nop-bai.md).
