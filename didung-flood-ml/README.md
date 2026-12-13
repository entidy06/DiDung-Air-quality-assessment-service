# Dữ liệu và EDA ngập DiDung

## V3 · Sáu fold theo tháng và đánh giá ngày 02–12/12/2026

[Báo cáo V3](../docs/reports/tide-d1-v3/README.md) · [Đặc tả](../docs/specs/2026-12-13-tide-regression-v3.md) · [CLI](src/v3_tide_benchmark.py) · [Đặc trưng](src/v3_features.py) · [Chia tập và EDA](src/v3_prepare.py) · [Ridge và chọn bộ biến](src/v3_models.py) · [Tháng 12](src/v3_holdout.py)

Chạy từ `didung-flood-ml/` bằng Python 3.12, các gói trong [requirements.txt](requirements.txt) và Poppler có pdftotext. Cần thư mục gốc `reports/tide_regression_v2/three_seasons_v2/` cùng 279 PDF và ba danh mục của V2 đúng mã băm. Gói V3 offline đi kèm có cả dữ liệu V2 và 12 PDF bổ sung. Giữ nguyên cấu trúc thư mục khi giải nén. Chọn tên lượt chạy mới.

```bash
export OPENBLAS_NUM_THREADS=1 MPLBACKEND=Agg
.venv/bin/python src/v3_tide_benchmark.py prepare --run-id study_v3
.venv/bin/python src/v3_tide_benchmark.py fit --run-id study_v3 --fold 1 --config ABCD
.venv/bin/python src/v3_tide_benchmark.py benchmark --run-id study_v3
.venv/bin/python src/v3_tide_benchmark.py refit --run-id study_v3
.venv/bin/python src/v3_tide_benchmark.py fetch --run-id study_v3
.venv/bin/python src/v3_tide_benchmark.py evaluate --run-id study_v3
```

- Prepare kiểm tra đầu vào và ghi X, nhãn, sổ nguồn, EDA, danh sách khóa của sáu fold. Fit tùy chọn chạy riêng một cấu hình trước khi khóa. Các tên hợp lệ gồm `raw`, `V2`, `A`, `B`, `C`, `D`, `AB`, `ABD`, `ABCD`. A là sai số quá khứ, B là xu hướng và chỉnh sửa bản tin, C là mưa, D là chu kỳ.
- Benchmark ghi 54 lượt đối chiếu, sau đó khóa lựa chọn. Refit học lại trên 477 mẫu và khóa JSON. Fetch chỉ lấy các bản tin bổ sung sau khi kiểm tra mã băm. Nếu thiếu cache, cần kết nối đến kho bản tin TP.HCM. Kiểm tra danh mục trước khi evaluate. Lệnh evaluate từ chối mở lại cùng lượt.
- Lượt gốc `reports/tide_regression_v3/three_seasons_v3/` đã chấm tháng 12. Tái lập bằng tên mới vẫn là đánh giá trên dữ liệu đã xem. Không gán kết quả chạy lại cho một kỳ độc lập mới.
- Đọc [JSON](../docs/reports/tide-d1-v3/refit/model.json) bằng `v3_models.infer(payload, frame)` với thư mục `src` trên đường dẫn import. Frame gồm các cột ghi trong `model.features`. Với lựa chọn hiện tại, cần đỉnh dự báo lớn nhất theo mét, mã trạm (0 Phú An, 1 Nhà Bè) và chênh hai đỉnh dự báo theo mét. Cộng hiệu chỉnh trả về đúng một lần vào đỉnh gốc. Chỉ dùng cho hai trạm trong phạm vi đã đặc tả.

## V2 · Hiệu chỉnh đỉnh triều qua ba mùa 2024–2026

[Kết quả V2](../docs/reports/tide-d1-v2/README.md) · [Spec sáu phần](../docs/specs/2026-12-13-tide-regression-v2.md) · [CLI](src/v2_tide_benchmark.py) · [Đọc bản tin](src/v2_tide_data.py) · [Mô hình và tiêu chí chọn](src/v2_tide_models.py)

Chạy trong `didung-flood-ml/` với Python 3.12, [môi trường hiện có](requirements.txt) và Poppler có `pdftotext`. Tên lần chạy mới chỉ gồm chữ ASCII, số, gạch ngang hoặc gạch dưới. Ví dụ dưới đây giữ nguyên lượt gốc `three_seasons_v2`.

```bash
export OPENBLAS_NUM_THREADS=1 MPLBACKEND=Agg
.venv/bin/python src/v2_tide_benchmark.py download
.venv/bin/python src/v2_tide_benchmark.py prepare --run-id study_v2
.venv/bin/python src/v2_tide_benchmark.py fit --run-id study_v2 --strategy weighted_ridge --alpha 100
.venv/bin/python src/v2_tide_benchmark.py benchmark --run-id study_v2
```

1. [Download](src/v2_tide_archive.py) ưu tiên PDF trong `data/raw/tide/hcm/`, lưu bản tin mới và danh mục theo năm trong `data/raw/tide/v2/`. Cần mạng nếu chưa có đủ dữ liệu. Khi đủ cache, lệnh đối chiếu mã băm. Các bước còn lại chạy ngoại tuyến.
2. Prepare tạo dữ liệu sạch, nhật ký, thống kê, X và nhãn riêng cho train 2024 và validation 2025. Năm 2026 chỉ kiểm tra tệp và cấu trúc bảng ở bước này. Đầu ra nằm trong `reports/tide_regression_v2/<run-id>/`.
3. Fit là bước tùy chọn, có thể chạy nhiều lần trước khi khóa. Chọn `raw`, `median`, `ols`, `ridge` hoặc `weighted_ridge`. Chỉ hai biến thể Ridge nhận α dương, mặc định 1. Benchmark so 13 cấu hình rồi khóa quyết định. Lệnh `all --run-id study_v2_new` gộp prepare và benchmark cho lượt mới.
4. Để tái lập kết quả cuối, chạy `.venv/bin/python src/v2_tide_benchmark.py evaluate --run-id study_v2` đúng một lần sau benchmark. Lệnh xác minh SHA-256, ghi dấu mở test, huấn luyện lại trên 2024–2025 và chấm mùa 2026. Không dùng điểm 2026 để chỉnh mô hình tiếp theo. Kỳ này đã được xem vào ngày 13/12/2026.

Đọc `final/model.json` bằng `v2_tide_models.load_model`. Truyền cho `predict_residual` ma trận số theo thứ tự `features` trong JSON, gồm đỉnh dự báo cao nhất (m), mã trạm và chênh hai đỉnh (m). Cộng kết quả vào đỉnh dự báo đúng một lần. `research_models` chỉ phục vụ đối chiếu. Cách quay lại V1 nằm bên dưới.

## Hiệu chỉnh đỉnh triều ngày mai tại Phú An và Nhà Bè

[Báo cáo V1 và kết quả từng trạm](../docs/reports/tide-d1-v1/README.md) · [Đặc tả sáu module](../docs/specs/2026-12-13-didung-canh-bao-mua-trieu-theo-diem.md) · [Script điều phối](src/tide_benchmark.py)

Chạy từ `didung-flood-ml/` với Python 3.12, môi trường trong [requirements.txt](requirements.txt) và Git. Cần hai tệp `data/processed/hcm_old_3h_v3/tide_station_3h.parquet` và `data/processed/thanh_da_pilot_v2/station_tide_extrema.parquet`. Đối chiếu SHA-256 với [manifest V1](../docs/reports/tide-d1-v1/manifest.json) để tái lập đúng dữ liệu. Quy trình này chạy ngoại tuyến, độc lập với các bước tải và dựng dữ liệu bên dưới.

### Khảo sát một phương pháp hoặc một nhóm

Chọn tên lần chạy mới, chỉ dùng chữ cái ASCII, số, gạch ngang và gạch dưới. Lệnh đầu tạo bảng sạch, EDA trên train và ba đặc trưng. Các lệnh tiếp theo dùng lại dữ liệu và chỉ chấm validation tháng 10/2025.

```bash
export OPENBLAS_NUM_THREADS=1 MPLBACKEND=Agg
.venv/bin/python src/tide_benchmark.py prepare --run-id study01
.venv/bin/python src/tide_benchmark.py fit --run-id study01 --strategy ridge --alpha 1
.venv/bin/python src/tide_benchmark.py fit --run-id study01 --strategy median
.venv/bin/python src/tide_benchmark.py benchmark --run-id study01 --strategies raw,ols,ridge --alphas 0.1,1,10
```

Mỗi lượt khảo sát ghi thư mục riêng trong `reports/tide_regression/study01/explore/`. Có thể đổi giữa `raw`, `median`, `ols` và `ridge`. Chỉ Ridge nhận α. Để bổ sung thuật toán, xem [giao diện và REGISTRY](src/tide_strategies.py), quy tắc khôi phục JSON và [quy tắc chọn mô hình](src/tide_evaluate.py). Cần đặc tả lại tiêu chí trước khi đưa phương pháp mới vào đánh giá chính thức.

### Khóa cấu hình và tái lập điểm cuối

```bash
.venv/bin/python src/tide_benchmark.py benchmark --run-id study01
.venv/bin/python src/tide_benchmark.py evaluate --run-id study01
```

- Benchmark đầy đủ so sánh tám cấu hình, mặc định đo 100 lần mỗi cấu hình. Xem `benchmark/validation_metrics.csv`, `timing.csv` và `selection.json` dưới thư mục benchmark. Lệnh `all --run-id study02` gộp prepare và benchmark đầy đủ trên tên mới, dừng trước evaluate.
- Evaluate kiểm tra phiên bản thư viện, mã, dữ liệu và quyết định đã khóa. Lệnh tạo dấu mở tháng 11 một lần cho mỗi tên, sau đó xuất `final/report.md`, `predictions.csv`, `metrics.csv`, `model.json` và `roundtrip.json` trong thư mục final. Trong JSON, `model` là phương pháp được giữ, `research_models` lưu tham số đối chiếu. Đơn vị dự báo và hiệu chỉnh là mét.
- Lượt gốc `didung_d1_v1` đã mở tháng 11/2025. Chạy lại trên dữ liệu này chỉ phục vụ tái lập. Dành một kỳ mới chưa xem để đánh giá phương pháp mới. Git bỏ qua `reports/`, các số liệu chính được lưu cùng báo cáo V1.

## Bộ dữ liệu hiện hành của TP.HCM trước sáp nhập

Chạy từ `didung-flood-ml`. Dữ liệu dùng địa giới TP.HCM trước sáp nhập và ngày địa phương từ 01/09 đến 30/11/2025.

| Thư mục | Vai trò trong quy trình hiện hành |
| --- | --- |
| `data/raw/` | Ranh GADM, NASADEM, dữ liệu mặt nước JRC, hồ sơ IRD, bản tin triều, ảnh MODIS và dữ liệu mưa của 16 vùng IFS trong `weather/hcm_old/`. Giữ tệp ở đường dẫn gốc để các manifest và script đọc được dữ liệu. |
| `data/manifests/` | Tệp kiểm kê và nguồn gốc của các bản tải đang dùng. |
| `data/interim/` | Lưới tra cứu, địa hình theo ô, dự báo theo giờ, triều, quan sát IRD và bằng chứng MODIS. `label_reviews.csv` lưu các dòng đã nhập hoặc rà thủ công. |
| `data/annotations/` | Bản rà thủ công theo khung 3 giờ, dùng làm đầu vào khi chạy lại tiền xử lý. |
| `data/processed/` | Các bảng ngày, bộ dữ liệu khung 3 giờ có phiên bản và thống kê chất lượng, độ phủ. |

Bản tải gốc cần có GADM `gadm41_VNM_1.json.zip` trong `data/raw/boundaries`, ba tile NASADEM đã nêu trong audit, JRC `occurrence_100E_20N_v1_5_2024.tif` trong `data/raw/water`, cùng tệp MODIS và IRD theo quy trình tải bên dưới. Trình đọc bản tin triều dùng Poppler `pdftotext`.

```bash
.venv/bin/python src/download_hcm_old_weather.py
.venv/bin/python src/hcm_old_tide.py
.venv/bin/python src/preprocess_hcm_old.py --replace
```

Lệnh cuối dựng lại `data/interim` và `data/processed`, lưu bản trước đó vào `data/backups/`. Lần chạy lại giữ các dòng đã nhập trong `data/interim/label_reviews.csv` theo khóa. Tham số `--reviews` cho phép chọn một tệp rà soát khác. Sau khi dựng lại, chạy các bước tính đặc trưng thời tiết và mở rộng dữ liệu MODIS bên dưới để tái tạo các bảng tương ứng.

- Dùng `data/processed/unsupervised_zone_daily.parquet` để học theo vùng lưới mưa × ngày. Đọc `data/processed/preprocess_summary.json` cho bộ cơ sở và `data/processed/weather_feature_engineering_summary.json` cho các nhóm feature mở rộng.
- Dùng `data/processed/unsupervised_cell_daily.parquet` để đưa kết quả về ô–ngày và ưu tiên vị trí theo địa hình. `data/interim/cell_lookup.gpkg` chứa cả lưới và ranh tham chiếu.
- Dùng `data/interim/label_reviews.csv` để đọc các dòng rà thủ công và `ird_observations.parquet`, `modis_cell_day_utc.parquet`, `modis_extended_evidence_utc.parquet` để đối chiếu bằng chứng. Giữ các nguồn quan sát và nhãn trong bảng kiểm chứng riêng với đầu vào mô hình.

[Audit sau khi dựng lại và hướng dẫn đọc script](../docs/specs/2026-12-04-hcm-cu-audit-sau-preprocess.md) · [Audit trước triển khai và đề xuất EDA](../docs/specs/2026-12-04-hcm-cu-eda-unsupervised.md)

Quy trình rà ngập theo khung 3 giờ xếp hạng vùng mưa IFS trước rồi mới dùng địa hình, sông rạch IRD và WorldCover để xếp ô trong vùng được chọn. [Đặc tả quy trình vùng trước](../docs/specs/2026-12-06-hcm-cu-ra-ngap-ifs-truoc.md)

### Feature engineering từ Open-Meteo

Chạy hai lệnh sau khi đã có bảng vùng–ngày và ô–ngày cơ sở. Bước dựng lại với `--replace` ở trên sẽ tạo lại hai bảng cơ sở, nên chạy lại bước ghép này sau mỗi lần dựng lại.

```bash
.venv/bin/python src/download_hcm_old_weather_features.py
.venv/bin/python src/build_hcm_old_weather_features.py
```

- **Raw** lưu JSON gốc và manifest xác định lượt chạy, model, lưới yêu cầu và kích thước tệp. Script tải tiếp từ cache và lưu ba ngày trước kỳ nghiên cứu để tính mưa 72 giờ.
- **Interim** dùng `weather_feature_forecasts_hourly.parquet` để tra lượt IFS, các giờ hiệu lực và đường dẫn tệp gốc. Dùng `weather_historical_hourly.parquet` để tra lưới nguồn của từng chuỗi lịch sử và `tide_daily.parquet` để tra giờ phát bản tin và giờ đỉnh triều.
- **Processed** cập nhật hai bảng `unsupervised_*_daily.parquet` bằng feature dự báo. `weather_historical_daily.parquet` phục vụ đối chiếu hồi cứu bằng ERA5, ERA5-Land và Historical Forecast. Sử dụng `input_sets` trong `weather_feature_engineering_summary.json` để chọn cột đầu vào và giữ cùng các khóa đủ dữ liệu khi so sánh các nhóm.

[Thiết kế feature](../docs/specs/2026-12-04-hcm-cu-feature-engineering-open-meteo.md) · [Audit sau khi ghép](../docs/specs/2026-12-04-hcm-cu-audit-feature-engineering.md)

### Tiền xử lý theo khung 3 giờ

Sau khi tính đặc trưng thời tiết theo giờ, chạy từ `didung-flood-ml`.

```bash
.venv/bin/python src/build_hcm_old_3h.py
```

Script đọc `data/annotations/cell_label_reviews_3h.parquet` và đối chiếu với `data/interim/label_reviews.csv`. Có thể chọn bản rà khác bằng `--labels`. Bản rà chứa quyết định gán khung và bằng chứng đã kiểm tra ở cấp ô. Cột `target` là nhãn 3 giờ. Một dòng xác nhận khô cần ghi trạng thái `confirmed`, `observed_state=dry_for_window`, `slot_evidence=verified_dry_coverage`, nguồn và khoảng quan sát phủ cả khung.

Đầu ra ở `data/processed/hcm_old_3h_v1/` gồm lịch khung, mưa dự báo theo vùng, mốc triều theo trạm, thời tiết lịch sử và nhãn ô–khung. `manifest.json` ghi đường dẫn và SHA-256 của nguồn và kết quả. `quality_report.json` ghi độ phủ từng bảng. Các bảng thời gian dùng chung khóa `local_date, slot_id`. Dùng `terrain_cells.parquet` để nối ô với vùng IFS.

Nếu nguồn đã được chỉnh sửa, dùng `--output data/processed/hcm_old_3h_v2` để lưu lần chạy mới. Chọn các bảng ngày làm đầu vào khi cần chạy lại quy trình ngày. [Đặc tả khung 3 giờ](../docs/specs/2026-12-05-hcm-cu-label-khung-3-gio.md)

### Rà ngập theo vùng IFS trước, ô lưới sau

Sau bước 3 giờ, chạy lệnh sau từ `didung-flood-ml`. Các bản tải cần dùng là `data/raw/worldcover/ESA_WorldCover_10m_2021_v200_N09E105_Map.tif`, `data/raw/osm/hcm_old_roads.overpass.json`, `data/raw/boundaries/hcm_wards_2025.geojson` và lớp sông rạch trong gói IRD hiện có. URL, tham số tải OSM và SHA-256 nằm trong manifest kết quả. Bản đồ đường OSM dùng ảnh chụp lưới đường tháng 6/2026. [ESA WorldCover](https://esa-worldcover.org/en/data-access) · [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright) · [Nguồn đa giác hành chính](https://www.tinhthanhpho.com/en/api-docs)

```bash
.venv/bin/python src/build_hcm_old_flood_review.py
```

| Tệp trong `data/processed/hcm_old_zone_review_v1/` | Dùng khi |
| --- | --- |
| `zone_priority_3h.parquet` | Dò ngày và khung, lọc `zone_selected=true`, đọc mưa, mốc triều, hạng, nhóm đồng hạng và tên phường/xã gợi ý ở cột `search_area_hint`. |
| `zone_history_daily.parquet` | Tổng hợp mưa, triều, số khung được ưu tiên và số ô có bằng chứng theo ngày × vùng. |
| `cell_review_queue_3h.parquet` và `cell_features.parquet` | Xem danh sách ô ưu tiên hoặc đối chiếu trong vùng được chọn, kèm độ trũng, tỷ lệ xây dựng và khoảng cách sông rạch. |
| `cell_addresses.parquet` | Tra `cell_id`. Đọc `address_match` để phân biệt đường trong ô, đường gần ô và vị trí theo tọa độ. Một ô có thể có nhiều dòng địa chỉ gợi ý. |
| `flood_observation_log.parquet` và `verified_cell_flood_3h.parquet` | Kiểm chứng ghi nhận gốc theo ngày, khung, ô hoặc vùng tùy độ chính xác. Bảng thứ hai chỉ có các khóa ô–khung đã xác minh được giá trị nhãn, kèm nguồn và vị trí trong danh sách ưu tiên. |

`config/hcm_old_flood_sources_2025.json` lưu ghi nhận tra từ web và lý do giới hạn vị trí, giờ. Nguồn chỉ nêu tuyến hoặc nêu thời gian thiếu chính xác được giữ trong nhật ký. Ngày, khung hoặc ô chưa có ghi nhận vẫn là chưa quan sát. Khi thêm ghi nhận đã rà, lưu lần chạy mới bằng `--output data/processed/hcm_old_zone_review_v2`. [Kết quả, các hàm xử lý và ví dụ tra cứu](../docs/specs/2026-12-06-hcm-cu-ra-ngap-ifs-truoc.md)

### Mở rộng độ phủ bằng chứng MODIS

Chạy `.venv/bin/python src/extend_hcm_old_modis.py` sau tiền xử lý. Script dùng tọa độ tâm ô để xác minh chỉ số pixel và đọc bốn lớp gốc MCDWD cùng các lớp đếm mẫu. File `modis_extended_evidence_utc.parquet` ghi nguồn và khoảng UTC của quan sát. File `modis_extended_cell_coverage.parquet` cho phép tìm ô còn thiếu theo tọa độ. Dùng cửa sổ nhiều ngày để rà sự kiện, theo thời gian ghi trong từng dòng. [Báo cáo độ phủ mở rộng](reports/modis-phu-mo-rong-hcm-cu.md) · [Hướng dẫn NASA MCDWD](https://www.earthdata.nasa.gov/s3fs-public/2025-03/MCDWD_VCDWD_UserGuide_RevE_03.24.25.pdf?VersionId=.pmxvBcF8.aKKn57.4P3wbn5VM6zFVrd#page=25)

Dùng `modis_extended_evidence_utc.parquet` làm nguồn dữ liệu vệ tinh đầy đủ. Tệp `label_reviews.csv` chỉ cần các khóa có nội dung rà thủ công, kèm thông tin vệ tinh đã gắn cho những khóa đó nếu có. Đọc thời gian bằng chứng theo khoảng UTC trong bảng MODIS. Khi đối chiếu sự kiện, quy đổi giờ địa phương sang UTC để chọn cửa sổ quan sát thích hợp. Tiện ích `src/update_modis_label_reviews.py` dùng cho trường hợp cần xuất CSV gộp bằng chứng vệ tinh trong một bản sao dữ liệu.

Trong `label_reviews.csv`, `flood_label` nhận `1` khi xác nhận ngập trong ô và ngày, `0` khi đủ bằng chứng xác nhận khô theo cửa sổ đánh giá, hoặc để trống khi chưa đủ bằng chứng. Đọc `review_status` và `observed_state` để phân biệt ca đã xác nhận, đầu mối chưa định vị được và quan sát khô tại một thời điểm. `event_id` định danh ca ghi nhận. Khi nhiều ca có chung đợt thời tiết, dùng `event_group_id` để giữ chúng trong cùng một tập đánh giá. `observed_time_note` giải thích các giờ gần đúng hoặc còn thiếu. `location_wkt_wgs84` lưu điểm hoặc đoạn dùng để đối chiếu vị trí theo thứ tự kinh độ, vĩ độ. Các đoạn tim đường dẫn xuất từ OpenStreetMap có nguồn trong `location_ref`. [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright)

## Hướng dẫn lưu trữ cho pipeline thí điểm

Các lệnh, tệp và notebook dưới đây mô tả bộ thí điểm. Dữ liệu mưa một điểm, kết quả thăm dò VIIRS, ranh TP.HCM sau sáp nhập, các bản sao cũ và bản CSV gộp MODIS được lưu cục bộ dưới `.data-archive/before-data-reorganization-*/`. Mỗi tệp trong bản lưu giữ đường dẫn tương đối như khi còn nằm trong `data/`. Để chạy lại bộ thí điểm, khôi phục các tệp tương ứng vào một bản sao của dự án.

Pilot dùng ngày UTC từ **01/09 đến 30/11/2025**, bbox `106.63,10.73,106.72,10.82` (tây, nam, đông, bắc) và điểm lấy mưa `10.7769, 106.7009`. Các lệnh dưới đây chạy trong thư mục `didung-flood-ml`.

```bash
uv venv --python 3.12
uv pip sync --default-index https://pypi.org/simple requirements.txt
.venv/bin/python src/download_data.py weather ird viirs
.venv/bin/jupyter lab
```

`requirements.in` khai báo thư viện EDA và `requirements.txt` khóa phiên bản đã giải từ PyPI cho Python 3.12 trên Linux. Rasterio đọc được NASADEM HGT. Dùng `pyhdf.SD` cho HDF4 của MODIS vì wheel Rasterio đang cài thiếu driver HDF4. [PyPI](https://pypi.org/) · [uv](https://docs.astral.sh/uv/pip/compile/) · [pyhdf](https://hdfeos.github.io/pyhdf/modules/SD.html)

## Tải NASA

```bash
.venv/bin/python src/download_data.py nasadem modis --earthdata-token-file /path/to/private-token-file
```

Script cũng đọc biến môi trường `EARTHDATA_TOKEN`. Với LAADS, đăng nhập qua [tệp MODIS mẫu](https://ladsweb.modaps.eosdis.nasa.gov/archive/allData/61/MCDWD_L3/2025/244/MCDWD_L3.A2025244.h28v07.061.2025346202605.hdf) để xử lý yêu cầu quyền truy cập hoặc điều khoản nếu xuất hiện. [NASA Earthdata Login](https://urs.earthdata.nasa.gov/documentation/for_users/user_token) · [Hướng dẫn tải LAADS](https://ladsweb.modaps.eosdis.nasa.gov/learn/download-files-using-edl-tokens/)

## Dữ liệu và manifest

- `data/raw/modis/` dùng danh mục LAADS Collection 6.1, tile `h28v07`. `inventory.json` lưu ngày, URL và kích thước NASA công bố. [Kho MODIS](https://ladsweb.modaps.eosdis.nasa.gov/archive/allData/61/MCDWD_L3/)
- `data/raw/nasadem/` lưu ZIP NASADEM HGT V001 và metadata CMR. [NASA Earthdata Search](https://search.earthdata.nasa.gov/search?q=NASADEM) · [CMR API](https://cmr.earthdata.nasa.gov/search/site/docs/search/api.html)
- `data/raw/weather/` lưu JSON từ Open-Meteo và hai CSV để mở nhanh. Historical Forecast bắt đầu từ 29/08 để đủ 72 giờ trước pilot. Single Runs lưu bốn lần khởi tạo ECMWF IFS mỗi ngày (00, 06, 12, 18 UTC), mỗi lần 72 giờ. Timestamp khởi tạo chưa xác định thời điểm dự báo thực sự khả dụng. [Historical Forecast](https://open-meteo.com/en/docs/historical-forecast-api) · [Single Runs](https://open-meteo.com/en/docs/single-runs-api)
- `data/raw/ird/` lưu bộ IRD DataSuds V1 đúng định dạng gốc, metadata và checksum MD5 của từng tệp. Giấy phép CC BY-NC 4.0. [Dataset IRD](https://doi.org/10.23708/8Y16HU) · [Dataverse Data Access API](https://guides.dataverse.org/en/6.11/api/dataaccess.html)
- `data/raw/viirs/` lưu kết quả tìm granule của hai sản phẩm VIIRS NRT. NASA CMR trả 0 granule trong pilot. [NASA Flood Products](https://doi.org/10.5067/MODIS/MCDWD_L3_NRT.061)

`data/manifests/` ghi trạng thái, URL, kích thước, SHA-256 và thời điểm lưu tệp. Có thể chạy lại theo nguồn để tiếp tục tải. Mỗi nguồn nên có một tiến trình tải tại một thời điểm.

## Tiền xử lý thành bảng ô lưới × ngày

Chạy từ thư mục `didung-flood-ml`.

```bash
.venv/bin/python src/preprocess_data.py
```

- **Raw** là dữ liệu nguyên gốc đã tải trong `data/raw/`. Giữ lại để đối chiếu và chạy lại.
- **Interim** là bảng trung gian đã chuẩn hóa theo từng nguồn. `terrain_cells.parquet` có một dòng mỗi ô, `weather_daily.parquet` có một dòng mỗi ngày địa phương, `ird_observations.parquet` có một dòng mỗi quan sát IRD, và `modis_cell_day_utc.parquet` có một dòng mỗi ô × ngày UTC có tệp đọc được.
- **Processed** là dữ liệu đã ghép theo mục đích sử dụng. `pilot_cell_daily.parquet` phục vụ EDA và rà nhãn. `pilot_cell_training.parquet` chỉ chứa khóa, mã đợt, feature đã chọn và nhãn đã rà ở các dòng đủ đầu vào. `preprocess_summary.json` ghi phạm vi, cột feature, số dòng và các vấn đề đầu vào.

Mỗi dòng processed có khóa `cell_id` × `local_date`. `cell_id` lấy từ hàng và cột gốc của lưới MODIS h28v07 (kích thước danh nghĩa 250 m). Ngày dự báo bắt đầu lúc 00:00 giờ TP.HCM. `elevation_mean_m` và `elevation_min_m` đến từ NASADEM. `forecast_rain_sum_mm` và `forecast_rain_max_hour_mm` đến từ Open-Meteo Single Runs. Chuỗi mưa hiện có một vị trí lưới nên giá trị mưa được dùng chung giữa các ô trong cùng ngày. Các cột IRD, MODIS và nguồn tham chiếu nằm trong bảng EDA, ngoài danh sách feature dự báo. [Lưới MODIS](https://ladsweb.modaps.eosdis.nasa.gov/missions-and-measurements/products/MCDWD_L3) · [Open-Meteo ECMWF](https://open-meteo.com/en/docs/ecmwf-api)

### Múi giờ và cách tính bốn feature

- `local_date` là ngày lịch tại `Asia/Ho_Chi_Minh` (UTC+7). `decision_at_local` và `forecast_end_local` ghi 00:00 đầu ngày và 00:00 ngày kế tiếp. Hai cột `decision_at_utc` và `forecast_end_utc` ghi đúng các thời điểm đó bằng UTC để tra JSON Open-Meteo. Ví dụ, ngày **22/11** theo giờ TP.HCM bắt đầu lúc **17:00 UTC ngày 21/11** và kết thúc lúc **17:00 UTC ngày 22/11**.
- `daily_forecast()` chọn run đủ điều kiện tại đầu cửa sổ và lấy các giá trị mưa kết thúc từ **01:00 giờ TP.HCM đến 00:00 hôm sau**. Mỗi giá trị là lượng mưa trong giờ liền trước. Cộng các giá trị để lấy `forecast_rain_sum_mm`, lấy giá trị lớn nhất để có `forecast_rain_max_hour_mm`. Bảng lưu giờ khởi tạo và giờ khả dụng giả định theo cả hai múi giờ. [Open-Meteo ECMWF](https://open-meteo.com/en/docs/ecmwf-api)
- `terrain_features()` lấy các pixel NASADEM hợp lệ giao từng ô MODIS. `Resampling.average` tính trung bình có trọng số theo phần pixel đóng góp. `Resampling.min` chọn cao độ nhỏ nhất trong các pixel đóng góp. Cùng một ô giữ hai giá trị này qua mọi ngày. [GDAL về cách gom pixel](https://gdal.org/en/stable/programs/gdalwarp.html)
- IRD giữ nguyên ngày lịch mà nguồn ghi nhận. `assemble_cell_days()` tra MODIS theo hai ngày UTC thực tế giao với cửa sổ địa phương. Các giá trị đó phục vụ đối chiếu vì tệp ngày UTC có thể bao gồm quan sát ngoài cửa sổ địa phương.

| Vấn đề | Hàm trong `src/preprocess_data.py` | Cách xử lý |
| --- | --- | --- |
| Tệp tải thiếu hoặc lệch kích thước | `available_asset()`, `load_rain_runs()`, `modis_evidence()` | Đối chiếu manifest của Single Runs và MODIS. Ghi vấn đề vào báo cáo, giữ ngày trong lịch đầy đủ. |
| Mưa thiếu, âm hoặc sai định dạng | `load_rain_runs()`, `daily_forecast()` | `pd.to_numeric()` và `np.isfinite()` chuyển giá trị lỗi về thiếu. `reindex()` so với 24 giờ cần dự báo. `sum(min_count=24)` chỉ tính tổng khi đủ 24 giá trị. Mưa bằng 0 giữ nguyên. |
| Chọn nhầm lượt dự báo sau giờ ra quyết định | `daily_forecast()` | Chọn run mới nhất có đủ mốc giờ với `run_init + độ trễ ≤ giờ phát`. Mặc định dùng giả định 6 giờ và lưu `availability_basis`. Có thể chạy `--delay-hours 8` để đổi giả định. Giờ công bố lịch sử cần xác minh riêng. |
| Cao độ NoData, cao độ âm hoặc thiếu ZIP | `terrain_features()` | `rasterio.warp.reproject()` bỏ NoData khi lấy trung bình và cực tiểu cho mỗi ô. Giữ cao độ âm hợp lệ. Thiếu ZIP để feature ở dạng thiếu. |
| IRD trùng mã, thiếu ngày, lệch năm hoặc thiếu nguồn kiểm chứng | `ird_observations()` | `duplicated(keep=False)` đánh dấu mọi dòng cùng mã. Ngày thiếu giữ `NaT`. Tra `Source_id` để phân biệt thiếu mã, thiếu tham chiếu, nhiều tham chiếu và có tham chiếu chưa xác minh. Ô gắn cho một điểm IRD là vị trí danh nghĩa để rà, kể cả khi độ chính xác vị trí thấp. |
| Vệ tinh thiếu bằng chứng quan sát | `read_modis_window()`, `modis_evidence()`, `assemble_cell_days()` | Kiểm tra lưới và khoảng ngày UTC trong HDF, giữ mã 255 và cờ `insufficient_observation`. Mã 0 là không phát hiện nước trong quan sát. Hai ảnh UTC giao ngày địa phương được lưu riêng để đối chiếu, vì mỗi ảnh có thể chứa quan sát ngoài cửa sổ địa phương. |
| Thiếu nhãn dương hoặc âm đã xác nhận | `reviewed_labels()`, `assemble_cell_days()` | Ghép theo khóa duy nhất với `merge(validate="one_to_one")`. Chỉ nhận nhãn 0 hoặc 1 từ bảng rà có nguồn và lý do. Giữ mọi trường hợp chưa rõ trong bảng EDA và chỉ đưa dòng đủ feature và có nhãn đã rà vào bảng training. |
| Thiếu VIIRS hoặc bảng triều đã rà | `main()` | Ghi trạng thái vào báo cáo. Bộ feature hiện dùng mưa và địa hình. |

[pandas về ghép bảng](https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.merge.html) · [Rasterio về quy chiếu raster](https://rasterio.readthedocs.io/en/stable/topics/reproject.html) · [PyHDF](https://hdfeos.github.io/pyhdf/modules/SD.html) · [Open-Meteo Single Runs](https://open-meteo.com/en/docs/single-runs-api) · [IRD DataSuds](https://doi.org/10.23708/8Y16HU)

### Từ bảng ô × ngày đến đầu vào của mô hình

Trong bảng EDA, `assemble_cell_days()` tính `features_complete` bằng `notna().all(axis=1)` trên bốn cột dự báo. Cột `training_eligible` bằng True khi dòng vừa đủ feature vừa có nhãn đã rà. Ví dụ, một ô có đầy đủ cao độ và mưa nhưng chỉ có báo cáo IRD chưa xác minh sẽ có `features_complete=True`, `label_status="unreviewed_ird_report"` và `training_eligible=False`. Khi cần tìm nguyên nhân thiếu đầu vào, xem `missing_rows_by_feature` trong báo cáo JSON. [pandas DataFrame.notna](https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.notna.html)

Đọc bảng tabular từ thư mục `didung-flood-ml` như sau. Danh sách feature trong báo cáo giữ đúng thứ tự cột đầu vào. Khóa ô và ngày dùng để định vị kết quả, còn mã đợt dùng để chia tập đánh giá.

```python
import json
from pathlib import Path

import pandas as pd

processed = Path("data/processed")
summary = json.loads((processed / "preprocess_summary.json").read_text(encoding="utf-8"))
training = pd.read_parquet(processed / "pilot_cell_training.parquet")
X = training[summary["feature_columns"]]
y = training["flood_label"]
```

### Đọc bảng và bổ sung nhãn đã rà

```python
import pandas as pd

eda = pd.read_parquet("data/processed/pilot_cell_daily.parquet")
print(eda.loc[eda["ird_report_count"].gt(0), ["cell_id", "local_date", "label_status"]])
```

Khi có bằng chứng ở đúng ô và đúng ngày địa phương, có thể gửi một CSV UTF-8 qua `--reviewed-labels PATH`. Dùng các cột sau.

```text
cell_id,local_date,flood_label,event_id,source_ref,reason
```

`local_date` có dạng `YYYY-MM-DD`. Để nhãn trống nếu chưa xác định được. Gán `1` khi xác nhận ngập và ghi mã đợt `event_id` để giữ cả đợt trong cùng một tập đánh giá. Gán `0` khi có nguồn xác nhận không ngập trong ô và cửa sổ dự báo. Mỗi nhãn cần `source_ref` và `reason`. Bảng training có thể rỗng khi chưa có nhãn đã rà. Trước khi huấn luyện và chấm điểm, kiểm tra số đợt độc lập và độ phủ của cả hai lớp theo từng khoảng thời gian.

### Lưới rà soát toàn TP.HCM

Lưới theo polygon `VN79` của bộ ranh giới GSO do OCHA/HDX công bố, phiên bản 02 sau sắp xếp năm 2025. Giữ nguyên hình học và chỉ số hàng, cột của pixel MODIS có phần diện tích giao với thành phố. Ô lớn `h28v08` phủ Côn Đảo, ô lớn `h28v07` phủ phần phía bắc vĩ tuyến 10°B. [Ranh giới GSO/HDX](https://data.humdata.org/dataset/cod-ab-vnm) · [Hướng dẫn lưới MODIS](https://www.earthdata.nasa.gov/s3fs-public/imported/MCDWD_UserGuide_RevB.pdf#page=26)

Đặt [gói dữ liệu GeoJSON](https://data.humdata.org/dataset/3cb544a9-9d04-4f54-94e2-93230efd8ceb/resource/048a6012-a8c2-4fa9-be87-cb6c01e9afbf/download/vnm_admin_boundaries.geojson.zip) vào `data/raw/boundaries/vnm_admin_boundaries.geojson.zip` và chạy từ thư mục `didung-flood-ml`.

```bash
.venv/bin/python src/build_citywide_grid.py
```

Kết quả nằm trong `data/interim/citywide/`.

- `cell_lookup.gpkg` có hai lớp `city_boundary` và `city_cells`. Dùng `cell_id` để tra ô trên QGIS hoặc ghép với CSV.
- `label_reviews.csv` chứa các cặp ô–ngày từ 01/09 đến 30/11/2025 theo giờ Việt Nam. Các dòng đã rà ở thí điểm được sao chép theo đúng khóa. Ô–ngày mới bắt đầu với nhãn và nguồn trống.
- `grid_summary.json` lưu nguồn ranh giới, SHA-256 của gói dữ liệu, số ô theo tile và số dòng theo trạng thái nguồn.

Dùng `--output` để ghi vào một thư mục mới khi cần tạo lại. Thư mục citywide phục vụ rà soát nguồn. Chuỗi thời tiết, địa hình và bảng feature hiện dùng phạm vi của pipeline thí điểm.

### Bộ dữ liệu thí điểm Bình Quới–Thanh Đa

Từ thư mục `didung-flood-ml`, chạy `.venv/bin/python src/build_thanh_da_pilot.py` để dựng lại `data/processed/thanh_da_pilot_v1/` từ các bản tin KTTV trong `data/raw/tide/hcm`, bản chụp OSM `data/raw/osm/thanh_da_landmarks.osm.json` và bộ rà vùng IFS. Danh mục ghi nhận nằm trong `config/thanh_da_pilot_evidence.json`. Manifest ghi checksum đầu vào và đầu ra. `pilot_unsupervised_core_3h.parquet` là bảng số hoàn chỉnh cho phân tích không giám sát. Các tên biến dùng để học nằm trong `quality_report.json`. [Cách dùng dữ liệu, bằng chứng và điều kiện cho nhãn khô](../docs/specs/2026-12-06-hcm-cu-ra-ngap-ifs-truoc.md#kết-quả-gom-dữ-liệu-thí-điểm-bình-quớithanh-đa)

Lần rà nguồn công khai tiếp theo chạy bằng `.venv/bin/python src/build_thanh_da_pilot.py --public-followup` và xuất vào `data/processed/thanh_da_pilot_v2/`. [Danh mục nguồn bổ sung](config/thanh_da_public_followup.json) lưu cả các nguồn thiếu bằng chứng. Năm ghi nhận bổ sung xác nhận thêm ba vùng–khung, gồm 06–09 giờ và 21–24 giờ ngày 24/10, cùng 18–21 giờ ngày 06/11. Vị trí trong các nguồn này chỉ xác định được ở cấp vùng. Tập nhãn ô có sáu ca ngập từ hai đợt, chưa có ca khô được quan sát suốt khung.

### Nguồn công khai cho 12 tuyến chịu triều ở TP.HCM cũ

Chạy `.venv/bin/python src/build_hcm_old_flood_review.py --hotspot-supplement` từ thư mục `didung-flood-ml`. Bản bổ sung đọc `config/hcm_old_tidal_hotspots_public_2025.json` và ghi ra `data/processed/hcm_old_zone_review_v2/`. Bảng `labeled_cell_examples_3h.parquet` ghép nhãn đã kiểm chứng với các biến dự báo khả dụng tại 00:00 và đặc trưng ô. Xem `example_features` trong `quality_report.json` để chọn cột đầu vào. [Rà nguồn theo tuyến](../docs/specs/2026-12-06-hcm-cu-ra-ngap-ifs-truoc.md#rà-nguồn-theo-danh-sách-12-tuyến-tphcm-cũ)

### Theo dõi bổ sung 570 nhãn kiểm chứng

Chạy `.venv/bin/python src/build_hcm_old_flood_review.py --public-collection` từ thư mục `didung-flood-ml`. Bản v3 đọc thêm `config/hcm_old_public_label_collection_2025.json` và hai ảnh chụp hình học OSM trong `data/raw/osm/`. Có thể khôi phục các đối tượng từ [way 1184882598](https://api.openstreetmap.org/api/0.6/way/1184882598/full.json) và [way 1023330892](https://api.openstreetmap.org/api/0.6/way/1023330892/full.json). Manifest ghi các tệp đã dùng. Chạy với `--output` trỏ tới một thư mục phiên bản mới khi có thêm nguồn đã kiểm chứng.

`data/processed/hcm_old_zone_review_v3/new_verified_examples_3h.parquet` chứa các khóa ô–ngày–khung tăng thêm so với v2. Mục `collection_progress` trong `quality_report.json` đếm riêng số ngập và số khô có nhãn. Nhãn khô cần quan sát liên tục mặt đường trong cả khung tại vị trí có phạm vi quan sát xác định. Bản tin dự báo, danh mục vị trí thường ngập và ảnh chụp tại một thời điểm được giữ làm nguồn rà soát.

Chạy `.venv/bin/python src/build_hcm_old_flood_review.py --ird-review` để dựng v4 từ bản IRD DataSuds V1 và [danh mục đối chiếu bài gốc](config/hcm_old_ird_review_2025.json). Trong `data/processed/hcm_old_zone_review_v4/`, `ird_source_review.parquet` ghi kết quả rà từng quan sát IRD, `ird_new_verified_examples_3h.parquet` chứa ô–khung mới so với v3, còn `new_verified_examples_3h.parquet` tiếp tục đếm tiến độ từ v2. [Bộ dữ liệu IRD](https://doi.org/10.23708/8Y16HU)

Chạy `.venv/bin/python src/build_hcm_old_flood_review.py --map-followup` để dựng v5 từ [danh mục bài hiện trường tìm theo các tuyến trên bản đồ](config/hcm_old_flood_map_followup_2025.json). Bảng `map_new_verified_examples_3h.parquet` trong `data/processed/hcm_old_zone_review_v5/` chứa các ô–khung tăng thêm so với v4.
