# 02 · Mưa dự báo theo vùng

[Tổng quan](../2026-12-13-flood-watch-v4.md) · Đã duyệt

## Phát lại 2025 · Đầu vào và thời gian

Tận dụng [bộ tổng hợp ba giờ](../../../didung-flood-ml/src/hcm_old_3h_weather.py) và `didung-flood-ml/data/processed/hcm_old_3h_v3/forecast_zone_3h.parquet`. Dữ liệu dự kiến có 16 vùng × 728 khung = 11.648 khóa vùng–khung cho 01/09–30/11/2025. Đếm lại số khóa duy nhất, số khung đủ giờ, trùng, thiếu và loại theo từng vùng. Đây là dự báo tại vùng IFS. Biến mưa quan trắc 24/72 giờ của V3 không thay được dự báo sắp tới.

- Chốt T mỗi ba giờ từ 00:00 đến 21:00 giờ Việt Nam (UTC+7). Xét riêng [T, T+3h) và [T+3h, T+6h). Lưu thời điểm tuyệt đối và ngày địa phương cả khi qua nửa đêm.
- Dùng đúng [phiên dự báo](https://open-meteo.com/en/docs/single-runs-api) đã chọn lúc 00:00 của ngày đích. Giữ mã vùng, mô hình, giờ khởi tạo, giờ khả dụng ước tính và giờ chọn phiên. Cả ba thời điểm phải ≤ T theo đúng thứ tự. Đánh dấu giả định độ trễ và báo độ phủ nếu nguồn chậm thêm ba giờ. Không coi đây là dự báo mới phát lúc T.
- Lúc 21:00, khung 00:00–03:00 ngày sau chưa có phiên được chọn hợp lệ trong bảng trên. Ghi thiếu mưa, vẫn xét triều. Khung vượt cuối mùa được ghi ngoài phạm vi và tách khỏi mẫu số đánh giá.
- Theo [định nghĩa precipitation](https://open-meteo.com/en/docs#hourly-parameter-definition), lượng mưa gắn với giờ kết thúc. Với 15:00–18:00, cộng ba giá trị lúc 16:00, 17:00, 18:00. Yêu cầu ba giờ phân biệt, đúng lưới, cùng phiên, hữu hạn và ≥ 0. Đối chiếu `forecast_rain_hours = 3` và `forecast_rain_sum_mm`. Nếu trùng, sai hoặc thiếu thì để trống, không bù 0.

## Ngưỡng khảo sát

1. Trước mỗi T, lọc các khung dự báo đầy đủ, tổng > 0 mm, kết thúc ≤ T, cùng vùng, mô hình và mùa tháng 9–11/2025. Mỗi khung đích chỉ góp một lần. Không trộn quan trắc hoặc dùng toàn mùa để tính ngưỡng cho đầu mùa.
2. Đề xuất tối thiểu **40 khung ướt trên 20 ngày khác nhau** để đuôi trên có nhiều quan sát và tránh phụ thuộc một đợt kéo dài. Đây là giả định cần đánh giá. Sắp tăng dần và nội suy tuyến tính ở vị trí 0,90 × (n−1), chỉ số từ 0.
3. Khi tổng ≥ P90 và đúng điểm nhạy mưa đã xác minh vùng, bật tín hiệu mưa. So sánh trước khi làm tròn. Khi thiếu lịch sử, chỉ hiện tổng và lý do chưa có ngưỡng. Khi chưa xác định vùng, không chọn tùy tiện vùng gần nhất.
4. Báo thêm P85, P95 và số khung đổi trạng thái ở mỗi mức. Không chọn ngưỡng theo số đợt ngập đã bắt được. P90 mô tả mức hiếm của lượng mưa dự báo trong các khung ướt, không cho biết xác suất ngập.

**Nghiệm thu** — Mỗi kết quả truy được vùng, giờ hiệu lực, phiên, tổng mm, số khung ướt, số ngày, P90 và lý do bật hoặc không đủ căn cứ. Đầu mùa có thể chưa đủ lịch sử. Phải thể hiện riêng 0 mm thật và dữ liệu thiếu.

## V4.1 · Luồng Open-Meteo thật cho bản đồ

Các mục trên áp dụng cho phát lại 2025. Luồng web sử dụng [Single Runs](https://open-meteo.com/en/docs/single-runs-api) cùng nguồn IFS với [trình thu thập cũ](../../../didung-flood-ml/src/download_hcm_old_weather.py). Tái sử dụng cách gom tọa độ trong [client hiện có](../../../src/lib/open-meteo.ts), giữ nguyên API thời tiết đang dùng. Không lấy dữ liệu mặc định trộn mô hình để so với ngưỡng IFS.

- Truy vấn `https://single-runs-api.open-meteo.com/v1/forecast` bằng tọa độ tâm IFS đã liên kết từng điểm, `models=ecmwf_ifs`, `hourly=precipitation`, `cell_selection=nearest`, `timezone=UTC`, `forecast_days=3` và `run` cụ thể. Kiểm tra tọa độ trả về, số lượng vùng, giờ và đơn vị mm. Dùng chung một kết quả cho nhiều đường cùng vùng.
- Chốt UTC+7. Với khung ba giờ thuộc ngày D, giữ quy ước chọn phiên 06 UTC của D−1, đã có trước giờ chốt. Lượt 21 giờ lấy thêm phiên 06 UTC ngày D cho khung đầu ngày sau nếu đã nhận được. Với bản đồ ngày mai chốt 12 giờ ngày D−1, lấy phiên **00 UTC ngày D−1** cho đủ 24 giờ đích. Phiên 06 UTC ngày D−1 khởi tạo lúc 13 giờ Việt Nam, chưa thể dùng lúc 12 giờ.
- Chỉ dùng phản hồi đã nhận trước hoặc đúng T. Không bảo đảm phiên 00 UTC sẵn có đúng trưa. Nếu thiếu, giữ nhánh triều và lý do thiếu mưa. Lưu giờ tải, giờ khởi tạo, giá trị giờ gốc, vùng và mã băm. Đo riêng tỷ lệ phiên kịp giờ. Không sửa ngược lần chốt đã công bố.
- Để có ngưỡng khi chạy ngoài tháng 9–11, đề xuất P90 trượt **90 ngày địa phương đã kết thúc** cho web. Nạp trước dự báo IFS lưu trữ theo cùng vùng và chính sách chọn phiên tương ứng 06 hoặc 00 UTC. Không trộn hai chính sách. Áp cùng quy tắc 40 khung ướt, 20 ngày và so sánh trước làm tròn. Ghi phiên ngưỡng, mẫu số, khoảng ngày và nhãn thử nghiệm. Đánh giá riêng theo mùa, không dùng ngưỡng web thay cho kết quả nghiên cứu 2025.
- Ngày mai có tám khung. Một khung đủ và đạt đã tạo tín hiệu mưa cho ngày tại điểm nhạy mưa. Trả danh sách khung đạt. Nếu chưa có khung đạt và thiếu bất kỳ khung nào, mưa ngày là chưa biết. Không cộng tổng ngày để so với P90 ba giờ. Khi vị trí chỉ nhạy triều, số mưa là bối cảnh.

**Điều kiện đưa lên bản đồ** — Gắn mã vùng qua phiên địa điểm đã rà. Không có P90 thì trả số mm hợp lệ kèm lý do thiếu và không tự bật cờ mưa. Lưu nguồn Open-Meteo, phiên IFS, thời hạn và ngưỡng cho từng kết quả. Kiểm tra hạn mức sử dụng trước khi nạp lịch sử, tải theo lô và tái dùng phiên trùng.
