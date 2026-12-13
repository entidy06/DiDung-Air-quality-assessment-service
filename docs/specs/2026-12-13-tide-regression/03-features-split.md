# 03 · Feature engineering và chia theo thời gian

[Spec tổng](../2026-12-13-didung-canh-bao-mua-trieu-theo-diem.md) · V1 ngoại tuyến · Đã duyệt và triển khai · 13/12/2026 · [Kết quả](../../reports/tide-d1-v1/README.md)

## Khóa, đầu vào và nhãn

Module `src/tide_features.py` có hai bước. Tạo manifest chia tập trước EDA và dựng ma trận đặc trưng sau đó. Mọi lần chọn dòng dùng khóa (station_id, target_date). Giữ chuỗi station_id gốc để truy vết, chỉ mã hóa ở ma trận số.

| Thứ tự | Cột số | Công thức tại thời điểm dự báo |
|---|---|---|
| 1 | forecast_peak_m | Giá trị lớn hơn trong hai đỉnh được dự báo cho cùng trạm và ngày D, đơn vị mét |
| 2 | station_code | Phú An = 0, Nhà Bè = 1. Trạm khác không được suy đoán |
| 3 | forecast_peak_gap_m | Giá trị lớn nhất trừ nhỏ nhất trong hai đỉnh dự báo, đơn vị mét. Hai đỉnh bằng nhau cho 0 |

Nhãn **residual_m = observed_peak_m − forecast_peak_m**. Dự báo cuối bằng forecast_peak_m + residual dự đoán. Ví dụ giả định, hai đỉnh dự báo 1,42 và 1,55 m, thực đo cao nhất 1,60 m thì hai biến liên tục là 1,55 và 0,13 m, nhãn +0,05 m. Chỉ dùng các đại lượng có sẵn trước giờ chốt để xây X.

**Loại khỏi X** — Mực nước và giờ thực đo, nhãn ngập, mã đợt, số dòng bị loại, nguồn báo, tháng, timestamp công bố kết quả và các biến trễ chưa xác minh. Mưa và sai số quá khứ có thể nghiên cứu ở phiên bản sau. Tập này không cần chuỗi mưa để chạy.

## Chia theo lịch ICT năm 2025

| Bước | Ngày đích được xét | Điều kiện bổ sung |
|---|---|---|
| Train chọn mô hình | 01/09–29/09 | Nhãn đã công bố chậm nhất 12:00 ngày 30/09 |
| Khoảng đệm 1 | 30/09 | Loại khi chọn mô hình vì nhãn thường công bố 01/10 |
| Validation | 01/10–30/10 | Chỉ dùng để so sánh trước 12:00 ngày 31/10. Nhãn công bố muộn được ghi riêng |
| Refit | 01/09–30/10, gồm lại 30/09 nếu hợp lệ | Nhãn có sẵn lúc 12:00 ngày 31/10. Fit lại chuẩn hóa trên tập này |
| Khoảng đệm 2 | 31/10 | Loại khỏi refit do mốc phát dự báo đầu tháng 11 |
| Holdout cuối | 01/11–30/11 | Chỉ chấm sau khi lựa chọn đã khóa. Không cập nhật theo từng ngày trong tháng 11 |

Cả hai trạm của cùng ngày luôn thuộc cùng cửa sổ. Đếm theo ngày thay vì tách ngẫu nhiên từng hàng. Khoảng đệm xử lý độ trễ công bố nhãn. Nó không đảm bảo hai đợt triều lân cận độc lập. Báo cáo V1 là đánh giá ngoài thời gian trong một mùa. Khi có định danh đợt đáng tin, nghiên cứu đánh giá tách đợt riêng.

## Chuẩn hóa và đầu ra

- M2/M3 dùng trung bình và độ lệch chuẩn tổng thể từng cột (ddof = 0) của phần được phép fit. Tái dùng đúng giá trị này cho bước chấm. Giữ hệ số chia 1 nếu biến hằng, ghi cảnh báo. Thiếu một trong hai trạm ở tập fit thì dừng so sánh gộp. M0/M1 làm việc trên đơn vị gốc.
- `features/splits.csv` ghi khóa, split, quyền refit, thời điểm chốt và lý do loại. `features/X.parquet` lưu khóa và ba biến chưa chuẩn hóa. `features/targets.parquet` lưu khóa, nhãn, thời điểm nhãn khả dụng, đỉnh thực đo. Tách truy cập nhãn tháng 11 khỏi đường chạy chọn mô hình.
- `features/schema.json` ghi phiên bản, thứ tự, đơn vị, mã trạm, quy tắc chia và hash. Lưu thống kê chuẩn hóa riêng theo từng lần fit ở đầu ra benchmark.

**Nghiệm thu** — Khóa duy nhất, thứ tự cột cố định, không lẫn nhãn vào X, không có dòng thiếu hoặc vô hạn trong ma trận fit. Công bố số mẫu thật từng lần chia, kể cả những mẫu bị cắt vì trễ nhãn. Tập refit là phép dùng lại lịch sử, không cộng vào tổng số quan sát.

**Căn cứ** — [Tách train và preprocessing](https://scikit-learn.org/stable/common_pitfalls.html), [quy ước chuẩn hóa](https://scikit-learn.org/stable/modules/generated/sklearn.preprocessing.StandardScaler.html). Tài liệu scikit-learn dùng để đối chiếu nguyên lý, không thêm dependency.

[← EDA và kiểm tra độ đại diện](02-eda.md) · [Tổng quan](../2026-12-13-didung-canh-bao-mua-trieu-theo-diem.md) · [Các chiến lược dự đoán sai số →](04-strategies.md)
