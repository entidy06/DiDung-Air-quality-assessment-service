# Dữ liệu TP.HCM cũ sau khi dựng lại

Pipeline dùng ranh TP.HCM trước ngày 01/07/2025 và lịch 01/09–30/11/2025 theo giờ Việt Nam. Mục đích của bộ dữ liệu là học sự bất thường trong điều kiện mưa và triều, sau đó dùng địa hình để đưa kết quả về ô lưới cần rà soát.

## Audit của lần chạy đã kiểm chứng

| Hạng mục | Kết quả |
|---|---:|
| Ô MODIS và ngày địa phương | 41.222 ô × 91 ngày |
| Ô–ngày sau ghép | 3.751.202 dòng, khóa duy nhất |
| Địa hình đủ trung bình, cực tiểu và độ dốc | 41.222 ô |
| Ô ứng viên đất và ô chủ yếu có mặt nước thường xuyên | 36.945 và 4.277 ô |
| Vùng mưa–ngày đủ mưa | 1.456/1.456 |
| Vùng mưa–ngày đủ mưa và hai biến triều | 1.344/1.456, tương ứng 84/91 ngày |
| Ô–ngày đủ điều kiện xếp hạng với mưa và địa hình | 3.361.995 |
| Ô–ngày đủ điều kiện xếp hạng với mưa, triều và địa hình | 3.103.380 |
| MODIS 1 ngày đã che bóng mây mang mã 255 | 3.165.521 ô–ngày UTC, tương đương 84,39% |
| Báo cáo IRD trong kỳ và bằng chứng CSV | 21 báo cáo IRD, 13 dòng có nguồn và 2 nhãn ngập từ cùng một đợt |

Khoảng cách từ tâm ô MODIS đến tâm IFS được gán có trung vị **5,25 km**, phân vị 95 là **9,59 km** và lớn nhất là **14,71 km**. Nhãn ô chi tiết hơn dữ liệu mưa. Khi lập bản đồ điểm, các ô cùng vùng có chung tín hiệu thời tiết và có thể khác thứ tự ưu tiên theo địa hình.

Tải được 90/94 PDF kỳ phát hành cần kiểm tra. Mỗi trạm có 86/91 ngày đỉnh triều đủ thông tin và khả dụng trước giờ quyết định. Phú An thiếu 01/09, 15/10, 30/10, 13/11 và 29/11. Nhà Bè thiếu 01/09, 15/10, 31/10, 14/11 và 29/11. Dòng thiếu triều vẫn nằm trong bảng theo ngày và chỉ đủ dùng cho cấu hình mưa.

Ngày **06/11**, tổng mưa dự báo ở 16 vùng dao động **0,4–1,9 mm**. Bản tin phát lúc **09:16 ngày 05/11** dự báo đỉnh **1,77 m tại Phú An** và **1,78 m tại Nhà Bè** cho ngày 06/11. Dùng ca này để kiểm tra xem bổ sung triều có đổi thứ tự ưu tiên rà soát hay không. Hai nhãn có sẵn chưa đủ để đánh giá khả năng phát hiện trên toàn thành phố. [Bản tin 05/11](https://www.phongchonglutbaotphcm.gov.vn/phocadownload/2025/11-2025/HCMC_TVHN_20251105.pdf)

Đã mở lại GeoPackage, kiểm tra hợp các ô phủ ranh, dùng DuckDB xác nhận mỗi ô có đúng 91 ngày và đối chiếu toàn bộ nội dung 13 dòng rà soát với bản cũ. Thời điểm khả dụng của mưa và triều đều được kiểm tra trên parquet đã xuất.

## Phạm vi và nguồn

- Ranh tham chiếu là GADM 4.1, Việt Nam ADM1, đối tượng `VNM.25_1`. Diện tích polygon theo UTM 48N là khoảng 2.109 km². Đây là hình học phục vụ đồ án và khác con số khoảng 2.095 km² phần đất liền ghi trong quy hoạch. Các khác biệt đường bờ làm thay đổi số ô biên. Các ô Bình Dương, Bà Rịa – Vũng Tàu trước sắp xếp và Côn Đảo nằm ngoài phạm vi. Dữ liệu GADM lưu local theo điều khoản sử dụng học thuật. [GADM](https://gadm.org/license.html) · [Quy hoạch 1711/QĐ-TTg](https://datafiles.chinhphu.vn/cpp/files/vbpq/2025/01/1711-ttg.signed.pdf#page=2)
- Độ phân giải đầu ra giữ nguyên pixel MODIS 0,0020833°. Dữ liệu mưa IFS trong lần chạy dùng 16 tâm lưới gốc có phân bố trong thành phố. Mỗi ô MODIS gắn với tâm được lấy mẫu gần nhất theo CRS mét. Khoảng cách được lưu trong bảng, do đó một giá trị mưa lặp lại ở nhiều ô là cùng một phép dự báo vùng. [Lưới MODIS](https://www.earthdata.nasa.gov/s3fs-public/imported/MCDWD_UserGuide_RevB.pdf#page=26) · [IFS Single Runs](https://open-meteo.com/en/docs/single-runs-api)
- NASADEM gồm ZIP `n10e106` đã có và hai GeoTIFF `n10e107`, `n11e106` từ OpenTopography. Mặt nước dựa trên JRC Global Surface Water v1.5 đến năm 2024, trước kỳ phân tích. Triều lấy từ bản tin của Đài KTTV Nam Bộ, giữ riêng hai trạm Phú An và Nhà Bè. [NASADEM OpenTopography](https://portal.opentopography.org/datasetMetadata?otCollectionID=OT.032021.4326.2) · [JRC Global Surface Water](https://global-surface-water.appspot.com/download) · [Bản tin triều mẫu](https://www.phongchonglutbaotphcm.gov.vn/phocadownload/2025/09-2025/HCMC_TVHN_20250912.pdf)

Để tái lập từ dữ liệu gốc, lưu GADM vào `data/raw/boundaries/`, GeoTIFF địa hình vào `data/raw/nasadem/` và JRC vào `data/raw/water/`. Các URL lần chạy đã dùng được liệt kê theo tệp. [GADM ADM1](https://geodata.ucdavis.edu/gadm/gadm4.1/json/gadm41_VNM_1.json.zip) · [NASADEM n10e107](https://opentopography.s3.sdsc.edu/raster/NASADEM/NASADEM_be/NASADEM_HGT_n10e107.tif) · [NASADEM n11e106](https://opentopography.s3.sdsc.edu/raster/NASADEM/NASADEM_be/NASADEM_HGT_n11e106.tif) · [JRC 100E 20N](https://s3.waw4-1.cloudferro.com/swift/v1/global-surface-water/download2024/Aggregated/VER1-5/occurrence/occurrence_100E_20N_v1_5_2024.tif)

## Đọc script theo luồng dữ liệu

| Script và hàm | Xử lý | Kết quả |
|---|---|---|
| `download_hcm_old_weather.py` | Lấy tâm lưới IFS từ phản hồi theo bbox. Chọn 16 tâm phân bố xa nhau trong ranh, tái dùng bản tải hợp lệ và tải theo nhịp phù hợp giới hạn API. | JSON gốc theo lượt khởi tạo và manifest theo lượt. |
| `hcm_old_geography.py` · `geography()` | Dùng lại hàm chọn pixel MODIS giao polygon theo diện tích dương. Kiểm tra hợp các ô phủ hết polygon. Tính tỷ lệ diện tích ô giao ranh trong CRS mét. | GeoPackage `cell_lookup.gpkg`, các lớp `historical_boundary` và `city_cells`. |
| `hcm_old_geography.py` · `terrain()`, `water_cover()` | Ghép ba tile NASADEM, tham chiếu NoData, giữ cao độ âm hợp lệ. Tính độ dốc trên lưới UTM 30 m rồi gom về ô MODIS. JRC cho biết tỷ lệ pixel có quan sát và tỷ lệ nước xuất hiện ít nhất 90% trong các pixel quan sát. Đánh dấu ô có ít nhất 50% nước thường xuyên trong phần đã quan sát. | `terrain_cells.parquet` và các thuộc tính địa hình, mặt nước trong GeoPackage. |
| `hcm_old_forcing.py` · `weather_forcing()`, `assign_weather_zones()` | Kiểm tra mưa theo giờ, đơn vị mm và thời gian duy nhất. Dùng lại phép chọn run của pilot. Với độ trễ giả định 6 giờ, lượt 06 UTC ngày trước là lượt đủ điều kiện gần nhất cho quyết định 00:00 ICT. Giữ mưa bằng 0 hợp lệ. Dòng thiếu giờ giữ trống. | `weather_daily.parquet` và khóa vùng mưa của từng ô. |
| `hcm_old_tide.py` · `parse_bulletin()`, `hcm_old_forcing.py` · `tide_forcing()` | Đọc PDF gốc với `pdftotext -layout`. Xác thực ngày/giờ phát, tên trạm, năm ngày hiệu lực và hai mốc đỉnh. Chọn giá trị đỉnh lớn hơn từ bản tin mới nhất khả dụng trước đầu ngày, cho từng trạm. Ngày thiếu thông tin giữ trống. | `tide_daily.parquet` theo trạm–ngày, có giờ phát và URL gốc. |
| `preprocess_hcm_old.py` · `write_modis()`, `load_reviews()` | Đọc mã MODIS theo ngày UTC và giữ 255 là thiếu quan sát. Gắn vị trí danh nghĩa của IRD trong ranh cũ. Chuyển các dòng đã có nội dung rà soát sang CSV gọn theo đúng khóa ô–ngày. | `modis_cell_day_utc.parquet`, `ird_observations.parquet`, `label_reviews.csv` để đối chiếu. |
| `preprocess_hcm_old.py` · `cell_days()`, `require_integrity()`, `publish()` | Ghép biến vùng mưa, hai mức triều bối cảnh và địa hình theo khóa. Kiểm tra không trùng khóa, miền giá trị và giờ khả dụng. Xuất đồng thời hai thư mục qua staging và lưu bản cũ vào `data/backups/`. | `unsupervised_zone_daily.parquet`, `unsupervised_cell_daily.parquet` và `preprocess_summary.json`. |

Hai giá trị triều dùng cùng đơn vị mét và giữ thành hai biến bối cảnh riêng. Pipeline chưa ánh xạ mực nước theo từng ô hay theo mạng thủy văn. Khi phân tích theo ô ven sông, đối chiếu vị trí với trạm đại diện trước khi diễn giải nguyên nhân.

## Chọn đúng bảng cho học không giám sát

1. Đọc `unsupervised_zone_daily.parquet`. Chọn `rain_ready` với hai biến mưa hoặc `rain_tide_ready` với hai biến mưa và hai đỉnh triều. Danh sách cột nằm trong `model_input_sets` của JSON. So sánh hai cấu hình trên cùng các ngày nếu cần đo giá trị bổ sung của triều. Chia theo ngày và giữ mỗi đợt ngập trong cùng một tập.
2. Ghép điểm mô hình về `unsupervised_cell_daily.parquet` theo `weather_zone_id, local_date`. Dùng các cờ `ready_for_rain_ranking` và `ready_for_rain_tide_ranking` để lấy ô đủ địa hình, thời tiết và thuộc nhóm ứng viên trên đất. So sánh với cách xếp hạng theo mưa/triều và xem điểm của các ô thấp hoặc dốc nhỏ.
3. Mở bảng bằng chứng để kiểm chứng sau khi mô hình đã sinh điểm. `modis_daily_coverage.parquet` có mẫu số theo ngày UTC và số pixel mã 3. CSV rà soát chỉ chứa những dòng có thông tin đã nhập. Ô–ngày chưa ghi nhận tiếp tục ở trạng thái chưa xác định.

```python
import json
from pathlib import Path

import pandas as pd

output = Path("data/processed")
audit = json.loads((output / "preprocess_summary.json").read_text())
zones = pd.read_parquet(output / "unsupervised_zone_daily.parquet")
X = zones.loc[zones["rain_tide_ready"], audit["model_input_sets"]["rain_tide_context"]]
```

Chạy đoạn đọc từ thư mục `didung-flood-ml`. Khóa vùng, ngày và cờ chất lượng giúp chia tập, ghép kết quả và truy xuất nguồn. Các cột này nằm ngoài danh sách feature đầu vào mẫu trên.
