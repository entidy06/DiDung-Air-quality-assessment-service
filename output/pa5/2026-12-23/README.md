# Nhóm 10 · PA5 DiDung · 23/12/2026

**Bản tổng hợp để duyệt. Chưa nộp Moodle.** W10 ghi hạn 23/12/2026, Hiếu phụ trách [DID-122](https://ntdat2428.atlassian.net/browse/DID-122). Chưa xác minh giờ đóng, tên file, dung lượng và danh sách tệp đính kèm trên Moodle. Cách đóng `10.zip` dựa trên gói PA4 của nhóm.

## Gói nháp `10.zip`

- [10-PA5.pdf](10/10-PA5.pdf) — 25 trang, xuất nguyên trạng từ [Google Docs của nhóm](https://docs.google.com/document/d/1s3f8w0kwpWyAgqMwN6V7FojXWpLVFCXLqXEu658bB-8/edit?tab=t.0). §1 đóng góp, §2 hiện thực, §3 kiểm thử, §4 triển khai và video, §5 tổng kết, §6 thuyết trình, §7 nhật ký AI.
- [src.zip](10/src.zip) — mã ứng viên [ccc1446](https://github.com/entidy06/DiDung-Air-quality-assessment-service/tree/ccc1446) theo §2.1 và §4.2. Gồm ứng dụng, kiểm thử, cấu hình và lockfile, migration, script, mã nghiên cứu ngập, dữ liệu mô hình trong `docs/reports`, README và `.env.example`. Loại `.env.local`, thư mục cài đặt, bản build, tài liệu quản lý và gói nộp cũ. Đã kiểm tra cấu trúc và tính toàn vẹn ZIP; chưa build lại từ bản giải nén.

## File đối chiếu, để ngoài gói nháp

- [10-PA5.docx](doi-chieu/10-PA5.docx) — bản sửa ngoại tuyến. Ưu tiên chỉnh trên Google Docs chung rồi xuất lại PDF.
- [src-main-d688c2f.zip](doi-chieu/src-main-d688c2f.zip) — [main ngày 23/12](https://github.com/entidy06/DiDung-Air-quality-assessment-service/tree/d688c2f), có thay đổi sau mốc QA. Nếu chọn bản này, đổi SHA trong báo cáo, kiểm tra lại các luồng bị ảnh hưởng và thay `src.zip` trước khi nén. Không gán kết quả cũ cho bản mới.
- [QA-Hao-21-12.zip](doi-chieu/QA-Hao-21-12.zip) — trích [nhánh QA của Hào](https://github.com/entidy06/DiDung-Air-quality-assessment-service/tree/3e6dcc7/docs/test/pa5): sổ 34 ca, kết luận, ghi chú trình bày, đóng góp và AI log của Hào, ảnh và coverage. Tra các log, trace và bằng chứng Cloud còn lại tại liên kết gốc. Ghi chú trình bày chỉ là dàn ý.

## Cần chốt trước khi nộp

- [ ] **Hiếu:** xác nhận yêu cầu Moodle, phiên bản giao, URL, tag/release, hướng dẫn và quyền giảng viên. Ngày 23/12, kiểm tra khách thấy `/auth` trả 200, `/app` chuyển tới `/auth?next=/app` trả 200. Soát lại phần mở đầu, D4 tại §3.3 và §4.1 đang ghi 404 theo lần kiểm tra cũ. Chưa xác minh SHA triển khai hoặc luồng sau đăng nhập.
- [ ] **Đạt:** thêm URL video ≤10 phút trình diễn các chức năng Must vào §4.3, kiểm tra quyền xem ngoài nhóm. Bản hiện tại chỉ có [kịch bản](../../../docs/specs/2026-12-13-pa5/10-quay-video.md). Chuẩn bị demo và bản dự phòng.
- [ ] **Hào:** gửi slide tiếng Anh PPTX và PDF dự phòng. [Ghi chú ngày 21/12](https://github.com/entidy06/DiDung-Air-quality-assessment-service/blob/3e6dcc7/docs/test/pa5/trinh-bay.md) ghi bản nháp 16 slide đang riêng tư. Xác nhận có phải nộp slide riêng hôm nay hay dùng cho buổi trình bày.
- [ ] **Tiến, Hào, Hiếu:** cập nhật TC-Q-02 với 5 người dùng, xác nhận kết luận QA. Báo cáo đang ghi HOLD, 32/33 Must đã chạy qua nhiều phiên bản, còn 1 chưa chạy. Chưa có căn cứ đổi thành PASS cho bản cuối.
- [ ] **Cả nhóm:** xác nhận đóng góp thực tế (25% mỗi người đang là kế hoạch), nhật ký AI, chỉnh bìa còn lời hướng dẫn mẫu, cập nhật mục lục và rà các liên kết. Hiếu xuất lại PDF, thay file trong ZIP và lưu biên nhận sau nộp.

[Checklist nhóm](../../../docs/specs/2026-12-13-pa5/15-kiem-tra-nop-bai.md) · [W10](../../../docs/management/weekly/W10-status.docx) quy định báo cáo tuần W2–W10 lưu trong repo, không nộp Moodle riêng.
