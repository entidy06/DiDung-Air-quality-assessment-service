# V2 · Bổ sung bản tin cũ và cân bằng bốn cấp mực nước

**Đã duyệt và triển khai ngày 13/12/2026.** Đã chấm mùa 2026 một lần sau khi khóa Ridge α = 100. [Báo cáo V2](../reports/tide-d1-v2/README.md) · [Cách chạy](../../didung-flood-ml/README.md). [Bộ spec V1](2026-12-13-didung-canh-bao-mua-trieu-theo-diem.md) và [kết quả V1](../reports/tide-d1-v1/README.md) giữ nguyên.

## Mục tiêu

Kiểm tra liệu học thêm các đợt triều cao có giúp hiệu chỉnh đỉnh ngày mai tại Phú An và Nhà Bè, đặc biệt ở cấp III. Đích hồi quy vẫn là đỉnh thực đo trừ đỉnh dự báo, tính bằng mét. Cấp thực đo dùng để phân tích, tính trọng số khi huấn luyện và chấm điểm. Không đưa cấp thực đo ngày đích vào đầu vào dự báo.

| Tập V1 | Dưới I | I | II | III | Tổng |
|---|---:|---:|---:|---:|---:|
| [Train tháng 9](../reports/tide-d1-v1/eda/train_summary.csv) | 36 | 6 | 8 | 0 | 50 |
| [Validation tháng 10](../reports/tide-d1-v1/benchmark/validation_metrics.csv) | 16 | 7 | 9 | 15 | 47 |
| [Test tháng 11](../reports/tide-d1-v1/final/metrics.csv) | 1 | 13 | 13 | 23 | 50 |

Ba mẫu ở hai ngày chuyển tập đã được tách riêng trong V1. Học có trọng số không thể tạo ví dụ cấp III khi train chưa có mẫu nào. Chỉ 1 mẫu dưới cấp I trong test V1 cũng khiến điểm riêng của nhóm này rất thiếu ổn định.

## 01 · Nguồn và làm sạch

Ưu tiên cùng mùa tháng 9–11 qua ba năm để giới hạn công thu thập. Với mỗi năm lấy bản tin phát từ 31/08 đến 01/12, gồm hai ngày biên cho dự báo và thực đo. Ghi nhật ký URL, ngày phát, giờ phát, SHA-256, mẫu bố cục, lỗi tải và lỗi đọc. Tận dụng PDF đã có, lưu mới riêng theo năm. Kiểm tra bố cục từng tháng, chỉ đối chiếu nội dung dùng huấn luyện trong giai đoạn đầu.

Đã kiểm tra ví dụ ngày 21/10/2024. [Bản tin 20/10](https://phongchonglutbaotphcm.gov.vn/phocadownload/2024/10-2024/HCMC_TVHN_20241020.pdf) dự báo đỉnh cao nhất 1,55 m tại Phú An và 1,61 m tại Nhà Bè. [Bản tin 22/10](https://phongchonglutbaotphcm.gov.vn/phocadownload/2024/10-2024/HCMC_TVHN_20241022.pdf) ghi thực đo 1,51 m và 1,53 m. Riêng ngày 19/10, số đo trong bản tin 20/10 là 1,64 m và 1,70 m. Cần tìm thêm bản tin phát 18/10 đúng giờ trước khi nhận hai mẫu này.

Bố cục 2024 dùng “Mực nước ngày” thay cho “MỰC NƯỚC THỰC ĐO NGÀY” trong [bộ đọc cũ](../../didung-flood-ml/src/hcm_old_pilot_gauges.py). Nhận diện theo khối số liệu thực đo, ngày, tên sông, trạm và cột đỉnh. Cách ly bảng không xác minh được. Kế thừa [quy tắc ghép và loại mẫu V1](2026-12-13-tide-regression/01-clean-data.md), gồm giờ chốt 12 giờ ngày D−1 và hai đỉnh mỗi phía. Không nội suy nhãn. Chưa xác nhận kho có đủ mọi ngày.

## 02 · EDA và độ phủ

Lập bảng theo trạm, tháng, cấp và nguyên nhân loại. Báo số trạm–ngày, ngày riêng và số đợt liên tiếp có mực nước đạt cấp III ở ít nhất một trạm. Nêu các khoảng thiếu có thể làm đứt chuỗi. Đây là chỉ báo độ phủ, không coi mỗi dòng là một sự kiện độc lập. Kiểm tra ngưỡng từng thời kỳ trước khi gộp. Với ngưỡng 1,40 / 1,50 / 1,60 m, giá trị bằng mốc được xếp vào cấp cao hơn.

## 03 · Chia tập và đặc trưng

| Tập V2 | Ngày đích dự kiến | Cách dùng |
|---|---|---|
| Train | 01/09–30/11/2024 | Học tham số và chuẩn hóa |
| Validation | 01/09–30/11/2025 | Dùng lại cả mùa đã xem ở V1 để chọn mô hình và α |
| Test | 01/09–30/11/2026 | Khóa thời gian ngay từ đầu, chấm một lần sau khi chọn mô hình |

Tối đa 182 trạm–ngày mỗi mùa trước làm sạch. Giữ hai trạm cùng ngày trong một tập. Kiểm tra giờ nhãn khả dụng trước lần dự báo đầu tiên của giai đoạn sau. Dùng lại ba biến V1. Các cửa sổ cùng mùa giúp so sánh theo năm nhưng không đảm bảo tỷ lệ cấp giống nhau. Tránh chia ngẫu nhiên vì các ngày gần nhau có thể cùng một đợt triều, theo [hướng dẫn đánh giá chuỗi thời gian](https://scikit-learn.org/stable/modules/cross_validation.html#cross-validation-of-time-series-data).

## 04 · Cân bằng khi huấn luyện

Giữ các đối chứng V1 và thêm Ridge có trọng số. Khi có đủ bốn nhóm, dòng thuộc cấp g có trọng số n / (4 × n_g), trong đó n và n_g chỉ lấy từ tập đang fit. Tổng trọng số của mỗi cấp bằng 25% tổng trọng số. Giữ chuẩn hóa X trên tập đang fit như V1, tối thiểu hóa tổng bình phương sai số có trọng số cộng α nhân bình phương chuẩn hệ số, không phạt hệ số tự do. Tính lại trọng số khi huấn luyện lại trên train + validation.

Nếu train thiếu cấp, báo chưa đủ điều kiện chạy nhánh cân bằng và đề xuất mở rộng lịch sử trước khi chấm test. Nhóm rất ít mẫu có thể bị khuếch đại nhiễu. Báo số mẫu và trọng số thực tế, giữ cả Ridge thông thường để đo ảnh hưởng.

## 05 · Benchmark và chọn phương pháp

Giữ raw, trung vị theo trạm, OLS và Ridge với lưới α V1. Thêm Ridge có trọng số với cùng lưới. So trên toàn bộ mẫu validation, không nhân bản hay loại bớt theo cấp. Tính MAE tự nhiên, MAE từng cấp, MAE cân bằng bằng trung bình cộng bốn MAE, RMSE, sai lệch có dấu, số bỏ sót và báo dư cấp III. Báo riêng theo trạm và gộp. Nếu thiếu cấp thì để trống điểm cân bằng bốn cấp và nêu lý do.

Chỉ xét ứng viên giảm MAE tự nhiên và MAE cân bằng so với bản tin, không tăng MAE ở từng trạm hay bỏ sót cấp III. Trong số đạt, ưu tiên MAE cân bằng thấp nhất, rồi MAE tự nhiên, RMSE, thứ tự phương pháp nêu trên và α lớn hơn. Thiếu căn cứ hoặc không đạt thì giữ raw. Khóa quyết định, cấu hình và hash trước khi xem phân bố nhãn test.

## 06 · Đánh giá cuối và bàn giao

Huấn luyện lại trên hai mùa đầu. Chấm test trên tất cả các khóa hợp lệ, báo hai cách tính MAE cùng phân bố thật. So ứng viên đã khóa với raw theo cùng điều kiện ở mục 05. Nếu thiếu cấp hoặc ứng viên không đạt, giữ raw. Không dời ranh giới để làm đẹp phân bố sau khi mở test. Nếu kho 2026 không đủ để đánh giá, báo giới hạn và dành kỳ độc lập tiếp theo cho lần kiểm chứng mới.

Tách đầu ra V2 khỏi V1, gồm nhật ký nguồn, dữ liệu sạch, EDA, phân tập, trọng số, dự báo từng dòng, bảng điểm, quyết định và JSON. Có thể trở về V1 bằng cách chọn lại bộ dữ liệu và kết quả cũ. Ngoài phạm vi gồm dự đoán ngập đường, thay đổi ứng dụng, cơ sở dữ liệu và tích hợp nguồn trực tuyến khi vận hành.

**Đã duyệt** — Thu thập theo ba mùa trên, giữ phân bố tự nhiên và cân bằng đóng góp từng cấp bằng trọng số cùng MAE cân bằng. Chi tiết đối chiếu được chốt trước khi mở test. Mỗi họ mô hình chỉ đưa một cấu hình sang so sánh, ưu tiên cấu hình đạt tiêu chí theo thứ tự mục 05. Họ không đạt chỉ dùng cấu hình xếp đầu để tham khảo. Không thay đổi ứng viên đã chọn sau khi chấm test.

**Đối chiếu sau thu thập** — Đã xác minh 279 bản tin. Bản phát 08:59 ngày 18/10/2024 có dự báo hợp lệ cho cả hai trạm ngày 19/10. Nhật ký tên tệp và SHA-256 nằm trong [danh mục 2024](../reports/tide-d1-v2/train/sources.csv), [2025](../reports/tide-d1-v2/validation/sources.csv) và [2026](../reports/tide-d1-v2/test/sources.csv).
