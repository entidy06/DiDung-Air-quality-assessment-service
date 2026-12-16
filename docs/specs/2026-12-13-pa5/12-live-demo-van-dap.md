# 12 · Live demo, phương án dự phòng và vấn đáp

[Mục lục](README.md) · [Phân công](00-jira.md) · [Mẫu PA5](https://docs.google.com/document/d/1s3f8w0kwpWyAgqMwN6V7FojXWpLVFCXLqXEu658bB-8/edit?tab=t.0)

**Đạt D5, Hào Q5** · Live demo dài 4 phút 40 giây trong slide 16. Chọn một hành trình liền mạch. [Video nộp](10-quay-video.md) riêng bao phủ toàn bộ Must-have.

## Kịch bản “Trước khi đến Thủ Đức”

Đổi tên địa điểm nếu bản triển khai dùng khu vực khác. Trước khi bắt đầu, kiểm tra tài khoản QA, khu vực có dữ liệu, thời gian phát hành, bản đồ và một thông báo có nguồn. Tránh thao tác bằng tài khoản cá nhân trước lớp.

| Giây tính từ lúc mở app | Bấm gì | Hội đồng cần quan sát |
|---|---|---|
| 0–35 | Landing → đăng nhập QA | Từ thông tin công khai đến dashboard cá nhân |
| 35–85 | Chọn nơi đến, đọc AQI và PM2.5 | Khu vực, nguồn mô hình, thời gian và trạng thái |
| 85–140 | Bản đồ → lịch sử → dự báo | Khác biệt giữa quá khứ và +1…+6 tính từ giờ phát hành |
| 140–205 | Lưu khu vực, thiết lập ngưỡng rồi tải lại | Lựa chọn gắn với người dùng và được lưu |
| 205–260 | Mở thông báo, đánh dấu đã đọc, đối chiếu thời điểm | Quan hệ giữa ngưỡng thực sự đã được đánh giá và thông báo |
| 260–280 | Trở về dashboard, chuyển sang Tiến | Người dùng có thông tin gì để quyết định, giới hạn nào còn lại |

## Khi có sự cố

- Mất mạng hoặc OAuth lỗi → thông báo rõ rồi chuyển bản ghi đúng SHA, hiển thị thời điểm quay.
- Bản đồ thiếu nền → thử chọn từ danh sách nếu khả dụng, nói rõ giới hạn. Không tuyên bố đã chứng minh bản đồ trực tuyến.
- Job chưa đến lịch → mở log đã che thông tin và thông báo tương ứng của lần trước. Không hứa cảnh báo tức thời.
- Dữ liệu cũ → giữ nguyên nhãn, giải thích quy tắc ba giờ. Tuyệt đối không thay nhãn để demo đẹp hơn.

## Câu hỏi tập trả lời

| Câu hỏi | Điểm cần nói, tài liệu để mở |
|---|---|
| Vì sao bỏ OpenAQ? | PA3 ADR-004 ghi hạn chế vùng phủ, dùng Open-Meteo có nhãn mô hình |
| Vì sao không dùng giờ tải làm giờ dự báo? | Hệ thống có thể tải lại cùng một lượt phát hành. D-07 tách hai mốc |
| Nếu AQI bằng ngưỡng thì sao? | D-08 kiểm tra ≥, độ mới và giới hạn một lần mỗi ngưỡng mỗi ngày ICT |
| Đã có 19/19 sao còn lỗi? | Đây là độ phủ thiết kế. Mở bảng thực thi và sổ lỗi để trả lời bằng số thật |
| CI xanh đã đủ chưa? | Nêu bước có trong run, phần Cloud, 5 người dùng và điều kiện release |
| Tại sao chưa dự báo ngập? | Phạm vi PA1 và bằng chứng nhãn trong [mục 16](16-eda.md) |

**Biên bản tập** — Ngày … · SHA … · URL … · Thời lượng từng người … · Tổng … · Sự cố … · Người xử lý … · Lần thử lại … .
