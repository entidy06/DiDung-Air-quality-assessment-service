# Sổ lỗi PA4

Ghi nhận ngày 04/12/2026 trên code sản phẩm `a255879`, dùng fixture cục bộ. Các lỗi dưới đây đang mở.

| Mã TC | Lỗi và bằng chứng | Kỳ vọng để xác nhận đã sửa |
| --- | --- | --- |
| TC-08-03 | Job `POST /api/sync/air-quality-model` nhận fixture với `hourly_units.pm2_5 = "unsupported"`. Route vẫn gửi số liệu đi lưu, ghi đè giá trị đã có cùng khóa và không ghi lý do từ chối trong lượt thử. | Phát hiện đơn vị sai. Giữ bản ghi hợp lệ trước đó và ghi lý do từ chối. Theo PA2 AC-F01-02, Open-Meteo công bố đơn vị PM2.5 là µg/m³. |
| TC-08-07 | Job đồng bộ AQI gửi hai lô nhưng thiếu `domains=cams_global` và không đọc metadata trước/sau lô. Vì vậy phép kiểm chưa xác minh được thời điểm lần chạy mô hình Open-Meteo. | Theo PA3 D-07, ghim nguồn mô hình và chỉ dùng thời điểm lần chạy sau khi đối chiếu metadata giữa đầu và cuối lượt đồng bộ. |
| TC-08-09 | Job `POST /api/sync/air-quality-model` gặp HTTP `429 Too Many Requests` do fixture giả lập. Job dừng ngay và trả `500` nên không tới phản hồi thành công ở lượt thử tiếp theo. Đây là lỗi xử lý giới hạn tần suất. Kịch bản thử không có bằng chứng về DDoS hoặc một sự cố thật. | Xử lý retry có giới hạn theo PA3 §4.3 C6. Khi lần thử lại thành công, lưu dữ liệu một lần và ghi đúng kết quả job. |
| TC-11-04 | Job `POST /api/jobs/evaluate-alerts` đổi khóa ngày lúc 00:00 UTC, tương đương 07:00 Việt Nam. Fixture cho kết quả 1, 1, 2 sau các mốc kiểm thay vì 1, 2, 2. | Áp dụng ngày lịch UTC+7 cho giới hạn một thông báo mỗi ngưỡng mỗi ngày theo PA3 D-08. |

Định nghĩa HTTP 429 và đơn vị PM2.5. [RFC 6585 §4](https://datatracker.ietf.org/doc/html/rfc6585#section-4) · [Open-Meteo Air Quality API](https://open-meteo.com/en/docs/air-quality-api)
