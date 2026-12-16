# 08 · D · Đánh giá độc lập ngày 02–12/12/2026

[Tổng quan V3](../2026-12-13-tide-regression-v3.md) · [Khóa model](07-final-refit.md) · Đã duyệt ngày 13/12/2026

## Phạm vi duy nhất

Đánh giá hồi cứu model đã khóa trên 11 ngày đích từ 02 đến hết 12/12/2026, tối đa 22 mẫu. Dự báo lấy từ bản tin 01–11/12, thực đo lấy từ bản tin 03–13/12. Ngày 13/12 chỉ dùng để xác minh số đo 12/12. Ngày 01/12 không có điểm vì hai nhãn cuối dùng để fit mới có sáng 01/12. Sai số 01/12 vẫn có thể làm đầu vào trễ nếu đã công bố đúng hạn.

## Trình tự và kiểm soát

1. Xác minh [manifest khóa](07-final-refit.md) trước khi lấy thêm PDF từ cùng kho V2. Giữ cache mới riêng, ghi URL, giờ phát, SHA-256, bố cục, lỗi tải và lỗi đọc. Tận dụng lịch sử cuối tháng 11 và PDF ngày 01/12.
2. Kiểm kê tệp và cấu trúc, thử lại nguồn hợp lệ khi có lỗi. Báo thiếu và độ phủ. Không chọn lại cửa sổ, không nội suy số đo hoặc thay bằng dự báo.
3. Đánh dấu mở kỳ trước khi chấm. Nạp JSON đã khóa, không fit. Phát lại từng ngày tại 12 giờ D−1 theo [01](01-data.md). Ghi dự báo Raw, Ridge ba biến và model đã chọn trước khi đọc nhãn D. Chỉ sử dụng sai số quá khứ đã công bố. Cấm cập nhật thống kê, hệ số, ngưỡng và quy tắc thiếu.
4. Đối chiếu số đo sau khi lưu dự báo, áp dụng điều kiện hai đỉnh V2. Tách số khóa có dự báo, có nhãn và chấm được. Không ghi đè. Nếu phải sửa lỗi sau mở điểm, giữ kết quả cũ và công khai phân tích lại.

## Kết quả

Báo theo trạm và gộp trên cùng khóa như [06](06-benchmark.md), gồm sai số từng cấp, bỏ sót, báo dư, số ngày và chuỗi cấp III. Nếu hai model trùng nhau, chỉ báo một lần. Thiếu cấp thì Balanced MAE để trống và ghi lý do. Thiếu mẫu cấp III thì không kết luận về phát hiện triều cao. Nếu không có mẫu, báo chưa đủ dữ liệu. Không dùng kết quả để chọn lại. Phân biệt mô phỏng với dự báo vận hành. Cửa sổ ngắn và khác mùa phát triển nên cần thận trọng khi suy rộng.

**Bàn giao** — Nhật ký nguồn, khóa, dự báo, thực đo, số liệu, báo cáo Markdown và hash model. Không có đợt bổ sung sau 12/12, lịch chạy tự động hoặc thay đổi ứng dụng.
