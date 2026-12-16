# 01 · Dữ liệu, giờ chốt và EDA

[Tổng quan V3](../2026-12-13-tide-regression-v3.md) · Đã duyệt ngày 13/12/2026

## Tái sử dụng nguồn

Dùng [danh mục 2024](../../reports/tide-d1-v2/train/sources.csv), [2025](../../reports/tide-d1-v2/validation/sources.csv), [2026](../../reports/tide-d1-v2/test/sources.csv) và dữ liệu sạch của [lượt V2](../../../didung-flood-ml/reports/tide_regression_v2/three_seasons_v2/). Đối chiếu mã băm với danh mục và [kết quả đã khóa](../../reports/tide-d1-v2/completed.json). Nếu thiếu PDF hoặc khác phiên bản thì báo rõ tệp và dừng, không tự tải nguồn thay thế.

Giữ điều kiện hai đỉnh ở mỗi phía và toàn bộ khóa (station_id, target_date) của V2. Không loại thêm dòng vì thiếu đặc trưng. Biến gốc gồm forecast_peak_m, station_code (Phú An 0, Nhà Bè 1), forecast_peak_gap_m. Chỉ đọc thêm phần cần thiết từ PDF vì bảng V2 chưa chứa dự báo cùng ngày từ nhiều phiên phát hoặc mưa. Tách riêng bảng đặc trưng, nhãn và hồ sơ nguồn.

## Thứ tự công bố

1. Với mỗi ngày D, dựng ảnh chụp dữ liệu tại T = 12:00 ngày D−1, Asia/Ho_Chi_Minh. Giờ phát in trên bản tin đại diện cho lúc khả dụng. Độ trễ đăng web chưa xác minh.
2. Lập lịch đủ ngày theo trạm trước khi tra độ trễ. Không nối các dòng cạnh nhau qua ngày khuyết hoặc qua khoảng nghỉ giữa hai mùa. Trong giai đoạn phát triển chỉ dùng PDF phát từ 31/08 đến 01/12 mỗi năm, chỉ giữ ngày đích tháng 9–11. Lịch sử thiếu đầu mùa được ghi thiếu. Chỉ sau [khóa model](07-final-refit.md) mới mở rộng lịch liên tục từ cuối tháng 11 sang [tháng 12](08-december-holdout.md).
3. Chỉ dùng nguồn phát không muộn hơn T. Với quan trắc, cả thời điểm kết thúc phép đo và công bố đều phải hợp lệ. Đỉnh dự báo có thể xảy ra sau T nếu bản tin đã phát. Dòng lịch sử được dùng khi đã thực sự có nhãn, kể cả trong cùng tháng đang đánh giá. Cố định hệ số, trung vị và chuẩn hóa trong từng fold, rồi cố định model cuối cho toàn bộ tháng 12.
4. Mỗi giá trị lưu khóa nguồn, ngày áp dụng, ngày phát, thời điểm khả dụng muộn nhất, đơn vị và lý do thiếu. Nếu có giá trị đã dùng nhưng nguồn trễ, không rõ nguồn hoặc sai trạm thì dừng trước khi fit. Bản ghi chưa công bố phải bị loại khỏi phép tra cứu ngay từ đầu.

## Xử lý thiếu và EDA

Với từng cột mới thuộc A, B, C, tạo một cờ thiếu 0/1. Điền bằng trung vị cột từ toàn tập đang fit, dùng chung hai trạm. Không tính trung vị bằng dữ liệu tương lai. Nếu một cột không có giá trị nào trong tập fit, đánh dấu mọi cấu hình chứa cột đó không đủ điều kiện. Nếu cột hằng, ghi cảnh báo, dùng hệ số chia 1 sau khi trừ trung bình như V2. Cặp chu kỳ tính từ ngày luôn phải có đủ. Chuẩn hóa cả cờ bằng thống kê tập fit, ddof = 0.

Khảo sát quan hệ giữa đặc trưng và phần dư trên lịch sử ban đầu 2024. Báo theo tháng, trạm, cấp, số ngày có dữ liệu, tỷ lệ thiếu, nguồn thiếu và tương quan giữa các biến. Vẽ chuỗi sai số cùng sai số quá khứ và phân bố phần dư theo nhóm mưa. Báo độ phủ 2025–2026 cùng điểm trên các dòng thiếu và đủ biến sau sáu fold. Chỉ lập thống kê tháng 12 sau khi chấm kỳ 02–12/12. Không dùng tương quan để thêm biến ngoài danh sách đã duyệt.

**Nghiệm thu** — Báo đủ 477 khóa, không trùng, cùng khóa giữa các phương pháp. Số giá trị vi phạm thời điểm công bố bằng 0. Bảng EDA phân biệt thiếu với số 0. Căn cứ về [ngăn rò rỉ khi tiền xử lý](https://scikit-learn.org/stable/common_pitfalls.html#data-leakage).
