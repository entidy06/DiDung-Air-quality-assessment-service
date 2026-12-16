# 01 · Kiến thức cần nắm trước khi làm PA5

[Mục lục](README.md) · [Phân công](00-jira.md) · [Mẫu PA5](https://docs.google.com/document/d/1s3f8w0kwpWyAgqMwN6V7FojXWpLVFCXLqXEu658bB-8/edit?tab=t.0)

**Mục tiêu** — Mỗi thành viên giải thích được một tính năng từ lúc người dùng thao tác đến khi nhóm có bằng chứng nghiệm thu.

## Học qua một tình huống

Người dùng đặt ngưỡng AQI bằng 100. Có bản ghi AQI đúng 100, hợp lệ, cách thời điểm đánh giá hai giờ. Nếu ngưỡng đang bật và hôm nay chưa gửi, D-08 yêu cầu tạo một thông báo. Chạy lại cùng ngày vẫn chỉ có một thông báo. Giá trị bằng ngưỡng là điểm dễ làm sai khi chỉ đọc từ “vượt” trong mô tả cũ.

| Khái niệm | Áp dụng vào tình huống |
|---|---|
| FR, yêu cầu chức năng | FR-08 mô tả khi nào hệ thống tạo thông báo |
| NFR, yêu cầu chất lượng | NFR-08 yêu cầu B không đọc được thông báo của A |
| UC, ca sử dụng | UC-06 đặt ngưỡng, UC-11 đánh giá, UC-07 xem kết quả |
| BR và AC | Quy tắc nghiệp vụ quyết định điều kiện. Tiêu chí chấp nhận diễn đạt kết quả quan sát được |
| ADR và quyết định thay đổi | ADR ghi lựa chọn kiến trúc cùng lý do. D-08 cập nhật kỳ vọng nghiệp vụ sau PA2 |
| TC và bằng chứng | TC-B-03/04/05/06 là mã tra cứu. Số bản ghi trước và sau, thời điểm, tài khoản QA đã ẩn danh và SHA giúp kiểm tra kết luận |
| SHA và tag | SHA xác định commit đã chạy. Tag đặt tên phiên bản phát hành để người khác tìm lại |
| Fixture | Dữ liệu có kiểm soát giúp lặp lại tình huống. Cần ghi rõ khi dùng thay dịch vụ thật |

## Từ kiến trúc đến chất lượng

- **MVVM** chia trách nhiệm. View hiển thị thẻ thông báo. ViewModel giữ trạng thái tải, lỗi, đã đọc. Model xử lý quyền và dữ liệu. Job nền đánh giá ngưỡng tự động.
- **Unit** kiểm tra một quy tắc riêng. **Integration** kiểm tra sự phối hợp giữa API và nơi lưu dữ liệu. **System** quan sát hành trình qua giao diện. **Acceptance** so kết quả với cam kết người dùng.
- **CI** là bằng chứng bản thay đổi đã qua các bước được cấu hình. Cần mở log để biết bước nào thực sự chạy.
- **Retest** xác nhận lỗi đã sửa. **Regression** kiểm tra những hành vi liên quan còn hoạt động.
- **Độ phủ yêu cầu**, **tỷ lệ thực thi**, **tỷ lệ đạt** và **độ phủ mã nguồn** có mẫu số khác nhau. Tra [05](05-thuc-thi-kiem-thu.md) và [08](08-tu-dong-coverage-ci.md).

## Câu tự kiểm

1. Vì sao thông báo thứ hai trong cùng ngày là lỗi dù AQI vừa tăng trở lại? Đơn vị chống trùng là từng ngưỡng và ngày lịch Việt Nam.
2. Vì sao một ảnh có biểu đồ chưa chứng minh FR-05? Cần kiểm tra PM2.5, đơn vị, đủ giờ +1…+6 và giờ phát hành đã xác minh.
3. Vì sao một PR xanh chưa đủ để release? Còn kiểm tra môi trường triển khai, người dùng, lỗi mở và phê duyệt ở PA4 §2.6.

Căn cứ gồm PA2 §5–7, PA3 §3/§8 và PA4 §2–5. Xem [bảng tra nguồn](02-ke-thua-pa0-pa4.md).
