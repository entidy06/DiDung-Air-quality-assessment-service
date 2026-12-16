# 16 · Phạm vi EDA, dự báo PM2.5 và nghiên cứu ngập

[Mục lục](README.md) · [Phân công](00-jira.md) · [Mẫu PA5](https://docs.google.com/document/d/1s3f8w0kwpWyAgqMwN6V7FojXWpLVFCXLqXEu658bB-8/edit?tab=t.0)

**Đạt cung cấp thông tin, Tiến dùng cho T5.** Đây là phần giải thích phạm vi. [DID-99](https://ntdat2428.atlassian.net/browse/DID-99) vẫn là đầu việc riêng. Đợt phân công PA5 không tạo thêm ticket nghiên cứu trùng.

| Câu hỏi | Kết luận cần bảo vệ | Bằng chứng |
|---|---|---|
| Có bắt buộc hiển thị dự báo PM2.5? | Có, FR-05 yêu cầu cửa sổ +1…+6 tính từ giờ phát hành đã xác minh | TC-T-05, TC-UI-07/08 |
| Có bắt buộc tự huấn luyện ML để đạt FR-05? | PA1 F02 cho phép dự báo từ nhà cung cấp phù hợp. Giao diện so sánh ML FR-11 đã hoãn theo D-10 | PA1 §2.5, PA3 §8, PA4 §2.1 |
| Có cần đưa dự báo ngập vào demo Must? | F04 nằm ngoài MVP. Đề cập như nghiên cứu nếu có bằng chứng | PA1 §2.5 và PA4 §2.1 |

## Nếu báo cáo DID-99

Ghi rõ chuỗi mục tiêu PM2.5, nguồn, đơn vị, vùng, giờ hiệu lực, dữ liệu đo hay mô hình. Đánh giá độ thiếu và tính liên tục theo thời gian. Nếu đánh giá dự báo, mô tả chia tập theo thứ tự thời gian, dự báo giữ nguyên giá trị gần nhất làm mốc so sánh, chỉ dùng thông tin có sẵn tại lúc dự báo và công bố sai số theo từng chân trời. Khi chưa có dữ liệu đối chiếu phù hợp, chỉ báo cáo tiến độ và giới hạn.

## Đưa nghiên cứu ngập vào retrospective

[PA4 §6 trên Drive](https://docs.google.com/document/d/1CMeGU2wBpRw5DwQc1rka08P59ONGcgq4y1z0GUK0pM8/edit) ghi bộ hcm_old_3h_v3 giai đoạn 01/09–30/11/2025 có 92 ô–khung giờ xác nhận ngập, 0 ô–khung giờ xác nhận khô và 5 dòng chưa có nhãn. Đây là số liệu được PA4 báo cáo, chưa được tính lại trong bộ hướng dẫn này.

Không có báo cáo ngập không đồng nghĩa đã xác nhận khô. Vì vậy chưa thể dùng các con số trên để chứng minh mô hình phân biệt tốt hai trạng thái hoặc đánh giá dự báo PM2.5. Khi ghi lên slide, gắn phiên bản dữ liệu, đơn vị đếm và hạn chế. Tra [thư mục nghiên cứu](../../../didung-flood-ml/) và [quyết định phạm vi](02-ke-thua-pa0-pa4.md).

**Nội dung đề xuất cho slide** — “Nhóm đã khảo sát dữ liệu ngập theo khu vực và khung giờ. Việc xác minh các trường hợp khô còn hạn chế, nên nhóm giữ nghiên cứu này ngoài chức năng cảnh báo của bản phát hành.”
