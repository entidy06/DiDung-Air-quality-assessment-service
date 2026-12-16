# Thử nghiệm xếp hạng ngập theo cơ chế mưa và triều

**Trạng thái** — Đề xuất chờ duyệt trước khi triển khai bộ chấm điểm.

## Mục tiêu và phạm vi

Hiểu PI là *Physics-Informed*. Với dữ liệu hiện hành, thử bộ xếp hạng **dựa trên hiểu biết vật lý** dưới dạng bảng. Lúc 00:00 giờ TP.HCM, xếp các ô đất cần rà trong từng khung 3 giờ của ngày. Hệ thống cho phép triều cao tạo tín hiệu khi mưa dự báo thấp, và dùng địa hình để phân thứ hạng giữa các ô cùng vùng mưa. Phạm vi địa lý là TP.HCM trước sáp nhập, dữ liệu phát lại từ tháng 9 đến tháng 11/2025. Các bảng đầu ra dành cho thử nghiệm ngoại tuyến. Ngoài phạm vi gồm PINN giải phương trình dòng chảy, ước lượng độ sâu, xác suất ngập, chỉ đường, API và cảnh báo công khai. [Đặc tả feature theo ngày](2026-12-04-hcm-cu-feature-engineering-open-meteo.md) · [Đặc tả khung 3 giờ](2026-12-05-hcm-cu-label-khung-3-gio.md)

PINN thủy lực có thể dùng phương trình nước nông, địa hình, nguồn mưa và điều kiện đầu–biên để ràng buộc nghiệm. Việc áp dụng ở TP.HCM còn cần chuỗi mực nước hoặc lưu lượng theo biên và điều kiện ban đầu, địa hình chi tiết phù hợp và dữ liệu mạng thoát nước để thể hiện dòng chảy qua cống, cửa xả và trạm bơm. Các giá trị đỉnh triều theo trạm và thống kê DEM theo ô hiện cung cấp tín hiệu gián tiếp cho bài toán xếp hạng. [Tian và cộng sự về PINN nước nông](https://doi.org/10.1029/2025WR040052) · [US EPA về mô hình thủy văn và thủy lực đô thị](https://www.epa.gov/water-research/storm-water-management-model-swmm)

## Feature sử dụng và điều kiện khả dụng

| Cấp dữ liệu | Feature | Vai trò |
| --- | --- | --- |
| Vùng–khung | `forecast_zone_3h.forecast_rain_sum_mm` | Tín hiệu mưa chính cho đúng khung. `forecast_rain_max_hour_mm` và `forecast_wet_hours` dùng để thử tăng độ nhạy với mưa dồn hoặc kéo dài. |
| Vùng–ngày | `antecedent_rain_72h_mm` | Đại diện mưa trước ngày, tính từ 72 giờ trước 00:00 và dùng chung cho tám khung. Có thể tăng mức ưu tiên khi vừa có mưa trong khung vừa có nhiều mưa trước đó. |
| Vùng–ngày | `forecast_rain_sum_mm`, `forecast_rain_max_3h_mm`, `forecast_wet_hours_24h` | Bối cảnh cả ngày và đối chứng khi phân tích. Cực đại ba giờ trượt của một ngày có thể nằm ở khung khác với khung đang xét. |
| Trạm–khung và trạm–ngày | Đỉnh Phú An trong `tide_station_3h` và `tide_phu_an_peak_m` của các ngày trước | Độ cao và độ gần thời điểm đỉnh cung cấp bối cảnh triều. Nhà Bè là cấu hình thử riêng. Đỉnh được dự báo là mốc thời gian, bảng không có mực nước liên tục. |
| Vùng–ngày | `forecast_rain_near_tide_peak_mm` | Kiểm tra riêng tín hiệu mưa và triều trùng thời gian. Hai nhánh mưa và triều vẫn có thể tạo tín hiệu độc lập. |
| Ô | `elevation_mean_m`, `slope_mean_deg`, `dem_valid_fraction`, `surface_status` | Cao độ thấp và mặt thoải tăng ưu tiên rà trong vùng. Chỉ tính ô `land_candidate` với DEM hợp lệ ít nhất 50% và có đủ cao độ, độ dốc. |
| Thử nghiệm | `forecast_soil_moisture_0_7cm`, `forecast_runoff_sum_mm` | Runoff theo vùng chỉ đủ 63/91 ngày, và hai vùng có độ ẩm đất 0 cả kỳ. Đánh giá riêng trên mẫu chung, giữ cờ thiếu. |
| Kiểm chứng | `cell_labels_3h`, IRD, MODIS, ERA5/ERA5-Land và Historical Forecast ghép theo giờ | Nhãn và bằng chứng xác định ca cần đối chiếu. Thời tiết hồi cứu hỗ trợ phân tích sai lệch của dự báo. |

Chuẩn hóa ngày theo `Asia/Ho_Chi_Minh` trước khi ghép. Khóa mưa khung là `weather_zone_id, local_date, slot_id`, khóa bối cảnh ngày là `weather_zone_id, local_date`, và ô nối vùng qua bảng địa hình. Dùng lượt IFS có giờ khả dụng giả định và bản tin triều có giờ phát hành trước hoặc đúng 00:00 địa phương. Khi vận hành thật cần ghi giờ nguồn nhận được và thời điểm phát hành sản phẩm. Lưới IFS khoảng 9 km tạo mưa chung cho nhiều ô lưới MODIS. [Open-Meteo về lưới và định nghĩa biến](https://open-meteo.com/en/docs/ecmwf-api)

## Công thức thử nghiệm

- Tính `P(x)` bằng tỷ lệ các giá trị tham chiếu nhỏ hơn `x`, cộng nửa tỷ lệ bằng `x`. Đối với mưa, dùng đúng vùng và khung tương ứng ở các ngày trước. Đối với mưa 72 giờ, dùng các ngày trước của vùng. Đối với triều, dùng các đỉnh ngày trước của cùng trạm. Mỗi chuỗi cần ít nhất 20 ngày hợp lệ. Dùng tháng 9 để khởi tạo và bắt đầu so sánh từ tháng 10.
- `R = P(mưa khung) × (0,5 + 0,5 × P(mưa 72 giờ))`, với `R = 0` nếu mưa dự báo hợp lệ bằng 0. Bản đối chứng chỉ dùng `P(mưa khung)` và quy tắc 0 tương tự. Dữ liệu mưa thiếu giữ `null`.
- `T` lấy giá trị lớn nhất của `P(mức đỉnh) × max(0, 1 − d/3h)` trên các đỉnh Phú An có bản tin hợp lệ của ngày dự báo. `d` là khoảng cách từ giờ đỉnh đến khung, bằng 0 khi giờ đỉnh nằm trong khung. Nếu có mốc hợp lệ trong ngày nhưng cách khung từ 3 giờ trở lên, tín hiệu thời điểm bằng 0. Ngày thiếu đỉnh hợp lệ dùng chế độ chỉ mưa và gắn cờ thiếu triều. Đây là mức ưu tiên quanh thời điểm dự báo chứ không phải mực nước nội suy tại ô.
- `S` là trung bình phân vị của `−elevation_mean_m` và `−slope_mean_deg` trong tập ô đất hợp lệ thuộc cùng vùng. Điểm thử của ô là `max(R, T) × (0,5 + 0,5 × S)`. Hệ số `0,5`, cửa sổ 3 giờ và quy tắc phân vị là lựa chọn ban đầu. Báo cáo điểm mưa, triều, địa hình và chế độ dữ liệu để giải thích mỗi thứ hạng.

Điểm nằm trong thang 0–1 và chỉ dùng xếp hạng. Đỉnh triều tại trạm dùng làm bối cảnh cho vùng nghiên cứu. Cần dữ liệu liên thông thủy văn để xác định mỗi ô chịu ảnh hưởng của trạm nào; việc thêm độ trũng địa phương, lớp phủ và khoảng cách sông rạch dùng thiết kế đang chờ duyệt. [Đặc tả xếp hạng ô theo địa hình và lớp phủ](2026-12-05-hcm-cu-xep-hang-o-ngap.md)

## Đối chiếu dữ liệu thực tế trước khi triển khai

Đoạn **206–352 Bình Quới**, ngày **24/10/2025**, có ghi nhận ngập khoảng **04:00**. Khóa thử là ô `h28v07:r4404:c3231`, khung **03:00–06:00**. Ghép các bảng hiện hành cho thấy IFS dự báo **0 mm trong khung**, **12,6 mm cả ngày** và **37,6 mm trong 72 giờ trước ngày**. Đỉnh Phú An dự báo **1,61 m lúc 05:30**. Có 51 ngày trước đó đủ đỉnh Phú An để tạo phân vị. Thay dữ liệu thật vào công thức minh họa cho `R = 0`, `T = 0,951`, `S = 0,686` và điểm khoảng `0,801` cho ô này. Đây là điểm của một trường hợp tính thử. [Ghi nhận đoạn ngập từ Znews](https://znews.vn/trieu-cuong-len-cao-sang-som-nguoi-dan-tphcm-loi-nuoc-di-lam-post1596491.html)

Ngày 11/09, hai ô đường Mã Lò có nhãn ngập trong khung 18:00–21:00 trong khi IFS cho 0 mm ở vùng và khung tương ứng. Đây là trường hợp rà sai lệch mưa cục bộ. Nguồn báo ghi nhận mưa lớn và ngập trong khu vực. Phép tính theo cơ chế ngập vẫn phụ thuộc vào chất lượng dự báo mưa ở đầu vào. [Ghi nhận của Tuổi Trẻ](https://tuoitre.vn/tp-hcm-mua-hon-160mm-ngay-gio-tan-tam-cay-xanh-nga-do-20250911185632734.htm)

## Đánh giá và đầu ra

- Dùng cùng mẫu đủ dữ liệu khi so sánh ba cấu hình gồm chỉ mưa khung, thêm mưa 72 giờ và thêm triều. Giữ riêng kết quả chế độ chỉ mưa khi nguồn triều thiếu. Xem thứ hạng của các ô đã xác nhận trong 5% và 10% nhóm đứng đầu theo khung. Báo số ô, số đợt độc lập và số ô đồng hạng tại điểm cắt. Tính lại phân vị chỉ từ lịch sử trước ngày đang xét. Khi chia tập, giữ cả `event_group_id` trong cùng một tập.
- Báo cáo hiện tại có 11 ô–khung dương thuộc 3 nhóm đợt, 0 ô–khung xác nhận khô và 5 ô–khung giữ nhãn trống. Báo kết quả đối chiếu theo đợt. Độ chính xác cảnh báo hay xác suất ngập cần thêm các đợt độc lập và quan sát khô đủ cửa sổ. Đánh giá riêng dữ liệu tháng 9 vì dùng làm mốc tham chiếu ban đầu.
- Xuất bảng điểm vùng–khung, cột tĩnh theo ô, danh sách ô ưu tiên, thứ hạng tại ca đã rà và audit trên các tệp ngoại tuyến có phiên bản. Ghép ô–khung theo nhu cầu. Việc chạy thử đọc các bảng tiền xử lý hiện hành, và có thể quay lại điểm theo ngày bằng cách chọn cấu hình đầu vào của tác vụ.

## Câu hỏi trước khi triển khai

- Xác nhận PI ở đây nghĩa là *Physics-Informed* và phạm vi thử đầu tiên là xếp hạng ngoại tuyến theo khung 3 giờ.
- Chọn nguồn mực nước liên tục và mạng thoát nước khi dự án chuyển sang mô phỏng thủy lực. Với chạy thật, cần xác nhận luồng lấy dự báo triều và độ trễ khả dụng thực tế.
