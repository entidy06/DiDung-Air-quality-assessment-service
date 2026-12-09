# Đề xuất feature engineering từ Open-Meteo cho TP.HCM cũ

## Bài toán và đầu vào hiện tại

Phát hành điểm ưu tiên rà ngập lúc **00:00 giờ TP.HCM**, cho 24 giờ kế tiếp. Mô hình không giám sát học từ các điều kiện thời tiết và triều theo **vùng mưa × ngày**. Sau khi có điểm vùng, dùng địa hình để ưu tiên các ô MODIS trong vùng đó.

Kiểm tra bảng hiện hành cho thấy 16 vị trí IFS, 1.456 dòng vùng–ngày và hai biến thời tiết `forecast_rain_sum_mm`, `forecast_rain_max_hour_mm`. Tệp Open-Meteo Historical Forecast cũ cũng chỉ tải `precipitation` ở một vị trí. Bộ dữ liệu mới cần thêm đặc trưng về thời lượng mưa, mưa tích lũy trước ngày và trạng thái đất. EDA hiện tại ghi nhận tương quan Spearman **0,922** giữa tổng mưa ngày và mưa giờ lớn nhất, **0,986** giữa hai đỉnh triều. Vì vậy cần thử từng biến bổ sung trước khi đưa vào bộ đầu vào mặc định.

## Dùng đúng nguồn lịch sử

| Nguồn Open-Meteo | Dùng ở bước nào | Lý do |
|---|---|---|
| **Single Runs**, ECMWF IFS | Mô phỏng dự báo và tạo feature trước phát hành | Lấy được một lượt chạy cụ thể và toàn bộ kỳ dự báo của lượt đó. Chọn lượt đã khả dụng trước 00:00 địa phương theo giả định độ trễ có ghi lại. |
| **Historical Forecast** | EDA, đối chiếu thời tiết trong ngày và rà dữ liệu | API ghép các giờ đầu của nhiều lượt chạy thành một chuỗi liên tục. Chuỗi này hữu ích để xem diễn biến nhưng bản thân nó thiếu bảo đảm rằng 24 giờ của một ngày đều đã biết lúc 00:00. |
| **Historical Weather**, dùng ERA5/ERA5-Land theo biến | Phân tích hồi cứu, đối chiếu sai lệch với dự báo và khảo sát độ ẩm đất | Đây là dữ liệu tái phân tích. Open-Meteo mô tả ERA5 và ERA5-Land có độ trễ cập nhật khoảng 5 ngày. Mưa tái phân tích dùng ERA5; khi đối chiếu độ ẩm đất có thể dùng ERA5-Land và ghi rõ lưới nguồn. |

[Single Runs](https://open-meteo.com/en/docs/single-runs-api) · [Historical Forecast](https://open-meteo.com/en/docs/historical-forecast-api) · [Historical Weather](https://open-meteo.com/en/docs/historical-weather-api)

## Bảng feature thời tiết đề xuất

Gọi **t₀** là 00:00 ngày địa phương đang chấm điểm. Lượng mưa theo giờ của Open-Meteo được ghi ở **cuối giờ tích lũy**. Do đó, tổng mưa ngày dùng các giờ kết thúc từ 01:00 ngày đó đến 00:00 ngày tiếp theo. Mọi biến dự báo cho cửa sổ này phải lấy từ lượt đã khả dụng tại t₀. [Định nghĩa biến giờ của IFS](https://open-meteo.com/en/docs/ecmwf-api)

| Cột bảng | Biến gốc và công thức | Đơn vị | Vì sao chọn | Ưu tiên |
|---|---|---|---|---|
| `forecast_rain_sum_mm` | IFS `precipitation`, cộng đủ 24 giờ sau t₀ | mm | Đại diện tổng lượng nước mưa đi vào hệ thống thoát nước trong ngày. Giữ cột đã có để so sánh với phiên bản trước. | Cơ sở |
| `forecast_rain_max_3h_mm` | IFS `precipitation`, lấy tổng lớn nhất của ba giờ liên tiếp trong 24 giờ | mm | Phân biệt mưa tập trung vào một đợt ngắn với cùng lượng mưa rải đều trong ngày. Thử thay thế hoặc bổ sung vào bộ cơ sở sau khi kiểm tra tương quan. | Thử đầu tiên |
| `antecedent_rain_72h_mm` | Cộng `precipitation` trong 72 giờ trước t₀. Dựng từ các lượt dự báo lịch sử đã khả dụng trước từng giờ hiệu lực và lưu nguồn từng lượt. | mm | Đại diện ảnh hưởng của mưa trước đó đến độ ướt và khả năng thoát nước. Cùng một trận mưa mới có thể diễn ra trên nền khô hoặc đã ướt. | Thử đầu tiên |
| `forecast_soil_moisture_0_7cm` | IFS `soil_moisture_0_to_7cm`, giá trị tức thời tại t₀ từ lượt đã chọn | m³/m³ | Đại diện trạng thái lớp đất mặt. Có thể bổ sung thông tin cho mưa 72 giờ, đặc biệt ngoài khu vực phủ bê tông. | Thử sau khi kiểm tra độ phủ kho 2025 |
| `forecast_rain_max_hour_mm` | IFS `precipitation`, lấy giờ lớn nhất trong 24 giờ | mm | Giữ thông tin về đỉnh mưa ngắn. So sánh với cực đại 3 giờ để xem thang nào phân biệt các đợt tốt hơn. | Đối chứng |
| `forecast_wet_hours_24h` | Đếm số giờ có `precipitation ≥ 0,1 mm` trong 24 giờ đủ dữ liệu | giờ | Phân biệt mưa kéo dài với mưa dồn trong vài giờ. Ngưỡng 0,1 mm là tham số dự kiến cho EDA. | Thử nếu bổ sung tín hiệu |
| `forecast_runoff_sum_mm` | IFS `runoff`, cộng đủ 24 giờ nếu kho trả biến này | mm | Đại lượng dòng chảy do IFS ước tính ở cấp lưới có thể bổ sung thông tin về mưa và độ ẩm. | Thăm dò sau khi xác nhận archive |
| `forecast_rain_near_tide_peak_mm` | Cộng `precipitation` trong 6 giờ quanh đỉnh triều **dự báo**, xét phần giao với cửa sổ 24 giờ. Lưu số giờ đóng góp. | mm | Hai ngày có tổng mưa và đỉnh triều tương đương có thể khác nhau về việc mưa gặp lúc triều cao. Cần bổ sung giờ đỉnh triều trong bước đọc bản tin và xác định trạm đại diện. | Thử sau khi bổ sung giờ triều |
| `historical_rain_sum_mm`, `historical_rain_max_3h_mm` | Open-Meteo Historical Weather ERA5 `precipitation`, tính tổng và cực đại 3 giờ theo cùng quy tắc UTC→ICT | mm | Cho phép kiểm tra khi IFS cho mưa thấp tại ngày có bằng chứng ngập và khảo sát sai lệch nguồn. Các cột này nằm trong bảng EDA hồi cứu. | EDA |
| `historical_soil_moisture_0_7cm` | ERA5-Land `soil_moisture_0_to_7cm`, giá trị tại t₀ | m³/m³ | Đối chiếu trạng thái đất và phân bố các vùng. Ghi nguồn, lưới và độ trễ riêng với IFS. | EDA |
| `historical_temperature_mean_c`, `historical_humidity_mean_pct`, `historical_pressure_min_hpa`, `historical_wind_max_ms` | `temperature_2m`, `relative_humidity_2m`, `pressure_msl`, `wind_speed_10m` từ ERA5, gộp theo ngày như tên cột | °C, %, hPa, m/s | Dùng để mô tả bối cảnh và xem các ngày bất thường có bị chi phối bởi một kiểu thời tiết khác. Chỉ thử đưa biến tương ứng từ nguồn dự báo vào mô hình khi có lý do và kho 2025 đủ dữ liệu. | EDA mở rộng |

Tài liệu liệt kê độ ẩm đất và dòng chảy cho IFS. Cần kiểm tra giá trị trả về của từng biến trên kho Single Runs **tháng 9–11/2025** trước khi đưa vào bộ mặc định. `precipitation_probability` của ECMWF bao hàm thông tin từ hệ ensemble ở lưới thô hơn, nên ưu tiên thấp trong lần thử đầu. Giữ một đại lượng mưa tổng thay vì cộng thêm `rain` hoặc `showers` vào `precipitation`. [Biến mưa, độ ẩm đất và runoff của ECMWF](https://open-meteo.com/en/docs/ecmwf-api#hourly-parameter-definition)

## Địa hình, triều và bằng chứng ngập

| Cột hoặc nhóm cột | Đơn vị dữ liệu | Vai trò |
|---|---|---|
| `tide_phu_an_peak_m` | Trạm × ngày, gắn làm bối cảnh cho bảng vùng–ngày | Bắt đầu với một biến triều. Ngày 06/11 xếp thấp nếu chỉ nhìn mưa, trong khi cả hai nhãn ngập hiện có thuộc ngày này. |
| `tide_nha_be_peak_m` | Trạm × ngày | Thử thay Phú An hoặc phân tích khu vực phía nam. Khi ghép trạm cho từng ô, cần căn cứ thủy văn. |
| `elevation_mean_m`, `slope_mean_deg` | Ô MODIS | Ưu tiên vị trí thấp hoặc thoải trong vùng thời tiết đã được chấm điểm. |
| `elevation_min_m`, `persistent_water_fraction` | Ô MODIS | Cực tiểu cao độ hỗ trợ phân tích độ nhạy. Tỷ lệ mặt nước thường xuyên giúp nhận diện bề mặt phù hợp để rà ngập đất. |
| `flood_label`, `source_ref`, mã và cửa sổ MODIS, IRD | Bằng chứng theo ô–ngày hoặc cửa sổ quan sát | Dùng để đối chiếu sau khi sinh điểm. Giữ riêng bảng bằng chứng và thời điểm quan sát. |

## Cách tổ chức bảng và kiểm tra khi triển khai

1. **Bảng thời tiết theo giờ.** Lưu vị trí yêu cầu, tọa độ lưới trả về, model, nguồn, giờ hiệu lực UTC, giờ khởi tạo và giờ khả dụng. Khi ghép ERA5 và IFS, giữ ID lưới riêng theo nguồn. Mưa toàn vùng IFS chỉ tính là một mẫu cho mỗi ngày.
2. **Bảng vùng–ngày để học.** Khóa `weather_zone_id, local_date`. Các cột dự báo, biến mưa trước ngày và triều nằm trong danh sách feature có phiên bản. Giữ cờ số giờ hợp lệ, giờ phát và khoảng dữ liệu để kiểm tra. Nạp đủ lịch sử trước 01/09 cho cửa sổ 72 giờ.
3. **Bảng ô–ngày để ghép kết quả.** Khóa `cell_id, local_date`. Chứa khóa vùng, địa hình, cờ mặt nước và điểm mô hình khi đã chạy. Mưa từ một vị trí có thể được dùng chung cho nhiều ô. Bảng EDA hồi cứu và bằng chứng ngập để riêng.
4. **Quy tắc chất lượng.** Giữ `0 mm` có nguồn hợp lệ. Dữ liệu thiếu giờ hoặc không rõ thời điểm khả dụng phải có cờ và giá trị thiếu. Kiểm tra khóa, miền giá trị, bước thời gian, thay đổi tọa độ trả về và tỷ lệ thiếu từng biến. Khi so sánh các nhóm feature, dùng cùng tập ngày đủ dữ liệu và ghi số mẫu. Ngưỡng, bộ chuẩn hóa và quy tắc điền thiếu nếu có cần được chọn từ phần dữ liệu huấn luyện trước thời điểm đánh giá.

**Thứ tự thử đề xuất** giữ bộ hiện tại làm mốc. So sánh tổng mưa + triều Phú An với bộ có thêm mưa cực đại 3 giờ và mưa 72 giờ, thêm từng biến. Khi kho xác nhận độ ẩm đất hoặc runoff có đủ dữ liệu, thử riêng đóng góp của chúng. Đánh giá thứ hạng của đợt 06/11 và các đợt có bằng chứng theo từng cửa sổ. Hai nhãn ngập cùng một đợt hiện chỉ đủ để đối chiếu trường hợp.

Phần triển khai, kết quả kiểm tra độ phủ và hướng dẫn đọc các bảng nằm trong [audit feature engineering](2026-12-04-hcm-cu-audit-feature-engineering.md).
