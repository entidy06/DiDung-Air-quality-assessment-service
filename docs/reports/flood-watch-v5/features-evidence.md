# V5.5–V5.6 · Dữ liệu ngập theo đoạn đường, 15/12/2026

**34 khóa ngập, 0 khóa không ngập.** Đủ 15 khóa và ID bằng chứng chính của V5.3, thêm 19 khóa. Chưa thể ước tính xác suất ngập hoặc tỷ lệ báo động giả. Xếp hạng trên bản đồ vẫn dùng V5.3. Hai pipeline nghiên cứu chỉ đọc đầu vào đã lưu, không ghi DB.

[Thiết kế](../../specs/2026-12-15-flood-features-evidence.md) · [Danh sách nhãn và URL](labels-v56.csv) · [Đầu vào và SHA-256 V5.5](manifest-v55.json) · [Nguồn, EXIF, SHA-256 và quyết định V5.6](manifest-v56.json)

## V5.5 · Đặc trưng

Kho `didung-flood-ml/reports/flood-watch-v5/v55/` lưu riêng các bảng. Ghép `road` với `weather` qua `zone`, chọn `local_date` và `slot_id` từ 0 đến 7. Giờ Việt Nam, khung `[3 × slot_id, 3 × slot_id + 3)` giờ. Có **25.681 đoạn × 728 khung = 18.695.768 tổ hợp** từ 01/09 đến 30/11/2025. Đây là không gian dự báo, không phải số nhãn.

| Bảng | Kết quả và quy ước |
| --- | --- |
| `road.parquet` | 25.681 đoạn thuộc 14 vùng IFS. Độ trũng và khoảng cách thủy hệ khớp V5.3. Cao độ trung bình, dốc, tỷ lệ xây dựng, nước lâu dài và độ phủ dữ liệu lấy theo chiều dài trong ô; cao độ thấp nhất là min của các ô giao chiều dài dương. Không phải đo mặt đường. |
| `weather.parquet` | 16 vùng gốc × 91 ngày × 8 khung = 11.648 dòng. Đủ tổng 3 giờ, max 1 giờ, số giờ ≥ 0,1 mm và tổng IFS trước khung 6/12/24/72 giờ. Phân vị đủ 11.136; dòng chảy dự báo đủ 8.064. Thiếu để trống. |
| `station_probe.parquet` | 167 khung có đỉnh dự báo tại mỗi trạm Phú An và Nhà Bè. Chọn đỉnh cao nhất trong khung từ bản tin đã phát lúc chốt, tuổi ≤ 24 giờ. Ghép thăm dò 7 vùng Phú An và 4 vùng Nhà Bè, 1.837 dòng trạm–vùng–khung, gồm tích mưa × đỉnh triều. Không rải lên đường. |

- **Giờ chốt:** 00:00 ICT mỗi ngày hồi cứu, độ trễ phát hành IFS giả định 6 giờ. Đối chiếu 37.600 giá trị với 94 tệp JSON Open-Meteo gốc, sai lệch lớn nhất 0 mm. Mốc 00:00 không cộng lặp; dùng 01–24 giờ kết thúc. Tất cả 11.648 khung khớp tổng, max và số giờ mưa V15. Tính lại bốn cửa sổ trực tiếp từ giờ, chênh tối đa 1,43 × 10⁻¹⁴ mm. Tổng trước khung là **dự báo**, kể cả giờ sau chốt nhưng trước khung, không phải quan trắc tương lai.
- **Phân vị** trong vùng: `(số giá trị thấp hơn + 0,5 × số bằng nhau) / tổng`, tham chiếu các khung 3 giờ của tối đa 90 ngày trước ngày dự báo. Cần 7 ngày đủ, có dữ liệu khởi tạo từ 29/08. Bốn ngày đầu tháng 9 chưa đủ.
- **Cấu trúc OSM:** 639 đoạn cầu, 4 hầm, 604 hỗn hợp, 63 dấu hiệu khác tầng/khác loại, 213 giao có thể dưới cầu, 24.158 không có dấu hiệu phân loại. Phân biệt giao cắt với chạy trên cầu, không suy đường bằng từ thiếu thẻ. Snapshot OSM 01/06/2026 áp hồi cứu 2025, có thể lệch thời điểm xây dựng. `candidate` có 5.286 ứng viên không gian; `verified_station` rỗng toàn bộ. Không dùng ứng viên thay liên kết xác minh.
- **Local:** snapshot Supabase Local lúc 08:26:26 ngày 15/12, 966 đầu vào duy nhất, revision `52001`. Hai khung 06:00–09:00 và 09:00–12:00 cùng chốt 06:00. Đủ 14/14 vùng mưa đúng hạn; `received_at`, phiên, SHA và mưa khớp audit, mã phiên khớp V5.4 với 25.681 hạng mỗi khung. Đủ tổng trước 6/12/24 giờ ở 14 vùng, 72 giờ và phân vị ở 5 vùng (23.623 đoạn). Chín vùng còn lại không điền giả. Bảng `local-8b53ab8364393782.parquet` chụp riêng, không áp lại giờ nhận vào hồi cứu. URL bản tin 15/12 trả 404 khi rà trước 08:40; không thay bản tin cũ.

## V5.6 · Bằng chứng và nhãn

Kho `v56/` lưu `evidence.parquet` (tất cả quyết định), `labels.parquet` và `labels.csv` (mỗi khóa nhận một lần), `features.parquet` (đặc trưng của các khóa nhận, ghép bằng `segment`, `local_date`, `slot_id`). Tách URL, thời điểm quan sát, `reported_driver`, độ sâu và nhãn khỏi đặc trưng. Hai cột triều đã xác minh và tương tác ở đường đều `NULL`.

**280 hồ sơ**: 255 ID từ 287 dòng V15, 18 bổ sung từ pilot 500 m (46 kế thừa đã có), 4 ghi nhận báo chí và 3 định vị ảnh. Không quy 80 ô–khung ngập V15 thành 80 ca đường. Bản tải `v56-sources/` có 55 HTML và 19 ảnh; tải lại 19/19 ảnh trùng SHA-256. Không phải mọi hồ sơ trong kho đều đã rà được đến đoạn.

| Giai đoạn | Khóa V5.3 | Thêm | Tổng | Đoạn | Nhóm đợt |
| --- | ---: | ---: | ---: | ---: | ---: |
| Tháng 9–10/2025 | 10 | 9 | 19 | 12 | 8 |
| Tháng 11/2025, đã xem | 5 | 10 | 15 | 13 | 5 |
| Toàn kỳ, đếm duy nhất | 15 | 19 | 34 | 24 | 13 |

- `1` nghĩa là có ngập tại **một phần** của đoạn trong khung. Đối chiếu tên đường, vùng, tầng, hình học hệ EPSG:32648. Điểm/đường phải nằm trọn trong dung sai 0,5 m; vùng định vị đã rà phải giao chiều dài dương đúng một đoạn cùng tên. Đoạn hỗn hợp kiểm tra thêm vị trí so với cầu/hầm. Không trải ngập dọc cả tuyến. Ví dụ [Trần Xuân Soạn](https://tuoitre.vn/trieu-cuong-dat-dinh-nguoi-dan-tp-hcm-lai-bi-bom-gio-tan-tam-20250910182800657.htm) dưới cầu Tân Thuận 2 ngày 10/09, không gán lên cầu.
- 34 khóa chính từ 26 bài trên 23 tên đường, 4 vùng, 20 ngày. 3 nguồn phụ trùng khóa có `primary_id` (Phạm Hữu Lầu, Trần Xuân Soạn, Bùi Viện). 1 hình học Mã Lò cần rà mặt cầu, 1 vị trí 3 Tháng 2 khớp nhiều đoạn, 32 chưa rõ đường/phạm vi, 1 thiếu cả giờ và phạm vi, 34 không xác nhận ngập, 167 chưa rà đến đoạn, 7 khô thiếu độ phủ. Không cấp nhãn cho các dòng này.
- **Độ tin cậy thời gian** là phân loại định tính: 6 giờ ảnh EXIF (giả định ICT), 17 mốc theo tường thuật, 11 khoảng suy từ ngữ cảnh. Hai mốc có thể là giới hạn bất định, không phải thời lượng ngập. Nếu loại nhóm suy giờ, còn 23 khóa trên 14 đoạn, 8 nhóm đợt. Ví dụ [ảnh 04/11](https://thanhnien.vn/mua-lon-toi-411-nhieu-tuyen-duong-o-trung-tam-tphcm-menh-mong-nuoc-185251105002307463.htm): Lê Thánh Tôn 22:22:12, Nguyễn An Ninh 22:29:28, Phạm Ngũ Lão 22:44:14. Cùng nhóm với Lê Lai, không tách sang hai tập học và kiểm tra.
- **Diễn giải:** 23 ca được nguồn gắn với mưa, 11 với triều. Chỉ 7 ca có mô tả độ sâu, gồm cả so sánh định tính hoặc cực đại cả đợt. `event_id` là nhóm chống chia trùng đợt, không chứng minh tác nhân hay tính độc lập; giữ `source_event_id` gốc. 21/34 khóa nằm cùng một vùng IFS. 7/34 ca ngập có IFS dự báo 0 mm/3 giờ, gồm 5 ca báo gắn với mưa. Không lấy mưa bằng 0 làm nhãn khô.
- **Điểm chặn V5.7:** `0` cần quan sát liên tục cả 180 phút, đủ phạm vi đoạn. Bốn quan sát khô V15 (gồm [15B lúc 17:28:53 ngày 19/11](https://thanhnien.vn/trieu-cuong-dat-dinh-o-tphcm-mot-so-tuyen-duong-o-khu-nam-lai-ngap-185251119185320274.htm)) và ba ghi nhận Trần Xuân Soạn [25/11](https://dantri.com.vn/thoi-su/nhieu-tuyen-duong-khu-nam-tphcm-het-ngap-trong-ngay-dong-cong-ngan-trieu-20261125213156303.htm), [27/11](https://tuoitre.vn/mua-lon-bat-ngo-o-tphcm-nhieu-duong-ngap-duong-tran-xuan-soan-khong-bi-anh-huong-100261127203725456.htm), [28/11/2026](https://tuoitre.vn/mua-to-dung-thoi-diem-trieu-cuong-cao-o-tphcm-du-an-ngan-trieu-lien-phat-huy-tac-dung-100261128170153756.htm) đều giữ `NULL`. Ba ca 2026 còn nằm ngoài kỳ, sau thử vận hành cống. Hai cổng dữ liệu mở và giao thông TP.HCM hết thời gian chờ; chưa xác nhận kho camera đủ 3 giờ. Cần lấy nhật ký giám sát có phạm vi, giờ và khoảng mất tín hiệu, cả lúc mưa/triều lẫn bình thường; giữ riêng đợt mới cho kiểm định. Chưa học V5.7.

## Tái lập từ gốc repo

Cần môi trường Python và kho dữ liệu local đã khóa, gồm cả `v56-sources/` ngoài Git. Hai lệnh đầu tái lập hồi cứu; lệnh cuối đọc phiên hiện hành của watcher và chỉ tạo bảng local V5.5. Không chạy lại đồng bộ hoặc học V5.3.

```sh
didung-flood-ml/.venv/bin/python didung-flood-ml/src/flood_features_v55.py
didung-flood-ml/.venv/bin/python didung-flood-ml/src/flood_evidence_v56.py
didung-flood-ml/.venv/bin/python didung-flood-ml/src/flood_features_v55.py --local
```

Chạy lại cùng snapshot cho SHA-256 trùng **10/10 tệp** gồm 2 manifest, 7 Parquet và 1 CSV. Các bản `manifest-v55.json`, `manifest-v56.json`, `labels-v56.csv` bên cạnh báo cáo là bản chụp. SHA Ridge V2 (JSON chuẩn hóa bằng JS), V5.0, V5.3 và `segments.parquet` khớp mốc trước V5.5.

Nguồn: [Open-Meteo Single Runs](https://open-meteo.com/en/docs/single-runs-api), [mưa theo giờ](https://open-meteo.com/en/docs), [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright) ([bridge](https://wiki.openstreetmap.org/wiki/Key:bridge), [tunnel](https://wiki.openstreetmap.org/wiki/Key:tunnel), [layer](https://wiki.openstreetmap.org/wiki/Key:layer)), [IRD DataSuds V1](https://doi.org/10.23708/8Y16HU) CC BY-NC 4.0, [pandas](https://pandas.pydata.org/docs/reference/api/pandas.Series.rolling.html), [NumPy](https://numpy.org/doc/stable/reference/generated/numpy.searchsorted.html), [GeoPandas](https://geopandas.org/en/stable/docs/reference/api/geopandas.sindex.SpatialIndex.query.html), [Shapely](https://shapely.readthedocs.io/en/stable/strtree.html), [Pillow](https://pillow.readthedocs.io/en/stable/reference/Image.html), [Beautiful Soup](https://www.crummy.com/software/BeautifulSoup/bs4/doc/), [Python hashlib](https://docs.python.org/3/library/hashlib.html). URL từng bài, ảnh và bản tin nằm trong CSV, manifest V5.6 và `station_probe.parquet`.
