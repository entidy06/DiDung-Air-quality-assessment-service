# DiDung V2 · Hiệu chỉnh đỉnh triều ngày mai tại Phú An và Nhà Bè

**Ridge α = 100 đạt các tiêu chí đã duyệt.** Trên 161 mẫu mùa 2026, MAE giảm 1,15% và Balanced MAE giảm 1,87% so với bản tin. Lợi ích tuyệt đối chỉ khoảng 0,58 mm về MAE. Cả hai cách vẫn bỏ sót 6/28 mẫu cấp III. Giữ Ridge làm ứng viên nghiên cứu ngoại tuyến. Chưa có kết luận về độ tin cậy của cảnh báo ngập trên đường.

[Spec V2](../../specs/2026-12-13-tide-regression-v2.md) · [Hướng dẫn chạy](../../../didung-flood-ml/README.md) · [Mô hình JSON](final/model.json) · [Dự báo từng dòng](final/predictions.csv)

## 1. Làm sạch và EDA

Đủ 279 bản tin phát từ 31/08 đến 01/12 của ba năm, 93 tệp mỗi năm. Dùng lại 93 tệp 2025 và tải 186 tệp hai mùa còn lại. Đọc hai kiểu tiêu đề thực đo, kiểm tra ngày, tên trạm và sông, mốc 1,40 / 1,50 / 1,60 m và thứ tự đỉnh, chân. Xem [bản tin 20/10/2024](https://phongchonglutbaotphcm.gov.vn/phocadownload/2024/10-2024/HCMC_TVHN_20241020.pdf) và [bản tin 10/11/2026](https://www.phongchonglutbaotphcm.gov.vn/phocadownload/2026/11-2026/HCMC_TVHN_20261110.pdf).

Mỗi mẫu là một trạm và một ngày D. Dự báo lấy từ bản tin phát ngày D−1 trước hoặc đúng 12 giờ Việt Nam. Thực đo lấy từ bản tin công bố sau ngày D. Chỉ giữ ngày có đúng hai đỉnh khác giờ ở mỗi phía. Từ 546 khóa, giữ 477, loại 57 do số đỉnh, 11 thiếu quan trắc hợp lệ và 1 thiếu dự báo đúng hạn. Ngày một đỉnh thật có thể bị loại. Giờ phát in trên bản tin đại diện cho thời điểm có thể sử dụng.

| Tập, tháng 9–11 | Ngày có mẫu | Trạm–ngày | Dưới I | I | II | III | Ngày đạt III | Chuỗi ngày đạt III |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| [Train 2024](train/eda.json) | 81 | 158 | 65 | 36 | 33 | 24 | 14 | 4 |
| [Validation 2025](validation/eda.json) | 81 | 158 | 57 | 27 | 34 | 40 | 21 | 5 |
| [Test 2026](test/eda.json) | 84 | 161 | 67 | 28 | 38 | 28 | 16 | 6 |

Chuỗi cấp III là các ngày liên tiếp có ít nhất một trạm đạt 1,60 m. Ngày thiếu có thể làm đứt chuỗi. Hai trạm cùng ngày có thể chịu ảnh hưởng từ cùng một đợt. Trong ba mùa lần lượt có 10, 10 và 7 ngày thiếu cả hai trạm. Không suy ra 477 sự kiện độc lập.

| Năm | Bản tin và mã băm | Trạng thái 182 khóa | Số mẫu và MAE theo trạm, tháng, cấp | Lịch và chuỗi cấp III |
|---|---|---|---|---|
| 2024 | [Nguồn](train/sources.csv) | [Nhật ký](train/key_audit.csv) | [EDA](train/grades_by_month.csv) | [Lịch](train/coverage.csv) |
| 2025 | [Nguồn](validation/sources.csv) | [Nhật ký](validation/key_audit.csv) | [EDA](validation/grades_by_month.csv) | [Lịch](validation/coverage.csv) |
| 2026 | [Nguồn](test/sources.csv) | [Nhật ký](test/key_audit.csv) | [EDA](test/grades_by_month.csv) | [Lịch](test/coverage.csv) |

Đối chiếu với V1 cho thấy cả 150 khóa cũ năm 2025 đều khớp hai đỉnh dự báo và cực đại thực đo. V2 khôi phục thêm tám khóa tại hai trạm vào 06/10, 17/10, 23/11 và 28/11 nhờ đọc trực tiếp các PDF tên khác mẫu chuẩn. So sánh cải thiện trong báo cáo luôn dùng bản tin trên cùng tập V2. Hai phiên bản khác kỳ đánh giá nên không so trực tiếp MAE cuối để quy tác dụng cho việc tăng dữ liệu.

## 2. Đặc trưng và trọng số

Dự đoán phần dư bằng ba biến đã có lúc chốt gồm đỉnh dự báo cao nhất, mã trạm (0 Phú An, 1 Nhà Bè) và khoảng chênh hai đỉnh dự báo. Cộng phần dư vào bản tin theo mét. Cấp thực đo chỉ dùng khi học trọng số và đánh giá.

Trên train, trọng số một mẫu lần lượt là 0,608 / 1,097 / 1,197 / 1,646 theo thứ tự bốn cấp. Mỗi cấp có tổng trọng số 39,5. Khi huấn luyện lại trên 316 mẫu, tính lại trọng số từ hai mùa, mỗi cấp có tổng 79. Giữ toàn bộ phân bố tự nhiên khi chấm. Balanced MAE là trung bình cộng MAE của bốn cấp. [Trọng số train](benchmark/weight_summary.csv) · [Trọng số khi huấn luyện lại](final/weight_summary.csv)

## 3. Chọn phương pháp trên năm 2025

| Phương pháp | MAE (cm) | Balanced MAE (cm) | Bỏ sót III | Kết luận |
|---|---:|---:|---:|---|
| Bản tin | 6,209 | 5,959 | 10/40 | Mốc đối chiếu |
| Trung vị | 6,184 | 5,943 | 10/40 | Đạt |
| OLS | 6,093 | 5,789 | 12/40 | Bỏ sót tăng |
| Ridge α = 10 | 6,079 | 5,780 | 12/40 | Bỏ sót tăng |
| **Ridge α = 100** | **6,080** | **5,804** | **10/40** | **Được chọn** |
| Weighted Ridge α = 100 | 6,202 | 5,887 | 8/40 | Đạt |

Ridge α = 100 có Balanced MAE thấp nhất trong các cấu hình giảm cả hai sai số, không tăng MAE ở bất kỳ trạm nào và không tăng số lần bỏ sót III. Weighted Ridge α = 100 bỏ sót ít hơn nhưng xếp sau theo tiêu chí đã duyệt. Trong lượt sơ bộ, phần chọn cấu hình đối chiếu của từng họ chưa ưu tiên cấu hình hợp lệ. Đã sửa trước khi mở test. Cả 13 cấu hình cho số liệu validation y hệt trước và sau sửa, quyết định chính giữ nguyên.

[Đủ 13 cấu hình và lý do loại](benchmark/metrics.csv) · [Thời gian](benchmark/timing.csv) · [Quyết định đã khóa](selection.json)

Trên CPU i5-11400H với OpenBLAS một luồng, trung vị 100 lần fit 158 mẫu khoảng 0,041 ms cho Ridge và 0,105 ms cho Weighted Ridge ở α = 100. Thời gian không bao gồm đọc PDF và tạo báo cáo.

## 4. Đánh giá một lần trên năm 2026

| Phương pháp | MAE (cm) | Balanced MAE (cm) | RMSE (cm) | MAE cấp III (cm) | Bỏ sót III | Báo dư III |
|---|---:|---:|---:|---:|---:|---:|
| Bản tin | 5,025 | 5,100 | 6,401 | 4,821 | 6/28 | 12/133 |
| Trung vị | 4,969 | 5,062 | 6,396 | 5,000 | 6/28 | 11/133 |
| OLS | 4,936 | 4,960 | 6,097 | 4,656 | 6/28 | 10/133 |
| **Ridge α = 100** | **4,967** | **5,004** | **6,146** | **4,682** | **6/28** | **11/133** |
| Weighted Ridge α = 100 | 5,162 | 5,129 | 6,299 | 4,535 | 6/28 | 12/133 |

Ridge giảm MAE từ 4,595 xuống 4,588 cm tại Phú An và từ 5,439 xuống 5,332 cm tại Nhà Bè. Mức giảm tập trung ở Nhà Bè. Sai số có dấu trung bình (thực đo trừ dự báo) chuyển từ −0,416 thành −1,102 cm, tức Ridge có xu hướng dự báo cao hơn thực tế nhiều hơn bản tin.

Weighted Ridge tốt nhất về MAE riêng cấp III nhưng MAE dưới cấp I tăng từ 4,776 lên 5,250 cm. OLS có MAE chung thấp nhất trên test nhưng bị loại ở validation. Không chọn lại mô hình theo test. Chỉ một mùa kiểm chứng độc lập, mức cải thiện nhỏ và chưa giảm số lần bỏ sót. Cần một mùa mới trước khi kết luận khả năng áp dụng rộng hơn.

[Chi tiết từng trạm và cấp](final/metrics.csv) · [Hệ số xuất ra](final/model.json) · [Kiểm tra nạp lại](final/roundtrip.json)

## 5. Truy vết

Lượt three_seasons_v2 khóa lúc 16:57:12 và mở test lúc 16:57:17 ngày 13/12/2026 theo giờ Việt Nam. Tệp JSON nạp lại khớp đầu ra của năm phương pháp trên toàn bộ 316 mẫu refit, sai lệch tối đa 0 m. [Môi trường và SHA-256](manifest.json) · [Dấu mở test](holdout_opened.json) · [Mã băm đầu ra](completed.json) · [Thư mục đầy đủ trên máy](../../../didung-flood-ml/reports/tide_regression_v2/three_seasons_v2/)

Tham khảo [Requests](https://requests.readthedocs.io/en/latest/user/quickstart/), [pdftotext](https://manpages.debian.org/bookworm/poppler-utils/pdftotext.1.en.html), [pandas](https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.groupby.html), [NumPy average](https://numpy.org/doc/stable/reference/generated/numpy.average.html), [trọng số theo tần suất](https://scikit-learn.org/stable/modules/generated/sklearn.utils.class_weight.compute_sample_weight.html) và [hàm mục tiêu Ridge](https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.Ridge.html). V2 dùng NumPy, không thêm dependency.
