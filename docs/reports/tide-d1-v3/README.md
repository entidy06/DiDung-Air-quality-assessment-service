# DiDung V3 · Đặc trưng mới có cải thiện dự báo đỉnh triều?

**Giữ Ridge α = 100 với ba biến V2, huấn luyện lại trên 477 mẫu.** Cả bảy cấu hình bổ sung đều không vượt qua tiêu chí lựa chọn trên sáu fold. Trên tập giữ riêng 02–12/12/2026, mức giảm MAE gộp chỉ 0,23 mm, trong khi sai số tại Nhà Bè tăng. Chưa có bằng chứng để thay thế bản tin trong ứng dụng.

[Spec V3](../../specs/2026-12-13-tide-regression-v3.md) · [Hướng dẫn tái lập](../../../didung-flood-ml/README.md) · [Model cuối](refit/model.json) · [Dự báo tháng 12](test/predictions.csv)

## 1. Dữ liệu và EDA

Dùng lại 477 trạm–ngày từ [V2](../tide-d1-v2/README.md), gồm 158 mẫu 2024, 158 mẫu 2025 và 161 mẫu 2026. Đối chiếu 279 PDF với mã băm gốc. Lúc 12 giờ ngày D−1 chỉ dùng thông tin đã công bố. Giờ phát in trên bản tin đại diện cho thời điểm nguồn khả dụng. Chưa kiểm chứng độ trễ đăng web.

| Nhóm | Hai biến bổ sung | Số mẫu thiếu từng biến trên 477 |
|---|---|---|
| A | Sai số D−2 và trung bình D−2 đến D−4 tại cùng trạm | 67 và 147 |
| B | Đổi đỉnh giữa hai ngày cùng bản tin và chỉnh dự báo cùng ngày giữa hai phiên | 24 và 7 |
| C | Mưa Nhà Bè 24 và 72 giờ kết thúc lúc 07:00 D−1 | 2 và 14 |
| D | Sin và cos theo chu kỳ gần đúng 14,765 ngày | 0 và 0 |

Các nhóm A, B, C có cờ thiếu cho từng biến. Điền trung vị và chuẩn hóa riêng trong tập fit của từng fold. Cấu hình đầy đủ có 17 cột. Không xóa dòng vì thiếu biến. Mưa Nhà Bè được dùng chung cho hai trạm, không đại diện cho phép đo mưa tại Phú An. Bản tin [09/10/2025](https://www.phongchonglutbaotphcm.gov.vn/phocadownload/2025/10-2025/HCMC_TVHN_20251009.pdf) để trống số đo mưa Nhà Bè. Bộ đọc giữ giá trị thiếu, đồng thời xử lý bố cục xuống dòng khác của năm 2026.

![Sai số từng ngày và sai số đã biết của D−2 trên lịch sử ban đầu](data/lag.png)

Trên 158 mẫu năm 2024, tương quan Pearson giữa sai số ngày đích và sai số D−2 khoảng 0,028. Tương quan với thay đổi đỉnh theo ngày khoảng −0,294. Các chỉ số này chỉ mô tả lịch sử ban đầu. Khoảng trống trên hình là ngày thiếu dữ liệu.

![Sai số theo nhóm mưa đã đo, tập 2024](data/rain.png)

Phân bố sai số giữa các nhóm mưa chồng lấn. Trong tập 2024 không có mẫu thiếu mưa 24 giờ. Nhóm mưa trên 10 mm chỉ có 18 mẫu tại Phú An và 19 mẫu tại Nhà Bè.

[Độ phủ theo tháng và trạm](benchmark/coverage.csv) · [Thống kê train](data/train_summary.csv) · [Tương quan](data/train_correlations.csv) · [Điểm khi thiếu biến](benchmark/missing_scores.csv)

## 2. Chọn bộ biến bằng sáu fold

Mỗi tháng chỉ học từ các dòng có nhãn đã công bố trước hoặc đúng giờ chốt đầu kỳ. Hai trạm cùng ngày ở cùng phía. Mỗi cấu hình tạo 319 dự báo ngoài mẫu trên 165 ngày. Tổng cộng 48 lượt fit Ridge và 6 lượt đối chiếu bản tin, tương ứng 2.871 dự báo. Chỉ fold 1 và 4 dùng đúng lịch sử huấn luyện ban đầu của V2. Sai lệch khi [đối chiếu với V2](benchmark/reconciliation.csv) tối đa 2,23 × 10⁻¹⁶ m.

| Tháng | Mẫu fit | Mẫu chấm | MAE bản tin (cm) | MAE Ridge ba biến (cm) | Bỏ sót III của Ridge |
|---|---:|---:|---:|---:|---:|
| 09/2025 | 158 | 52 | 7,654 | 7,655 | Không có mẫu III |
| 10/2025 | 208 | 52 | 6,077 | 6,019 | 7/15 |
| 11/2025 | 261 | 54 | 4,944 | 4,660 | 5/25 |
| 09/2026 | 316 | 54 | 4,907 | 4,823 | 4/6 |
| 10/2026 | 368 | 52 | 4,962 | 5,097 | 0/16 |
| 11/2026 | 420 | 55 | 5,200 | 4,925 | 2/6 |

Balanced MAE gộp là trung bình của bốn MAE tính theo cấp thực đo từ 319 dòng. Trên tháng thiếu cấp, để trống chỉ số tháng. Cột độ lệch chuẩn mô tả sáu MAE tháng, không phải khoảng tin cậy.

| Cấu hình | MAE gộp (cm) | Balanced MAE (cm) | Độ lệch chuẩn MAE tháng (cm) | Bỏ sót III / 68 | Báo dư III / 251 |
|---|---:|---:|---:|---:|---:|
| Bản tin | 5,611 | 5,493 | 0,993 | 16 | 14 |
| **Ridge ba biến V2** | **5,514** | **5,365** | 1,046 | 18 | 12 |
| A | 5,526 | 5,398 | 0,967 | 16 | 12 |
| B | 5,580 | 5,471 | 0,788 | 17 | 12 |
| C | 5,637 | 5,511 | 1,062 | 20 | 12 |
| D | 5,632 | 5,524 | 0,887 | 20 | 11 |
| A+B | 5,577 | 5,473 | 0,756 | 17 | 11 |
| A+B+D | 5,651 | 5,556 | 0,766 | 17 | 11 |
| A+B+C+D | 5,829 | 5,751 | 0,804 | 17 | 12 |

**Vì sao giữ ba biến?** Mọi cấu hình mới đều có MAE và Balanced MAE cao hơn Ridge ba biến. Nhóm A giảm hai trường hợp bỏ sót so với Ridge nhưng làm tăng MAE ở cả hai trạm. Quy tắc đã duyệt yêu cầu cải thiện cả hai chỉ số, không tăng MAE theo trạm và không tăng bỏ sót III so với từng mốc. Không có cấu hình mới đạt. Theo quy tắc dự phòng, giữ ba biến cho lần refit. Chính Ridge ba biến cũng bỏ sót nhiều hơn bản tin hai mẫu, nên không kết luận Ridge tốt hơn về cảnh báo.

Trên CPU i5-11400H với OpenBLAS một luồng, trung vị 100 lần fit của Ridge ba biến nằm trong khoảng 0,186–0,208 ms tùy fold. Cấu hình đầy đủ mất 0,250–0,370 ms. Thời gian không gồm đọc PDF.

[Bảng gộp và lý do loại](benchmark/metrics.csv) · [Điểm từng fold](benchmark/fold_metrics.csv) · [Tốc độ](benchmark/timing.csv) · [Quyết định](selection.json)

## 3. Khóa model rồi chấm riêng 02–12/12/2026

Model [JSON](refit/model.json) dùng đỉnh dự báo cao nhất, mã trạm và chênh hai đỉnh. Tên cấu hình V2 chỉ bộ biến. Tệp này học trên 477 mẫu, còn JSON gốc V2 học trên 316 mẫu. Lần refit dùng nhãn đã có trước 12 giờ ngày 01/12/2026. Sai lệch khi [nạp lại](refit/roundtrip.json) bằng 0 m trên 477 mẫu.

Ngày 13/12/2026 theo giờ Việt Nam, quy trình [khóa model](lock.json) lúc 17:49:57 trước khi tải bổ sung 12 bản tin, sau đó [mở kỳ kiểm tra](opened.json) lúc 17:50:11. Đây là phát lại lịch sử theo giờ công bố, không phải dự báo đã gửi trực tiếp trong 11 ngày đó. [Bản tin 13/12](https://www.phongchonglutbaotphcm.gov.vn/phocadownload/2026/12-2026/HCMC_TVHN_20261213.pdf) chỉ cung cấp số đo 12/12. Không có ngày đích sau 12/12.

Trong 22 khóa dự kiến, 21 có dự báo đủ hai đỉnh, 20 có số đo đủ hai đỉnh và 19 có đủ cả hai phía. Phú An thiếu đỉnh thực đo thứ hai ngày [02/12](https://www.phongchonglutbaotphcm.gov.vn/phocadownload/2026/12-2026/HCMC_TVHN_20261203.pdf) và đỉnh dự báo thứ hai ngày [03/12](https://www.phongchonglutbaotphcm.gov.vn/phocadownload/2026/12-2026/HCMC_TVHN_20261202.pdf). Nhà Bè thiếu đỉnh thực đo thứ hai ngày [04/12](https://www.phongchonglutbaotphcm.gov.vn/phocadownload/2026/12-2026/HCMC_TVHN_20261205.pdf).

| Trạm | Mẫu | MAE bản tin (cm) | MAE model (cm) | Thay đổi MAE |
|---|---:|---:|---:|---:|
| Phú An | 9 | 9,000 | 8,588 | Giảm 4,12 mm |
| Nhà Bè | 10 | 10,800 | 11,127 | Tăng 3,27 mm |
| **Gộp** | **19** | **9,947** | **9,925** | **Giảm 0,23 mm** |

Tính thay đổi từ số chưa làm tròn. RMSE tăng nhẹ từ 11,152 lên 11,172 cm. Model dự báo cao hơn thực đo trung bình 6,333 cm. Có 16 mẫu dưới cấp I, ba mẫu cấp I và không có cấp II hoặc III. Vì vậy không tính được Balanced MAE bốn cấp và chưa đánh giá được khả năng phát hiện cấp III. Giữ nguyên kết quả, không đổi model theo điểm tháng 12.

[Nhật ký 22 khóa](test/key_audit.csv) · [Lịch dự báo trước đối chiếu](test/forecast_log.jsonl) · [Danh mục bản tin](test/sources.csv) · [Kết quả theo trạm](test/metrics.csv) · [Tóm tắt](test/summary.json) · [Lượt đầy đủ trên máy](../../../didung-flood-ml/reports/tide_regression_v3/three_seasons_v3/)

Phương pháp tham khảo [đánh giá theo thời gian](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html), [tiền xử lý theo tập huấn luyện](https://scikit-learn.org/stable/common_pitfalls.html#data-leakage), [NumPy](https://numpy.org/doc/stable/reference/generated/numpy.nanmedian.html), [pandas](https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.groupby.html), [Matplotlib](https://matplotlib.org/stable/api/_as_gen/matplotlib.axes.Axes.boxplot.html) và [Poppler](https://manpages.debian.org/bookworm/poppler-utils/pdftotext.1.en.html).
