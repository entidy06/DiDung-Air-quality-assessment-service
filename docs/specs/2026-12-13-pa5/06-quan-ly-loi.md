# 06 · Quản lý lỗi, kiểm tra lại và hồi quy

[Mục lục](README.md) · [Phân công](00-jira.md) · [Mẫu PA5](https://docs.google.com/document/d/1s3f8w0kwpWyAgqMwN6V7FojXWpLVFCXLqXEu658bB-8/edit?tab=t.0)

**Q1, Q4** · Hào theo dõi, Tiến xác nhận ảnh hưởng nghiệp vụ. Người sửa và người kiểm tra lại được ghi riêng. Dùng [sổ lỗi lịch sử](https://github.com/entidy06/DiDung-Air-quality-assessment-service/blob/4aa13ac/docs/specs/2026-12-03-pa4-use-case-testing/defects.md) để tìm lỗi đã từng xảy ra.

## Mức ảnh hưởng và thứ tự sửa

Theo PA4 §2.7, **Critical** gồm sự cố mất dữ liệu, vi phạm bảo mật hoặc sập hệ thống không có cách khắc phục tạm. **High** làm hỏng chức năng chính và khó đi vòng. **Medium** còn cách xử lý tạm. **Low** là lỗi nhỏ hoặc trình bày. **Priority** trả lời khi nào nên sửa, từ P0 ngay, P1 trước phát hành, P2 theo lịch đến P3 tồn đọng. Mức High/Medium của task Jira quản lý công việc là trường riêng.

## Phiếu lỗi có thể điền trực tiếp

| Nội dung | Giá trị |
|---|---|
| ID, tóm tắt và người báo | … |
| TC, FR/NFR, điều kiện chấp nhận | … |
| SHA, môi trường, thời điểm, dữ liệu QA | … |
| Các bước, tần suất tái hiện | … |
| Kỳ vọng và quan sát thực tế | … |
| Ảnh hưởng, severity, priority, owner | … |
| Minh chứng đã che dữ liệu, PR và commit sửa | … |
| Người retest, SHA mới, hồi quy, kết quả | … |

## Luồng xử lý

1. Khi phát hiện sai khác, so với đặc tả hiện hành và tìm lỗi trùng. Nếu thiếu tài khoản hay dịch vụ thì ghi Blocked và người gỡ, chưa mặc định có lỗi phần mềm.
2. Xác nhận hành vi bằng bằng chứng. Ví dụ, khác biệt 401/404 của TC-T-04 là điểm phải đối chiếu. Chỉ từ khác mã HTTP chưa thể kết luận dữ liệu đã bị lộ.
3. Người sửa liên kết PR và giải thích nguyên nhân. Reviewer kiểm tra lại ca lỗi trên SHA mới và các ca có chung luồng dữ liệu.
4. Đóng khi có kết quả kiểm tra lại. Nếu tái hiện được, mở lại và giữ lịch sử. Bổ sung vào bảng PA5 kể cả khi đã đóng.

| ID | Summary | Severity | Priority | Status | Found by (TC) | Fixed in (PR) | Retest |
|---|---|---|---|---|---|---|---|
| … | … | … | … | … | … | … | … |

**Bàn giao** — Mỗi dòng Fail liên kết được tới phiếu tương ứng, mỗi lỗi đóng có minh chứng sau sửa. Đưa danh sách lỗi còn mở sang [quyết định release](15-kiem-tra-nop-bai.md).
