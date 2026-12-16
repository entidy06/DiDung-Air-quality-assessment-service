# 10 · Kịch bản quay video 9 phút 30 giây

[Mục lục](README.md) · [Phân công](00-jira.md) · [Mẫu PA5](https://docs.google.com/document/d/1s3f8w0kwpWyAgqMwN6V7FojXWpLVFCXLqXEu658bB-8/edit?tab=t.0)

**Đạt D4 · Tiến duyệt nội dung · Hiếu cung cấp minh chứng nền.** [Đề PA5](https://docs.google.com/document/d/1s3f8w0kwpWyAgqMwN6V7FojXWpLVFCXLqXEu658bB-8/edit?tab=t.0) yêu cầu video tối đa 10 phút, cho thấy toàn bộ Must-have hoạt động và có URL truy cập được. Kịch bản dưới đây chừa 30 giây dự phòng. Dùng lời dẫn theo kết quả thực tế.

## Trước khi bấm quay

- Chốt URL và SHA khớp H4. Chuẩn bị cửa sổ riêng, tắt tự điền mật khẩu, thông báo cá nhân và các tab không liên quan. Thử âm thanh, độ rõ chữ và một đoạn chuyển cảnh.
- Chọn hai khu vực có dữ liệu, tài khoản QA sạch và thông báo có nguồn đối chiếu. Chuẩn bị log đã che thông tin riêng. Nếu phải dùng dữ liệu dựng sẵn, ghi nhãn ngay trong cảnh.
- Quay thử luồng dài nhất trước. Thống nhất gọi nguồn là dữ liệu mô hình khi đúng với bản ghi. Đừng đọc con số viết sẵn nếu màn hình đã thay đổi.

## Danh sách cảnh

| Thời gian | Mã | Thao tác và bằng chứng phải thấy | Gợi ý lời dẫn |
|---|---|---|---|
| 00:00–00:30 | Bối cảnh | Hiện DiDung, tên nhóm và phiên bản | “Trước khi đi ra ngoài ở TP.HCM, tôi muốn biết tình trạng không khí tại nơi mình sắp đến.” |
| 00:30–01:00 | FR-14 | Phiên khách, giới thiệu sản phẩm, nút đăng ký và đăng nhập | “Trang công khai giới thiệu dịch vụ và cách truy cập tính năng cá nhân.” |
| 01:00–02:00 | FR-06 | Mở đăng ký, trạng thái xác nhận theo cấu hình, đăng nhập QA, vào app | “Tôi dùng tài khoản thử để lưu khu vực và nhận thông báo.” |
| 02:00–03:00 | FR-03 | Đổi L1 sang L2. Dừng ở AQI, PM2.5, thời tiết, nguồn, giờ hiệu lực | “Khi chuyển khu vực, chỉ số và thời điểm trên thẻ thay đổi theo dữ liệu của khu vực đó.” |
| 03:00–04:00 | FR-04 | Mở bản đồ, chọn điểm, chuyển 24h, 48h, 7 ngày. Giữ tên vùng trong khung | “Tôi so sánh diễn biến trước đó của cùng khu vực.” |
| 04:00–05:00 | FR-05 | Quay lần mở mặc định, PM2.5, µg/m³, giờ phát hành và mốc +1…+6 | “Sáu mốc này tính từ lúc mô hình phát hành. Đây là dự báo.” |
| 05:00–06:00 | FR-07 | Tạo, sửa, xóa bản ghi thử cho vùng và ngưỡng. Tải lại để thấy phần đang giữ | “Tôi giữ khu vực và mức cảnh báo phù hợp cho lần xem tiếp theo.” |
| 06:00–07:00 | FR-08, FR-09 | Ghép ngưỡng, giá trị đủ điều kiện và lần đánh giá với thông báo tương ứng. Đánh dấu đã đọc, tải lại | “Một ngưỡng chỉ sinh tối đa một thông báo trong ngày Việt Nam.” |
| 07:00–08:00 | FR-10 | Cho thấy loading, rỗng, cũ, lỗi và thử lại thành công trong môi trường được phép | “Tôi có thể phân biệt dữ liệu cũ với khu vực chưa có dữ liệu.” |
| 08:00–09:00 | FR-01, FR-02 | Đối chiếu lần chạy theo lịch, nguồn, khu vực, dữ liệu hợp lệ đã lưu và kết quả xử lý bản ghi lỗi | “Các mốc thời gian này nối lần đồng bộ với dữ liệu xuất hiện trên dashboard.” |
| 09:00–09:30 | Kết | Quay lại dashboard, nêu giới hạn thực tế và URL | “Đây là phạm vi nhóm đã kiểm chứng trên phiên bản vừa trình diễn.” |

## Dựng và nghiệm thu

1. Nếu cảnh báo không xuất hiện ngay, dùng đoạn ghi trước của đúng lần chạy, ghi nhãn thời điểm và bản build. Phân biệt rõ đoạn thực, giả lập và ảnh lịch sử. Không dùng thông báo có sẵn làm bằng chứng vừa tạo.
2. Đối chiếu [11 FR](03-yeu-cau.md). Ghi phút thực tế sau khi cắt dựng, kiểm tra phần nào còn Partial. Nếu thiếu cảnh, quay bổ sung hoặc công khai giới hạn.
3. Tiến xem lại từ đầu đến cuối với âm thanh, kiểm tra tổng thời lượng, thông tin nhạy cảm và quyền mở URL từ tài khoản ngoài nhóm. Gửi Hiếu URL và mốc thời gian cho phần Working Software Video.

**Phiếu bàn giao** — URL … · SHA … · Độ dài thực … · Mốc 11 FR … · Người kiểm tra quyền xem … · Ngày kiểm tra … .
