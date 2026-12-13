# Hiệu chỉnh đỉnh triều ngày mai · Phú An và Nhà Bè

Validation chọn **raw**. Kết luận ngoại tuyến **raw** vì không phương pháp nào đạt điều kiện validation. Ridge dùng α = 100.0. Sai số dương nghĩa là dự báo thấp.

## Validation 01–30/10/2025

| Phương pháp | Trạm | n | MAE cm | RMSE cm | Bias cm | So với gốc | Bỏ sót III |
|---|---|---:|---:|---:|---:|---:|---:|
| raw | all | 47 | 6.298 | 8.290 | +2.255 | +0.00% | 5/15 |
| raw | phu_an | 23 | 5.957 | 7.732 | +2.217 | +0.00% | 2/7 |
| raw | nha_be | 24 | 6.625 | 8.792 | +2.292 | +0.00% | 3/8 |
| median | all | 47 | 7.021 | 9.232 | +4.213 | -11.49% | 9/15 |
| median | phu_an | 23 | 7.435 | 9.671 | +6.217 | -24.82% | 6/7 |
| median | nha_be | 24 | 6.625 | 8.792 | +2.292 | +0.00% | 3/8 |
| ols | all | 47 | 7.854 | 10.279 | +6.745 | -24.70% | 13/15 |
| ols | phu_an | 23 | 7.651 | 10.107 | +6.972 | -28.46% | 7/7 |
| ols | nha_be | 24 | 8.048 | 10.442 | +6.527 | -21.47% | 6/8 |
| ridge-100.0 | all | 47 | 6.928 | 9.229 | +4.968 | -10.00% | 12/15 |
| ridge-100.0 | phu_an | 23 | 6.494 | 8.789 | +4.972 | -9.02% | 6/7 |
| ridge-100.0 | nha_be | 24 | 7.343 | 9.631 | +4.965 | -10.84% | 6/8 |

[Toàn bộ lưới validation](../benchmark/validation_metrics.csv) · [Quyết định đã khóa](../benchmark/selection.json)

## Đánh giá cuối 01–30/11/2025

Refit trên 99 dòng. Chỉ so phương pháp đã khóa với bản tin gốc để quyết định. Các phương pháp khác được ghi nhận để đối chiếu, không chọn lại.

| Phương pháp | Trạm | n | MAE cm | RMSE cm | Bias cm | So với gốc | Bỏ sót III |
|---|---|---:|---:|---:|---:|---:|---:|
| raw | all | 50 | 4.820 | 6.364 | +0.180 | +0.00% | 5/23 |
| raw | phu_an | 26 | 4.731 | 6.382 | +0.346 | +0.00% | 3/12 |
| raw | nha_be | 24 | 4.917 | 6.344 | +0.000 | +0.00% | 2/11 |
| median | all | 50 | 4.820 | 6.433 | +0.700 | +0.00% | 5/23 |
| median | phu_an | 26 | 4.731 | 6.513 | +1.346 | +0.00% | 3/12 |
| median | nha_be | 24 | 4.917 | 6.344 | +0.000 | +0.00% | 2/11 |
| ols | all | 50 | 4.269 | 6.016 | +1.508 | +11.44% | 6/23 |
| ols | phu_an | 26 | 4.321 | 6.392 | +1.914 | +8.66% | 3/12 |
| ols | nha_be | 24 | 4.212 | 5.579 | +1.069 | +14.33% | 3/11 |
| ridge-100.0 | all | 50 | 4.494 | 6.073 | +0.592 | +6.77% | 5/23 |
| ridge-100.0 | phu_an | 26 | 4.448 | 6.231 | +0.862 | +5.98% | 3/12 |
| ridge-100.0 | nha_be | 24 | 4.543 | 5.896 | +0.300 | +7.60% | 2/11 |

## Thời gian CPU trên validation, mili giây mỗi lô

| Cấu hình | Fit trung vị | Fit P95 | Predict trung vị | Predict P95 |
|---|---:|---:|---:|---:|
| raw | — | — | 0.000244 | 0.000295 |
| median | 0.021892 | 0.025278 | 0.001511 | 0.001768 |
| ols | 0.036336 | 0.041033 | 0.004807 | 0.005172 |
| ridge-0.01 | 0.041129 | 0.046782 | 0.004253 | 0.004529 |
| ridge-0.1 | 0.040706 | 0.055278 | 0.004257 | 0.004812 |
| ridge-1.0 | 0.040353 | 0.047967 | 0.004200 | 0.004480 |
| ridge-10.0 | 0.040355 | 0.045291 | 0.004221 | 0.004458 |
| ridge-100.0 | 0.039987 | 0.042694 | 0.004174 | 0.004289 |

Mỗi cấu hình đo 100 lần sau một lần làm nóng. Không cộng thời gian đọc tệp và EDA. Sai lệch lớn nhất khi đọc lại JSON trên tập refit là 0 m.

## Giới hạn

Hai trạm, một mùa và chỉ ngày có đủ hai đỉnh mỗi phía. Giờ in trên bản tin là đại diện cho thời điểm khả dụng. Các ngày lân cận có thể cùng đợt triều. Không suy ra độ sâu ngập, giờ ngập hoặc xác suất đường bị ngập từ kết quả này.

Tái lập theo README của didung-flood-ml với run ID mới. Run gốc didung_d1_v1. [EDA](../eda/eda.md) · [Đầu vào](../manifest.json) · [Kết quả từng dòng](predictions.csv)
