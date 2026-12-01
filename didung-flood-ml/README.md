# Môi trường EDA ngập DiDung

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
