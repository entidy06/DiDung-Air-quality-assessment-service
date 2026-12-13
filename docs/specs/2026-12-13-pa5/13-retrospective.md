# 13 · Retrospective từ kế hoạch PA1 đến kết quả thực tế

[Mục lục](README.md) · [Phân công](00-jira.md) · [Mẫu PA5](https://docs.google.com/document/d/1s3f8w0kwpWyAgqMwN6V7FojXWpLVFCXLqXEu658bB-8/edit?tab=t.0)

**Tiến T5 · Hiếu review**. Dùng [PA1 §4–5](../../../pa/PA1/10-PA1.pdf), [weekly](https://github.com/entidy06/DiDung-Air-quality-assessment-service/tree/30c3701/docs/management/weekly), [Jira](https://ntdat2428.atlassian.net/jira/software/projects/DID/boards/2) và lịch sử PR. Ghi ngày chốt số liệu.

## Ba bảng cần có

| Mốc | Kế hoạch PA1 | Ngày thực tế và nguồn | Chênh lệch và lý do |
|---|---|---|---|
| Tích hợp ban đầu | W9 | — | — |
| Kiểm thử cuối và triển khai | W10 | — | — |
| Thuyết trình | W11 | — | — |

| Công việc | Giờ-người dự kiến | Thực tế | Nguồn và độ tin cậy |
|---|---:|---|---|
| Thu thập và lưu trữ | 32 | — | — |
| Dự báo và đánh giá | 28 | — | — |
| Tài khoản và cảnh báo | 26 | — | — |
| Dashboard, bản đồ, biểu đồ | 30 | — | — |
| Tích hợp, kiểm thử, triển khai | 32 | — | — |
| Demo, thuyết trình | 12 | — | — |
| Cộng sáu gói trên | 160 | — | — |
| Toàn dự án, đã gồm sáu gói trên | 260 | — | — |

Không cộng 160 vào 260. Ưu tiên giờ đã ghi, đối chiếu với thành viên. Nếu chỉ ước lượng hồi cứu, ghi rõ cách ước lượng. Số commit không đại diện cho giờ làm.

| Phạm vi | Kế hoạch | Kết quả có minh chứng | Lý do, ảnh hưởng |
|---|---|---|---|
| F01/02/05/06/07 | Must | Tra T4 | … |
| F03/09 | Should, hoãn theo D-10 | … | … |
| F04/10 | Ngoài MVP | … | … |
| F08 | Could | … | … |

## Phân tích thay vì chỉ kể lại

Chọn một việc làm tốt, một việc chưa tốt và một điều sẽ thay đổi. Mỗi nhận định gắn sự kiện, bằng chứng và hậu quả. Ví dụ cần nhóm xác nhận, bộ test và code nằm trên nhánh riêng khiến thời điểm tích hợp có thể ảnh hưởng đến thời gian chạy lại. Đối chiếu thời gian PR trước khi gán nguyên nhân.

- **Waterfall** — Quyết định yêu cầu, thiết kế và kiểm thử ở những thời điểm khác nhau đã tác động thế nào đến chênh lệch 401/404? Tách nguyên nhân quy trình khỏi hạn chế nguồn dữ liệu.
- **Nếu dùng Scrum** — Đề xuất một sprint có luồng từ dữ liệu qua API tới giao diện, CI và nghiệm thu. Nêu ai review và phát hiện nào có thể đến sớm hơn.
- **AI** — Chọn một đầu ra hữu ích và một sai lệch cần người kiểm chứng. Ví dụ kiểm tra bản PA4 mới trước khi dùng lại kỳ vọng từ PDF cũ. Dẫn [AI log](14-dong-gop-ai.md).

**Đầu ra** — Một phần viết đủ bốn ý của đề và bản tóm tắt cho slide 4, 5, 17. Ghi thẳng phần chưa có số thực tế.
