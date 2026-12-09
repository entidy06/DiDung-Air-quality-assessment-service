# Audit feature engineering Open-Meteo cho TP.HCM cũ

Phạm vi gồm 41.222 ô MODIS và 16 vùng thời tiết ECMWF IFS từ 01/09 đến 30/11/2025 theo giờ TP.HCM. Đầu ra thời tiết chính có một dòng cho mỗi vùng–ngày. Mỗi ô MODIS nhận cùng giá trị thời tiết với các ô thuộc vùng IFS của nó và giữ các cột địa hình riêng. IFS HRES có độ phân giải khoảng 9 km. Vì vậy nên học theo vùng–ngày rồi ghép điểm về ô để rà vị trí. [Thiết kế đã duyệt](2026-12-04-hcm-cu-feature-engineering-open-meteo.md) · [ECMWF IFS trên Open-Meteo](https://open-meteo.com/en/docs/ecmwf-api)

## Cách xử lý từng vấn đề

| Vấn đề | Hàm | Quy tắc |
|---|---|---|
| Kho lưu trữ không trả đúng vị trí, biến hoặc định dạng | `fetch()`, `read_hourly()`, `locations_by_ifs_zone()` | Kiểm tra số vị trí, thời gian UTC, đơn vị, mốc thời gian trùng và giá trị ngoài miền. Lưu trạng thái, URL, tham số và SHA-256 trong manifest. |
| Lượt dự báo có thể phát hành sau 00:00 | `derive_forecast_features()`, `check_decision_times()` | Dùng lượt 06:00 UTC ngày UTC liền trước ngày địa phương. Giả định lượt khả dụng sau 6 giờ kể từ lúc khởi tạo, tương ứng 19:00 giờ TP.HCM hôm trước. Lưu cả giờ khởi tạo, giờ khả dụng giả định và giờ chấm điểm. Kho Single Runs cho biết giờ khởi tạo. Độ trễ 6 giờ là giả định của bộ dữ liệu. |
| Dữ liệu mưa thiếu giờ hoặc có giá trị 0 | `utc_day()`, `aggregate_rain()` | Trích các lượng tích lũy kết thúc từ 01:00 đến 00:00 hôm sau. Chỉ tính tổng, cực đại giờ, cực đại ba giờ và số giờ mưa từ 0,1 mm khi có đủ 24 giờ. Giữ giá trị 0 hợp lệ. |
| Thiếu dữ liệu trước ngày đầu | `derive_forecast_features()` | Nạp thêm 29–31/08 theo giờ địa phương. Tổng 72 giờ dùng ba tổng ngày trước đó, mỗi ngày lấy từ lượt đủ điều kiện của ngày tương ứng. Thiếu một ngày thì tổng 72 giờ để trống. Đây là lượng mưa ước tính bằng dự báo lịch sử. |
| Tốc độ mưa thay đổi trong ngày và đỉnh triều có giờ lẻ | `parse_bulletin()`, `tide_forcing()`, `rain_near_peak()` | Chọn bản tin triều có giờ phát chậm nhất trước hoặc đúng 00:00 và có hai mức đỉnh ghi bằng số, theo quy tắc của bảng cơ sở. Tính lượng mưa trong phần giao giữa ngày và cửa sổ ±3 giờ quanh đỉnh Phú An. Lấy tỷ lệ phần giờ giao với cửa sổ, giả định mưa đều trong từng giờ. Giữ giá trị mức triều khi đủ hai mức và để trống feature nếu thiếu giờ đỉnh. |
| Dữ liệu hồi cứu và lưới nguồn khác nhau | `read_historical_hourly()`, `derive_historical_daily()` | Lưu tọa độ nguồn và mã lưới riêng cho ERA5, ERA5-Land và Historical Forecast, quy đổi về cùng quy tắc ngày địa phương. ERA5 dùng 7 ô lưới, ERA5-Land và Historical Forecast dùng 16 ô mỗi nguồn. Giữ thống kê hồi cứu trong bảng EDA. |
| Bằng chứng ngập có thể đến sau thời điểm dự báo | `merge_zone_features()`, `write_cell_features()` | Ghép bảng theo `weather_zone_id, local_date`. Dùng `label_reviews.csv`, MODIS và IRD để đối chiếu kết quả sau khi chấm điểm. |

[Single Runs](https://open-meteo.com/en/docs/single-runs-api) · [Historical Weather](https://open-meteo.com/en/docs/historical-weather-api) · [Historical Forecast](https://open-meteo.com/en/docs/historical-forecast-api) · [Pandas merge](https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.merge.html) · [Apache Arrow Parquet](https://arrow.apache.org/docs/python/generated/pyarrow.parquet.ParquetFile.html)

## Kết quả kiểm tra dữ liệu

Đã tải 94 lượt Single Runs và ba tập lịch sử. Bảng theo giờ giữ 37.600 dòng dự báo, gồm cả ba ngày khởi động và mốc 00:00 làm tham chiếu, cùng 109.440 dòng thời tiết lịch sử theo vị trí yêu cầu. Các bảng vùng–ngày và ô–ngày lần lượt có **1.456** và **3.751.202** khóa duy nhất. Đối chiếu trước và sau khi ghép cho thấy các cột cơ sở trùng khớp. Kiểm tra SHA-256 xác nhận tệp rà nhãn và GeoPackage lưới giữ nguyên nội dung.

| Feature hoặc nhóm | Vùng–ngày có dữ liệu | Nhận xét |
|---|---:|---|
| Tổng mưa, cực đại 1 giờ và 3 giờ, số giờ mưa, tổng mưa 72 giờ trước ngày | 1.456/1.456 | Đủ 24 giờ dự báo mỗi ngày và 72 giờ cho từng cửa sổ trước ngày. Tính lại độc lập từ bảng theo giờ cho kết quả khớp toàn bộ feature 72 giờ. |
| Đỉnh triều Phú An và mưa quanh giờ đỉnh | 1.376/1.456 | Các ngày 01/09, 15/10, 30/10, 13/11 và 29/11 thiếu đỉnh đạt quy tắc trên. Bản tin trước mỗi ngày này có ký hiệu `ct` tại một cặp mức–giờ Phú An, nên bảng giữ `null` theo quy tắc hai mức số. |
| Độ ẩm đất dự báo 0–7 cm tại 00:00 | 1.456/1.456 | Hai vùng đông nam `ifs:10.36907:106.86016` và `ifs:10.43937:106.95423` luôn có giá trị 0 từ kho. Giữ số gốc và xem đây là biến thử nghiệm. |
| Runoff dự báo | 1.008/1.456 | Có giá trị đủ 24 giờ trong 63 ngày. Kho trả `null` cho đủ 24 giờ tại cả 16 vùng trong 28 ngày còn lại. |
| Mưa, nhiệt độ, ẩm không khí, áp suất và gió ERA5, cùng mưa Historical Forecast | 1.456/1.456 | Phục vụ EDA hồi cứu. Khi thống kê theo không gian, dùng ID lưới nguồn để nhận ra các vùng IFS dùng chung ERA5. |
| Độ ẩm đất ERA5-Land | 1.365/1.456 | Nguồn thiếu cả 91 ngày tại vùng `ifs:10.43937:106.95423`. |

Ví dụ vùng `ifs:10.36907:106.86016` ngày 01/09 có mưa 72 giờ là **41,8 mm**, bằng tổng dự báo của ba ngày 29–31/08. Ngày 06/11, bản tin phát 09:16 hôm trước dự báo đỉnh Phú An **1,77 m lúc 16:30**. Cửa sổ dùng để tính mưa quanh đỉnh là 13:30–19:30. Hai nhãn đã rà rơi vào cùng đợt này, đủ để đối chiếu trường hợp. [Bản tin triều ngày 05/11, bản đã lưu trong repo](../../didung-flood-ml/data/raw/tide/hcm/HCMC_TVHN_20251105.pdf)

## Cách lấy dữ liệu cho mô hình và EDA

- Dùng `unsupervised_zone_daily.parquet` và danh sách cột `input_sets` trong `weather_feature_engineering_summary.json`. Bộ mưa gồm tổng ngày, cực đại 3 giờ và tổng của 72 giờ trước ngày. Bộ kết hợp thêm triều Phú An. Có **1.376 vùng–ngày chung** để so sánh các nhóm trên cùng mẫu.
- Dùng `unsupervised_cell_daily.parquet` để ghép điểm vùng và áp dụng thông tin địa hình. Hai cờ `ready_for_engineered_rain_ranking` và `ready_for_engineered_rain_tide_ranking` đánh dấu lần lượt **3.361.995** và **3.177.270** dòng ô–ngày đủ đầu vào và thuộc bề mặt đất ứng viên.
- Dùng `weather_historical_daily.parquet` để đối chiếu mưa dự báo với ERA5, và `weather_historical_hourly.parquet` khi cần tra cách gộp theo giờ hoặc tọa độ lưới nguồn. Đọc cột `forecast_minus_era5_rain_sum_mm` như chênh lệch giữa hai nguồn mô hình. Dữ liệu nhãn và bằng chứng quan sát nằm trong các bảng rà soát.

[Lệnh chạy lại](../../didung-flood-ml/README.md#feature-engineering-từ-open-meteo) · [Audit dạng JSON](../../didung-flood-ml/data/processed/weather_feature_engineering_summary.json)
