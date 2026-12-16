# 02 · Kế thừa PA0–PA4 và xử lý khác biệt

[Mục lục](README.md) · [Phân công](00-jira.md) · [Mẫu PA5](https://docs.google.com/document/d/1s3f8w0kwpWyAgqMwN6V7FojXWpLVFCXLqXEu658bB-8/edit?tab=t.0)

**Tiến chủ trì T1.** Mỗi phần lấy lại cần ghi nguồn, phiên bản, phần đã đổi và bằng chứng mới. Dùng số mục để tra vì số trang PDF có thể khác số in trên trang.

| Nguồn | Lấy lại | Bổ sung cho PA5 và lý do |
|---|---|---|
| [PA0](../../../pa/PA0/10-PA0.pdf) §2–3 | Vấn đề đi lại, đối tượng, cam kết làm việc | Nêu điểm khởi đầu trong slide và retrospective. Đối chiếu vai trò thực tế vì thành viên đã nhận thêm việc |
| [PA1](../../../pa/PA1/10-PA1.pdf) §2.3–2.5, §4–5 | Định vị, MoSCoW, WBS, 260 giờ-người, kế hoạch và rủi ro | So lịch, effort và phạm vi thực tế, dẫn weekly và Jira cho từng chênh lệch |
| [PA2](../../../pa/PA2/10-PA2.pdf) §5–7, §9 | FR, NFR, quy tắc, UC và AC | Giữ mã gốc. Bổ sung FR-14 còn thiếu trong ma trận cũ, đánh giá từng tính năng trên release |
| [PA3](../../../pa/PA3/10-PA3.pdf) §3–8 | MVVM, C4, ADR, mô hình dữ liệu, sơ đồ luồng, màn hình và D-06…D-11 | So thiết kế với code, ghi lý do và tác động. Sơ đồ deployment dự kiến cần đối chiếu môi trường thật |
| [PA4 đã review trên Drive](https://docs.google.com/document/d/1CMeGU2wBpRw5DwQc1rka08P59ONGcgq4y1z0GUK0pM8/edit) §2.6, §4, §5 | 34 mã, 18 đặc tả ưu tiên, 19 yêu cầu, dữ liệu và điều kiện nghiệm thu | Ghi kết quả mới theo SHA. Phân biệt đã lập kế hoạch với đã chạy và đã đạt |

## Khi hai tài liệu ghi khác nhau

1. Mẫu PA5 quy định đầu ra. Dùng bản PA4 Drive ngày 09/12 làm mốc nghiệm thu đề xuất vì bản này ghi nhận review, quyết định BA và các mục tiêu đã xác nhận. Khi có bản nộp chính thức khác, ghi lại chênh lệch và hỏi BA trước khi đổi kỳ vọng.
2. [PDF trên main](https://github.com/entidy06/DiDung-Air-quality-assessment-service/blob/30c3701/pa/PA4/10-PA4.pdf) và [PDF ở checkout](../../../pa/PA4/10-PA4.pdf) có thể khác bản Drive. Ví dụ TC-03 ở bản cũ tương ứng TC-T-03, TC-10 tùy chọn thành TC-C-01. Tra cả tên và nội dung.
3. D-08 thay đổi quy tắc cảnh báo trước đó. D-07 giữ PM2.5 +1…+6. D-09 yêu cầu cả giao diện lẫn API hỗ trợ ba khoảng lịch sử. Bản Drive chốt phản hồi 401 cho tình huống truy cập chéo nêu tại TC-T-04.
4. [Bàn giao kỹ thuật](https://github.com/entidy06/DiDung-Air-quality-assessment-service/blob/4aa13ac/docs/test/pa4-pa5-handoff.md) ghi kết quả cũ trên nhiều mốc. 73 lượt Unit/API và 31 Chromium ở working tree tại 887c718 chỉ dùng cho lịch sử. Xác nhận lại trên SHA release.

## Bằng chứng dùng lại nhanh

- [Sơ đồ PA3](../../design/pa3/rendered/README.md) và [đặc tả màn hình](../../design/pa3/screen-specifications.md) hỗ trợ T4 và Q5.
- [Kiểm thử đăng nhập cũ](../../test/login/login-test-report.md) giúp tìm phần còn thiếu cho Q3.
- [Weekly trên main](https://github.com/entidy06/DiDung-Air-quality-assessment-service/tree/30c3701/docs/management/weekly) và [quyết định PA2](../../management/decisions/pa2-scope-decision.md) hỗ trợ T5.

**Bàn giao** — T1 gửi [ma trận 19 yêu cầu](03-yeu-cau.md) cho Hào và Hiếu. Mọi thay đổi kỳ vọng đều cần ghi người quyết định, ngày, nguồn và ca bị ảnh hưởng.
