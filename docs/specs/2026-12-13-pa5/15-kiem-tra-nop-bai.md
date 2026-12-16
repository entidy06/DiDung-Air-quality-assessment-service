# 15 · Kiểm tra trước release và trước khi nộp

[Mục lục](README.md) · [Phân công](00-jira.md) · [Mẫu PA5](https://docs.google.com/document/d/1s3f8w0kwpWyAgqMwN6V7FojXWpLVFCXLqXEu658bB-8/edit?tab=t.0)

**Hào Q4 kiểm tra chất lượng, Hiếu H4/H5 chịu trách nhiệm bàn giao, Tiến duyệt báo cáo.** Xác nhận hạn, múi giờ, định dạng, kênh nộp và quy tắc đặt tên trên Moodle ngay từ đầu. Không dùng ngày cũ trong hai epic làm hạn chính thức.

## Phiếu chốt chất lượng

| Điều kiện theo PA4 §2.6 | Kết quả thực | Link xác nhận |
|---|---|---|
| SHA và môi trường xác định, đủ 33/33 ca Must đã thực thi | — | — |
| Pass ≥ 90% số đã chạy, tối thiểu 30 khi chạy đủ 33 | — | — |
| Critical và High còn mở bằng 0 | — | — |
| Lỗi còn lại, ngoại lệ và ảnh hưởng được công khai | — | — |
| BA, Tester, PM xác nhận | — | — |

Kết luận hiện tại … · Thời điểm … · Người chốt … . Nếu chưa đạt, ghi rõ điều kiện, người xử lý, kết quả kiểm tra lại và ảnh hưởng. Khi đổi code sau khi quay, rà lại những phần bằng chứng bị thay đổi.

## Đối chiếu từng mục trong đề

- [ ] **Contribution** — đủ bốn người, tổng 100%, có task và đóng góp thực tế. [14](14-dong-gop-ai.md)
- [ ] **Implementation** — repo, tag, README, MVVM, feature status, số PR/review, 1–2 góp ý, static analysis và sai khác với PA3. [03](03-yeu-cau.md) · [04](04-implementation.md)
- [ ] **Testing** — bốn tầng, kết quả từng TC, sổ lỗi và kết luận exit. [05](05-thuc-thi-kiem-thu.md) · [06](06-quan-ly-loi.md) · [17](17-so-34-ca.md)
- [ ] **Quality** — NFR, 5 người dùng, hiệu năng, số unit, hai loại coverage, ảnh và 4 kịch bản tự động, URL CI và ảnh PR xanh. [07](07-chat-luong-uat.md) · [08](08-tu-dong-coverage-ci.md)
- [ ] **Deployment** — URL chạy được, quyền giảng viên, hướng dẫn, tag và release notes. [09](09-deployment-release.md)
- [ ] **Video** — URL không xin quyền bổ sung, ≤ 10 phút, có mốc 11 FR. [10](10-quay-video.md)
- [ ] **Retrospective** — tiến độ, giờ-người, phạm vi, điều làm tốt/chưa tốt, cải tiến, Waterfall/Scrum và AI. [13](13-retrospective.md)
- [ ] **Presentation** — slide, demo chính và dự phòng, kết quả tập 15 phút, đủ thời gian từng người. [11](11-slide-thuyet-trinh.md) · [12](12-live-demo-van-dap.md)
- [ ] **AI Usage Log** — rà lại từng người, nêu kiểm chứng và chỉnh sửa. [14](14-dong-gop-ai.md)

## Lượt kiểm tra cuối của người thứ hai

- [ ] Mục lục đã cập nhật, bỏ hướng dẫn mẫu, kiểm tra bảng cắt trang, liên kết, tên nhóm và mã sinh viên. Tìm các ô trống chưa có lý do.
- [ ] Chọn một yêu cầu và lần ngược từ video tới báo cáo, TC, PR, SHA và deployment. Kiểm tra quyền xem bằng tài khoản ngoài nhóm.
- [ ] Xác nhận các file nộp cùng phiên bản, không chứa secret, dữ liệu cá nhân hoặc log chưa che.
- [ ] Người phụ trách nộp đúng kênh và lưu biên nhận sau khi nộp.

**Sổ bàn giao** — Hạn chính thức và nguồn … · URL bản duyệt … · Bản phát hành … · Người kiểm tra … · Người nộp … · Ngày giờ ICT … · Biên nhận … .
