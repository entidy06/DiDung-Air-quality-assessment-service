# Môi trường EDA ngập DiDung

## Bộ dữ liệu hiện hành cho học không giám sát

Chạy từ `didung-flood-ml`. Dữ liệu dùng địa giới TP.HCM trước sáp nhập và ngày địa phương từ 01/09 đến 30/11/2025.

Bản tải gốc cần có GADM `gadm41_VNM_1.json.zip` trong `data/raw/boundaries`, ba tile NASADEM đã nêu trong audit, JRC `occurrence_100E_20N_v1_5_2024.tif` trong `data/raw/water`, cùng tệp MODIS và IRD theo quy trình tải bên dưới. Trình đọc bản tin triều dùng Poppler `pdftotext`.

```bash
.venv/bin/python src/download_hcm_old_weather.py
.venv/bin/python src/hcm_old_tide.py
.venv/bin/python src/preprocess_hcm_old.py --replace
```

Lệnh cuối dựng lại `data/interim` và `data/processed`, lưu bản trước đó vào `data/backups/`. Lần chạy lại giữ các dòng bằng chứng đã nhập trong `data/interim/label_reviews.csv` theo khóa. Tham số `--reviews` cho phép chọn một tệp rà soát khác.

- Dùng `data/processed/unsupervised_zone_daily.parquet` để học theo vùng lưới mưa × ngày. `data/processed/preprocess_summary.json` liệt kê đúng các cột đầu vào và số dòng đủ dữ liệu.
- Dùng `data/processed/unsupervised_cell_daily.parquet` để đưa kết quả về ô–ngày và ưu tiên vị trí theo địa hình. `data/interim/cell_lookup.gpkg` chứa cả lưới và ranh tham chiếu.
- Dùng `data/interim/label_reviews.csv`, `ird_observations.parquet` và `modis_cell_day_utc.parquet` để kiểm chứng. Các bảng đầu vào học không chứa nguồn báo hay nhãn ngập.

[Audit sau khi dựng lại và hướng dẫn đọc script](../docs/specs/2026-12-04-hcm-cu-audit-sau-preprocess.md) · [Audit trước triển khai và đề xuất EDA](../docs/specs/2026-12-04-hcm-cu-eda-unsupervised.md)

### Mở rộng độ phủ bằng chứng MODIS

Chạy `.venv/bin/python src/extend_hcm_old_modis.py` sau tiền xử lý. Script dùng tọa độ tâm ô để xác minh chỉ số pixel và đọc bốn lớp gốc MCDWD cùng các lớp đếm mẫu. File `modis_extended_evidence_utc.parquet` ghi nguồn và khoảng UTC của quan sát. File `modis_extended_cell_coverage.parquet` cho phép tìm ô còn thiếu theo tọa độ. Dùng cửa sổ nhiều ngày để rà sự kiện, theo thời gian ghi trong từng dòng. [Báo cáo độ phủ mở rộng](reports/modis-phu-mo-rong-hcm-cu.md) · [Hướng dẫn NASA MCDWD](https://www.earthdata.nasa.gov/s3fs-public/2025-03/MCDWD_VCDWD_UserGuide_RevE_03.24.25.pdf?VersionId=.pmxvBcF8.aKKn57.4P3wbn5VM6zFVrd#page=25)

## Hướng dẫn lưu trữ cho pipeline thí điểm

Các lệnh, file và notebook dưới đây mô tả bộ thí điểm trước khi tái tạo hai thư mục dữ liệu. Để chạy lại bộ thí điểm, dùng một bản sao dữ liệu và workspace riêng.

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
