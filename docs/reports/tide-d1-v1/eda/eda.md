# EDA · Dự báo đỉnh ngày mai

## 1. Độ phủ 01/09–30/11/2025

[Lịch theo trạm](coverage.csv) có 73 ngày đủ hai trạm, 4 ngày chỉ một trạm và 14 ngày không có cặp đạt.
Chỉ giữ đủ hai đỉnh mỗi phía có thể bỏ cả ngày hợp lệ một đỉnh. Giữ lý do từng khóa trong [audit](../clean/key_audit.csv).

## 2. Đỉnh dự báo và thực đo trên train 01–29/09/2025

50 khóa trên 25 ngày. Thực đo từ 0.90 đến 1.54 m. Hai trạm cùng ngày có thể phụ thuộc nhau. Không nội suy qua các khoảng trống.

![Đỉnh triều](figures/peaks.png)

## 3. Phân bố sai số theo cm

| Trạm | n | Trung bình | Q1 | Trung vị | Q3 | MAE | RMSE |
|---|---:|---:|---:|---:|---:|---:|---:|
| Nhà Bè | 25 | -1.92 | -7.00 | 0.00 | 3.00 | 6.64 | 8.38 |
| Phú An | 25 | -1.88 | -9.00 | -4.00 | 4.00 | 8.12 | 10.07 |

Sai số dương nghĩa là dự báo thấp. Sai số trung bình gộp -1.90 cm. So sánh M1 theo trạm để kiểm tra liệu sai lệch có ổn định ngoài tháng 9.

## 4. Đầu vào và sai số

![Hai đặc trưng](figures/inputs.png)

- Nhà Bè có tương quan Pearson giữa sai số và đỉnh dự báo -0.10, với chênh hai đỉnh -0.10.
- Phú An có tương quan Pearson giữa sai số và đỉnh dự báo -0.17, với chênh hai đỉnh -0.24.

Tương quan trên mẫu nhỏ chỉ mô tả tập train. Giữ ba biến đã chọn để chấm ngoài thời gian.

## 5. Số ngày theo cấp tại trạm

| Trạm | Dưới I | I | II | III |
|---|---:|---:|---:|---:|
| Nhà Bè | 17 | 4 | 4 | 0 |
| Phú An | 19 | 2 | 4 | 0 |

Tổng số khóa đạt 1,60 m trở lên là 0. Khả năng hiệu chỉnh ở mức cao cần đối chiếu riêng ngoài train. Chỉ kết luận trong kỳ quan sát, không quy đổi mực nước trạm thành độ ngập đường.

[Bảng thống kê chi tiết](train_summary.csv)
