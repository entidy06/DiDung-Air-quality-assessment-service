# DiDung · Có nên hiệu chỉnh đỉnh triều ngày mai?

**Giữ bản tin gốc cho V1.** Trên 47 mẫu tháng 10/2025, cả trung vị, OLS và Ridge đều làm tăng sai số tuyệt đối trung bình (MAE) và bỏ sót nhiều trường hợp báo động III hơn. Đã khóa quyết định này trước khi chấm 50 mẫu tháng 11/2025. Đây là đánh giá ngoại tuyến tại hai trạm Phú An và Nhà Bè.

[Đặc tả 6 module](../../specs/2026-12-13-didung-canh-bao-mua-trieu-theo-diem.md) · [Hướng dẫn chạy](../../../didung-flood-ml/README.md) · [Số liệu từng trạm](final/report.md) · [Dự báo từng dòng](final/predictions.csv) · [Mô hình JSON](final/model.json)

## 1. Mẫu nào được đưa vào đánh giá?

Mỗi mẫu là một trạm và một ngày đích D. Lấy dự báo phát ngày D−1 đến 12 giờ trưa giờ Việt Nam, đối chiếu với số đo công bố sau ngày D. Mỗi phía phải có đúng hai đỉnh để lấy giá trị cao nhất trong ngày. Giờ in trên bản tin đại diện cho thời điểm có dữ liệu. Chưa xác minh được độ trễ đăng web.

Từ **182 cặp trạm–ngày**, giữ **150** trên 77 ngày. Loại 21 cặp do số đỉnh, 8 do thiếu dự báo đúng ngày D−1 và 3 do thiếu thực đo. Quy tắc hai đỉnh có thể loại cả ngày hợp lệ chỉ có một đỉnh. [Nhật ký 182 cặp](clean/key_audit.csv) · [Chất lượng theo trạm và tháng](clean/quality.json)

| Giai đoạn năm 2025 | Mẫu | Cách dùng |
|---|---:|---|
| 01–29/09 | 50 | Khám phá dữ liệu và huấn luyện |
| 30/09 | 2 | Để riêng khi chọn phương pháp. Đã đủ nhãn khi huấn luyện lại trước tháng 11 |
| 01–30/10 | 47 | Chọn phương pháp và α của Ridge |
| 31/10 | 1 | Chưa có nhãn lúc chốt dự báo ngày 01/11 |
| 01–30/11 | 50 | Đánh giá cuối trên 26 ngày sau khi khóa lựa chọn |

## 2. Mô hình học gì?

[EDA tháng 9 và hai biểu đồ](eda/eda.md) cho thấy 25 mẫu mỗi trạm, đỉnh thực đo cao nhất 1,54 m. Không có mẫu nào đạt báo động III trong tập huấn luyện ban đầu. Sai số có dấu trung bình (thực đo trừ dự báo) chuyển từ −1,90 cm trong tập huấn luyện sang +2,26 cm trong tập chọn phương pháp. Hiệu chỉnh giảm theo xu hướng tháng 9 có thể làm trầm trọng thêm việc dự báo thấp vào tháng 10.

Ba biến gồm đỉnh dự báo cao nhất, mã trạm (Phú An 0, Nhà Bè 1) và chênh lệch hai đỉnh dự báo. Nhãn là đỉnh thực đo trừ đỉnh dự báo, tính bằng mét. OLS và Ridge học hệ số chuẩn hóa từ phần được phép huấn luyện. Cộng phần dư dự đoán vào bản tin một lần. Không tự gán nhãn ngập cho đường.

## 3. Kết quả và lý do giữ bản tin

Chọn theo MAE gộp thấp hơn bản tin gốc, đồng thời MAE từng trạm và số lần bỏ sót cấp III không được tăng. Một lần bỏ sót là một trạm–ngày có thực đo từ 1,60 m nhưng dự báo dưới 1,60 m, theo [ngưỡng trong bản tin thủy văn TP.HCM](https://phongchonglutbaotphcm.gov.vn/phocadownload/2025/10-2025/HCMC_TVHN_20251023%20%281%29.pdf). Dùng giá trị trước khi làm tròn.

| Phương pháp | MAE T10 (cm) | Bỏ sót III T10 | MAE T11 (cm) | RMSE T11 (cm) | Bỏ sót III T11 |
|---|---:|---:|---:|---:|---:|
| **Bản tin gốc** | **6,30** | **5/15** | 4,82 | 6,36 | 5/23 |
| Trung vị theo trạm | 7,02 | 9/15 | 4,82 | 6,43 | 5/23 |
| OLS | 7,85 | 13/15 | **4,27** | 6,02 | 6/23 |
| Ridge, α = 100 | 6,93 | 12/15 | 4,49 | 6,07 | 5/23 |

Sau khi khóa lựa chọn, huấn luyện lại các phương pháp trên 99 mẫu có nhãn khả dụng trước 12 giờ ngày 31/10. Trong tháng 11, OLS giảm MAE 11,44% so với bản tin nhưng bỏ sót thêm một trường hợp. Ridge giảm MAE 6,77% và giữ số lần bỏ sót. Các số này dùng để đối chiếu. Đổi mô hình theo tháng 11 sẽ làm mất tính độc lập của kỳ đánh giá.

**Ví dụ tại Nhà Bè ngày 15/11/2025.** Bản tin dự báo 1,67 m, thực đo 1,61 m. OLS hạ dự báo xuống 1,5956 m. Sai số tuyệt đối giảm từ 6 cm xuống khoảng 1,44 cm, nhưng kết quả rơi xuống dưới ngưỡng cấp III. Xem [dự báo theo ngày](final/predictions.csv) với station_id = nha_be và target_date = 2025-11-15.

[Đủ tám cấu hình tháng 10](benchmark/validation_metrics.csv) · [Quyết định đã khóa](benchmark/selection.json) · [Chỉ số tháng 11](final/metrics.csv)

## 4. Tốc độ và khả năng tái lập

Trên CPU i5-11400H, OpenBLAS một luồng, đo 100 lần sau khi làm nóng. Trung vị huấn luyện 50 mẫu là 0,022 ms cho trung vị theo trạm, 0,036 ms cho OLS và 0,040 ms cho Ridge α = 100. Ridge mất khoảng 0,0042 ms để dự đoán cả 47 mẫu. Các số này loại thời gian đọc dữ liệu và tạo báo cáo. Chênh lệch tốc độ nhỏ trên tập này. Hạn chế lớn hơn là thiếu các đợt triều cao độc lập. [Thời gian và phân vị 95](benchmark/timing.csv)

- Lượt didung_d1_v1 ngày 13/12/2026 dùng Python 3.12.16, NumPy 2.5.5, pandas 3.1.2, PyArrow 26.0.1 và Matplotlib 3.11.2. [Phiên bản và SHA-256 của mã, dữ liệu](manifest.json)
- Khóa lựa chọn lúc 16:31:20, mở tháng 11 lúc 16:31:25 giờ Việt Nam. [Mã kiểm tra quyết định](selection.sha256) · [Dấu mở tháng 11](holdout_opened.json) · [Thông tin lần chấm](final/run.json)
- [JSON](final/model.json) giữ raw với hiệu chỉnh 0 m và lưu riêng ba phương pháp nghiên cứu trong research_models. [Đối chiếu khi nạp lại](final/roundtrip.json) cho sai lệch tối đa 0 m trên 99 dòng huấn luyện lại ở cả bốn phương pháp.
- Đầu ra đầy đủ trên máy nằm ở [thư mục lần chạy](../../../didung-flood-ml/reports/tide_regression/didung_d1_v1/), được Git bỏ qua. Khi chạy lại, dùng tên mới và ghi rõ tháng 11 đã được xem.

## 5. Phạm vi áp dụng

Kết quả mô tả độ cao đỉnh lớn nhất trong ngày tại hai trạm trong một mùa. Hai trạm và các ngày gần nhau có thể cùng một đợt triều. Chưa có căn cứ để suy ra giờ ngập, độ sâu hay xác suất ngập trên một con đường. Bước tiếp theo nên bổ sung các đợt triều cao ở kỳ khác, giữ riêng một kỳ mới và kiểm tra lại số lần bỏ sót trước khi cân nhắc tích hợp.

Tham khảo cách giải [OLS bằng NumPy](https://numpy.org/doc/stable/reference/generated/numpy.linalg.lstsq.html), [phân rã Cholesky](https://numpy.org/doc/stable/reference/generated/numpy.linalg.cholesky.html), [hàm mục tiêu Ridge](https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.Ridge.html) và [tránh rò rỉ dữ liệu](https://scikit-learn.org/stable/common_pitfalls.html).
