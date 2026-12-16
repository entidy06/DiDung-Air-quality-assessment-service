# DiDung V5.0–7.0 · Xếp hạng theo đoạn đường và rà trạm triều

[V7.0 · Bản đồ Trend và nghiên cứu V6.4–6.8](release-v70.md) · [Đặc tả](../../specs/2026-12-16-flood-v7.md) · [Kết quả](summary-v68.csv) · [Manifest](manifest-v68.json). `npm run flood:daily` giữ phiên gốc và xuất thêm khung hợp lệ cho bản đồ local. Chọn **Nguy cơ ngập / Xếp hạng ML / Trend**. Chưa hiệu chỉnh xác suất.

[V6.3 · Lưu hằng ngày, PCA triều và camera](daily-v63.md) · [Giao thức](../../specs/2026-12-16-flood-v63.md) · [Mực nước 8 cống](gates-v63.csv) · [Nguồn](sources-v63.csv). `npm run flood:daily` chạy một lượt; timer người dùng đã bật trên máy khảo sát. Điểm đường vẫn là Trend V6.1.

[V6.2 · Khảo sát tiền cứu](survey-v62.md) · [Giao thức](../../specs/2026-12-16-flood-v62.md) · [Lịch gốc](sample-v60.csv). `npm run flood:survey` xuất lịch, GeoJSON và phiếu cho 448 lượt tháng 01/2027. Chưa thu nhãn. Lưu dự báo trước khung bằng `--forecast` theo hướng dẫn.

[V6.1 · Học lại và kiểm tra thời điểm 07–11/2026](validation-v61.md) · [Bằng chứng](evidence-v61.csv) · [Kết quả](summary-v61.csv) · [Manifest](manifest-v61.json).

**Chạy V6.1 Trend local** từ thư mục gốc: `npm run flood:predict` (hôm nay ICT) hoặc `npm run flood:predict -- --day 2026-12-16` (từ 01/12/2026 đến hôm nay). Cần hai môi trường Python và artifact V5.5, V5.8, V6.1 đã lưu trên máy. Lần đầu tải các run [Open-Meteo IFS](https://open-meteo.com/en/docs/single-runs-api) còn thiếu cho ngày đích và 90 ngày đệm. Tự đối chiếu 17 ca chuẩn trước khi xuất.

Mỗi lần chạy ghi thư mục riêng `didung-flood-ml/reports/flood-watch-v5/v61-local/<ngày>/<lúc tính>-ICT/`: `ranking.parquet` đủ 25.681 đoạn × 8 khung và đóng góp Shapley, `top10.csv` mười đoạn đầu mỗi khung, `weather.parquet` dữ liệu 16 ô nguồn (14 ô có đường), `runs.json` và `manifest.json` lưu SHA-256. `before_slot` nghĩa là tính trước đầu khung, không xác nhận nhận tin trước 00:00. `replay` là khung đã bắt đầu. Xếp hạng tương đối, kể cả khi dự báo ít mưa; không suy xác suất hoặc nguyên nhân từ logit. Lệnh chạy một lần, độc lập với watcher và bản đồ V5.3.

[V6.0 · Kiểm tra ngoài kỳ và giải thích điểm](validation-v60.md) · [Bằng chứng](evidence-v60.csv) · [Kết quả](summary-v60.csv) · [Lịch lấy mẫu đề xuất](sample-v60.csv).

[V5.9 · PU logistic, nnPU và đánh giá hồi cứu](nnpu.md) · [Kết quả theo cấu hình và tập con](summary-v59.csv).

[V5.8.6–8 · Nam Bộ, nhóm MIL và điều kiện học PU](regional-pu.md) · [40 khóa](labels-v588.csv) · [Manifest V5.8.8](manifest-v588.json).

[V5.7–5.8 · Nhãn PU và embedding tại Nam Bộ, TP.HCM](pu-embedding.md) · [Manifest V5.7](manifest-v57.json) · [Manifest V5.8](manifest-v58.json).

[V5.5–5.6 · Đặc trưng, bằng chứng và giới hạn dữ liệu](features-evidence.md) · [34 ghi nhận ngập theo đoạn và khung giờ](labels-v56.csv). Bộ nghiên cứu riêng, chưa đủ nhãn để học xác suất.

## Test bản đồ local tự cập nhật

Đặt `NEXT_PUBLIC_FLOOD_MODE=local` trong `.env.local`. Từ gốc repo, chạy `npm run dev` và `npm run flood:watch` ở hai terminal riêng (Linux, `flock`, Node 22.13+). Đăng nhập rồi mở [bản đồ](http://localhost:3000/app#app-map). Lệnh thứ hai chạy ngay pipeline V5.2 với Supabase Local, sau đó chạy lúc 00:00, 03:00, …, 21:00 giờ Việt Nam. Chạy thêm lúc 11:50 và 20:50 để lấy IFS trước giờ chốt. Nếu tiến trình tạo phiên lỗi, thử lại sau tối đa 5 phút. Khi máy ngủ qua giờ chốt, chỉ tạo phiên hiện tại. Dừng vòng lặp bằng `Ctrl+C`.

Lệnh dùng kho mưa hiện có và [bản tin đã rà](../flood-watch-v4/operations.md); khi thiếu lịch sử, chạy một lần với `--history` như bên dưới. IFS tải muộn không được tính cho khung đã chốt. Không chạy đồng thời lệnh tạo phiên thủ công.

## V5.4 · Xếp hạng ML trên bản đồ local

[Thiết kế và giới hạn](../../specs/2026-12-14-flood-segment-risk.md). Cần môi trường `didung-flood-ml/.venv` và `segments.parquet` của V5.0. Sau mỗi phiên V5.2, watcher chạy `OPENBLAS_NUM_THREADS=1 didung-flood-ml/.venv/bin/python didung-flood-ml/src/flood_segments_v54.py`, ghi nguyên tử `didung-flood-ml/reports/flood-watch-v5/segments-v54.json` cho hai khung 3 giờ. Mỗi khung xếp riêng bằng `original_drop0`. So khớp mã phiên, SHA-256 của audit và mô hình trước khi đọc. Cửa sổ không có dữ liệu hợp lệ không hiển thị thứ hạng.

Vào **Nguy cơ ngập → Xếp hạng ML**, chọn đoạn hoặc nhập tên đường có/không dấu. Khi khớp chính xác tên, xét riêng tên đó để không trộn với hẻm. Giữ hạng toàn cục, hiển thị 5 kết quả đầu và đồng hạng cuối. Điểm nhạy nhất là đầu vào có mức giảm điểm lớn nhất khi thay riêng nó bằng trung bình tập học. Chưa có xác suất hiệu chỉnh hoặc nguyên nhân được xác minh. **Điểm đã rà** mở lại lớp V5.2. Tệp nghiên cứu 6 cấu hình V5.3 bên dưới vẫn tạo bằng lệnh riêng.

## V5.3 · Mạng xếp hạng có dropout, 14/12/2026

[Spec](../../specs/2026-12-14-flood-rank-v53.md) · [Script](../../../didung-flood-ml/src/flood_rank_v53.py) · [Trọng số](v53/models.json) · [Đối chiếu từng ca](v53/benchmark.json) · [Lịch sử epoch](v53/epochs.csv).

Từ gốc repo, dùng kho đoạn, mưa và bằng chứng V5.0 đã khóa. Lệnh đầu huấn luyện lại. Lệnh sau chỉ xếp hạng theo snapshot local hiện hành, xuất `local-ranking.parquet` và `local.json` riêng trong `didung-flood-ml/reports/flood-watch-v5/v53/`.

```sh
OPENBLAS_NUM_THREADS=1 didung-flood-ml/.venv/bin/python didung-flood-ml/src/flood_rank_v53.py
OPENBLAS_NUM_THREADS=1 didung-flood-ml/.venv/bin/python didung-flood-ml/src/flood_rank_v53.py --local
```

Mỗi epoch tính gradient trên toàn bộ khung học. `train_objective` gồm L2 và dropout nếu bật, trước bước cập nhật. `val_loss` tắt dropout, không phạt L2, sau cập nhật. `validation` trống là lượt học lại trên toàn bộ tập trước tháng 11 với số epoch đã chọn. Mỗi ma trận trọng số có 3 hàng hệ số đầu vào, 1 hàng bias ẩn, 1 hàng đầu ra. Chuẩn hóa theo tập học, tính tanh rồi lấy trung bình điểm 3 seed. Mỗi ca chỉ ghi nhận ngập tại một phần đoạn. Không coi điểm xếp hạng là xác suất ngập.

Đã chạy lại: toàn bộ kết quả benchmark trùng nhau, sai số tuyệt đối lớn nhất khi kiểm gradient là 3,51 × 10⁻¹⁰. Phiên local 00:00–03:00 ngày 14/12/2026 có 14 vùng dự báo 0 mm, đủ 25.681 đoạn duy nhất. Hạng đối chứng tuyến tính khớp V5.0 từng đoạn. Chỉ dùng cho nghiên cứu.

### Kết quả hồi cứu, tháng 11/2025

Tập gốc có 6 ca từ 3 đợt. Cả 4 ghi nhận tháng 10 vượt điều kiện ghép, thành 10 ca từ 5 đợt trên 5 đoạn. Hai ca 08/10 suy khung giờ từ ảnh, hai ca 21–22/10 ở Trần Xuân Soạn dưới cầu. Tập mở rộng có 3 lượt kiểm định cuốn chiếu, tập gốc chỉ 1 lượt với đợt 18/09 trên Nguyễn Duy Trinh đã thấy trong tập học. Tổng cộng 24 lượt kiểm định và 12 lượt học lại với 3 seed, 8.211 epoch. Khi kiểm trên đợt 21–22/10, mốc tốt nhất chỉ 11–100 epoch tùy cấu hình và seed.

| Xếp hạng | Epoch học lại | Tỷ lệ đoạn đứng trước ↓ | Điểm top 10% / 5 ↑ |
| --- | ---: | ---: | ---: |
| Mưa IFS | — | 52,85% | 0,135 |
| V5.0 tuyến tính | — | 45,07% | 0 |
| 6 ca, không dropout | 300 | 37,09% | 1 |
| 6 ca, dropout 20% | 271 | 41,25% | 1 |
| 10 ca, tuyến tính | — | 44,61% | 0 |
| 10 ca, không dropout | 245 | 39,49% | 1 |
| 10 ca, dropout 20% | 171 | 42,90% | 1 |

Tỷ lệ đứng trước = (số đoạn có điểm cao hơn + nửa số đoạn khác đồng hạng) / 25.680, lấy trung bình trong từng đợt rồi trung bình 3 đợt. Điểm top 10% chia đồng hạng theo V5.0. Trong `benchmark.json`, các mảng `cases` theo thứ tự `holdout`, `seeds` theo thứ tự 17, 29, 43. Bốn mạng đều vượt hai mốc đã định trên benchmark, nhưng dropout 20% kém hơn 0% ở cả hai tập. Mạng 6 ca không dropout đưa Đặng Thùy Trâm từ hạng 3.918 lên 926; D1 giảm từ 17.576 xuống 18.954. Chỉ Đặng Thùy Trâm lọt top 10%. Đây là 5 ca đã từng xem, không phải kiểm chứng độc lập mới. Giữ kết quả cho nghiên cứu, cần thêm đợt mới trước khi chọn mô hình vận hành.

Tài liệu: [NumPy Generator](https://numpy.org/doc/stable/reference/random/generator.html), [tanh](https://numpy.org/doc/stable/reference/generated/numpy.tanh.html), [Dropout](https://keras.io/api/layers/regularization_layers/dropout/), [EarlyStopping](https://keras.io/api/callbacks/early_stopping/), [GeoPandas](https://geopandas.org/en/stable/docs/reference/api/geopandas.GeoSeries.from_wkt.html), [Shapely](https://shapely.readthedocs.io/en/stable/reference/shapely.covers.html), [pandas](https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.rank.html). Keras dùng làm tài liệu đối chiếu, tính toán bằng NumPy.

## V5.2 · Nhà Bè, Quận 7 và công trình kiểm soát triều, 14/12/2026 (UTC+7)

[Spec và bản vẽ](../../specs/2026-12-14-flood-stations-v52.md) · [Báo cáo từng điểm, nguồn và SHA-256](stations-v52.json) · [Pipeline](../../../didung-flood-ml/src/flood_stations_v52.py). **4 vị trí có trạm tham khảo, 15 hồ sơ chưa xác định, 0 cặp trạm–đường đã xác minh.** Cả 4 đều tham chiếu Phú An. Kết nối bản đồ không cho biết mực nước trên đường.

Từ gốc repo, với dữ liệu offline V5.1 và các báo cáo đã khóa, chạy lệnh đầu để tái lập mạng và kiểm kê. Hai PDF Công báo tự tải nếu thiếu. Mỗi khung 3 giờ chạy **hai lệnh cuối**. Thêm `--history` khi thiếu lịch sử. Thay `--stations-v52` bằng `--stations` để xem V5.1, hoặc bỏ cờ này để xem V5.0.

```sh
didung-flood-ml/.venv/bin/python didung-flood-ml/src/flood_stations_v52.py
node --experimental-strip-types scripts/flood-local.mjs --supabase --stations-v52
didung-flood-ml/.venv/bin/python didung-flood-ml/src/flood_rank_v5.py --local
```

- **5.2.1 · Nhà Bè.** [254/QĐ-UBND, PDF tr. 53, dòng 8](https://congbao.hochiminhcity.gov.vn/DKC.MFiles.CB/Gazette/DownLoadFileResult/47734) và [993/QĐ-UBND, PDF tr. 8, dòng 43](https://congbao.hochiminhcity.gov.vn/cong-bao/van-ban/quyet-dinh/so/993-qd-ubnd/ngay/14-03-2025/tai-ve/47820) ghi “Rạch Dơi - Sông Kinh (Sông Đồng Điền)”. Chỉ ghép Nhà Bè với OSM 19997528 cách 20,3 m. Không dùng tên “Sông Kinh” riêng để ghép. Phú An vẫn thuộc OSM 3850169.
- **5.2.2 · Công trình.** [Cống đập](https://opendata.hochiminhcity.gov.vn/sites/default/files/CongDap.xls) có 2.364 cặp XY dương chưa rõ hệ quy chiếu, 1.343 thiếu tọa độ dùng được. Cả 18 dòng ghi rõ Nhà Bè hoặc Quận 7 đều thuộc nhóm sau. [Đê bao, bờ bao](https://opendata.hochiminhcity.gov.vn/sites/default/files/DeBao_BoBao.xls) có 1.365 dòng mô tả, 88 dòng nhắc đến địa bàn. Đếm theo chữ trong trường địa điểm/vị trí, không phải tổng công trình của hai địa bàn. Cổng dữ liệu hết thời gian chờ khi tải lại; hai bản lưu khớp SHA-256 kiểm kê. FID 491 ghi mục tiêu kiểm soát triều tại Kênh Tẻ, gần cầu Tân Thuận. [HĐND TP.HCM](https://hdnd.hochiminhcity.gov.vn/tin-tuc/tin-tong-hop/tphcm-van-hanh-he-thong-ngan-trieu-sau-10-nam-cho-doi) ghi nhận vận hành liên hoàn 11:30 ngày 25/11/2026. Không có nhật ký cửa van theo giờ hay bằng chứng từng đường được bảo vệ.
- **5.2.3 · Mạng nước.** Mạng 331 cạnh tái dựng trùng SHA-256 V5.1. Giữ 500 m tới bờ, chỉ bổ sung tên sông: 2.294 đoạn có ứng viên (2.182 Phú An, 112 Nhà Bè). Mở tới 3 cạnh: 5.286/25.681 đoạn (5.043 Phú An, 243 Nhà Bè). Giữ 1.682 ứng viên cũ, thêm 3.604, bỏ chọn 500 do tiếp cận cả hai trạm. Tổng loại: 13.848 quá xa, 4.905 không có tuyến trong giới hạn, 1.364 nhiều trạm, 198 nhiều tuyến ngắn nhất, 80 nhiều bờ gần nhất. Bốn bảng Parquet `CongDap`, `DeBao_BoBao`, `station-network`, `station-segments` và PDF nằm riêng tại `didung-flood-ml/reports/flood-watch-v5/v52/`. Trong báo cáo, `candidate` chỉ xét không gian; `station` còn yêu cầu hồ sơ hoạt động và nhạy triều.
- **5.2.4 · Đối chiếu.** Trong 5 điểm nhạy triều đã định vị, chỉ L và P có ghi nhận trước 25/11/2026. L giữ kết quả T2 bên dưới. P có 1 đợt, chênh −100 đến −80 phút với Phú An, −40 đến −20 phút với Nhà Bè. Không có ghi nhận sau vận hành trong tập đối chiếu. Không chọn trạm theo chênh lệch này.

| Ghim phiên 00:00 | Vị trí | Bờ gần nhất | Kết quả rà |
| --- | --- | --- | --- |
| G | Liên Phường · Bưng Ông Thoàn | Rạch Ông Nhiêu, 436,59 m | Phú An, chưa rõ công trình |
| L | Trần Xuân Soạn | Kênh Tẻ, 7,51 m | Phú An, qua Kênh Tẻ |
| M | Nguyễn Thị Thập · Lê Văn Lương | Rạch Bàng, 312,74 m | Phú An, qua Kênh Tẻ |
| N | Nguyễn Thị Thập · Tân Mỹ | Rạch Bàng, 368,28 m | Phú An, qua Kênh Tẻ |
| P | Huỳnh Tấn Phát · Phạm Hữu Lầu | Rạch Miếu, 741,90 m | Ngoài 500 m, không chọn trạm |

**5.2.5 · Local.** Nạp hai lần và đọc lại: 57 dòng, gồm 19 gốc (17 active), 19 revision `51001` và 19 revision `52001` không active. Tất cả liên kết tham khảo `verified: false`. Phiên 00:34 dùng 948 đầu vào riêng biệt từ kho local. Rà trạm lúc 00:32 sau chốt chỉ thêm `meta.stationReviews`. Hai khung 00:00–03:00 và 03:00–06:00 có đủ 14 vùng IFS đúng hạn (0 mm/3 giờ) và bản tin hai trạm. Mỗi khung có 17 kết quả `unknown`, 0 cảnh báo, 2 hồ sơ chưa định vị. Mã băm mỗi phiên hợp lệ; nội dung đánh giá khớp V5.1. Toàn bộ 25.681 dòng xếp hạng khung đầu khớp bản trước. Đã kiểm tra đầu ra `collection()` cho cả hai khung. [Bản đồ local](http://localhost:3000/app#app-map) cần đăng nhập; chưa kiểm tra trực tiếp giao diện trong phiên đã đăng nhập.

Tài liệu: [Python deque](https://docs.python.org/3/library/collections.html#collections.deque) · [GeoPandas](https://geopandas.org/en/stable/docs/reference/api/geopandas.read_parquet.html) · [pandas](https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.to_parquet.html) · [Supabase](https://supabase.com/docs/reference/javascript/upsert) · [Next.js](https://nextjs.org/docs/app/getting-started/server-and-client-components) · [React](https://react.dev/learn/conditional-rendering).

## V5.1 · Trạm triều, 14/12/2026 (UTC+7)

[Spec và bản vẽ](../../specs/2026-12-13-flood-stations-v51.md) · [Trạm, nguồn, mã băm và từng vị trí](stations-v51.json) · [Đối chiếu đỉnh thực đo](station-history-v51.json).

Từ gốc repo, lệnh đầu tái lập dữ liệu không gian bằng [LibreOffice](https://help.libreoffice.org/latest/en-US/text/shared/guide/start_parameters.html), [GeoPandas](https://geopandas.org/en/stable/docs/reference/api/geopandas.GeoDataFrame.explode.html), [Shapely](https://shapely.readthedocs.io/en/stable/strtree.html) và [Pandas](https://pandas.pydata.org/docs/reference/api/pandas.read_parquet.html). Đã có báo cáo thì mỗi khung 3 giờ chỉ chạy **hai lệnh cuối** để giữ thông tin trạm trên bản đồ local. Bổ sung `--history` vào lệnh Node khi thiếu lịch sử mưa.

```sh
didung-flood-ml/.venv/bin/python didung-flood-ml/src/flood_stations_v51.py
node --experimental-strip-types scripts/flood-local.mjs --supabase --stations
didung-flood-ml/.venv/bin/python didung-flood-ml/src/flood_rank_v5.py --local
```

- **5.1.1.** [Mực nước](https://opendata.hochiminhcity.gov.vn/sites/default/files/MucNuoc.xls) (20.453 dòng) và [thủy hệ](https://opendata.hochiminhcity.gov.vn/sites/default/files/ThuyHe_line.xls) (2.500 dòng) dùng bản lưu TP.HCM đã kiểm SHA-256; lần tải lại hết thời gian chờ. [Bản tin 07/11/2025](https://www.phongchonglutbaotphcm.gov.vn/phocadownload/2025/11-2025/HCMC_TVHN_20251107.pdf) tải lại khớp bản lưu. Tọa độ Phú An nằm trong Sông Sài Gòn. Nhà Bè cách vùng Rạch Dơi – Sông Kinh 20,3 m nhưng bản tin ghi Đồng Điền. Chưa có xác nhận tương đương nên loại khỏi ghép tự động, vẫn đối chiếu lịch sử.
- **5.1.2.** [IRD DataSuds V1](https://doi.org/10.23708/8Y16HU), CC BY-NC 4.0, [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright). 2.430 vùng tách ra 2.477 phần, giữ 363 phần có tên phù hợp và 331 cạnh giao/chạm. `station-network.parquet` lưu chỉ mục phần, tên, OSM ID, cờ dùng và danh sách kề. `station-segments.parquet` lưu đủ 25.681 đoạn, 2.182 đoạn có ứng viên không gian. Cả hai nằm ở `didung-flood-ml/reports/flood-watch-v5/`. `path` là chỉ mục phần, không phải đường truyền triều. `city_matches` liệt kê bản ghi trùng tên để rà địa bàn và hai đầu, không dùng làm cạnh.
- **5.1.3.** 9 ghi nhận trên 3 vị trí, 3 nhóm sự kiện; 18/18 lượt có đỉnh thực đo trong ±3 giờ. T2 có 4 ghi nhận thuộc 2 đợt. Chênh lệch với Phú An trải từ −45 đến +25 phút, với Nhà Bè từ +15 đến +75 phút. Khoảng thời gian ghi nhận không phải giờ bắt đầu ngập; không hiệu chỉnh độ trễ từ mẫu này.
- **5.1.4.** T2 (Trần Xuân Soạn giữa Lâm Văn Bền và Huỳnh Tấn Phát) cách bờ Kênh Tẻ tối thiểu 7,51 m; phần 1682 chạm phần 1222 Sông Sài Gòn. Phú An là **ước tính**, không bật cờ triều. 18 hồ sơ chưa xác định gồm 2 chưa định vị, 12 chưa xác nhận nhạy triều và 4 chưa đủ liên kết. Không có cặp đã xác minh. `verified` chỉ lấy từ liên kết gốc có hiệu lực theo V4.1. Đối chiếu thủy hệ không thay kiểm tra cống, đê hay khảo sát.
- **5.1.5.** Supabase Local có 19 hồ sơ gốc và 19 bản rà không active (revision 51001); nạp lại không trùng. Báo cáo khóa theo SHA-256, thay dữ liệu cần rà mới và cấp revision khác. API local trả `meta.stationReviews` theo ID; [thẻ chi tiết](https://react.dev/learn/conditional-rendering) hiển thị riêng trạm tham khảo. Phiên 00:00 và 03:00 ngày 14/12 đều có 14 vùng đúng hạn, 17 điểm đã tính, 0 cảnh báo; ngày mai chờ chốt 12:00. Kết quả từng điểm hai khung và điểm, hạng 25.681 đoạn khung 00:00 khớp bản gốc. Rà lúc 00:10 chỉ bổ sung thông tin tham khảo. Không kết luận đường khô. Trở về V5.0 bằng cách bỏ `--stations`.

## V5.0 · Kết quả ban đầu

**13/12/2026, UTC+7.** [Phạm vi đã duyệt](../../specs/2026-12-13-flood-watch-v5.md). Mô hình đã học và chạy trên dữ liệu thật. Không ca nào trong 5 ca ngập tháng 11 lọt nhóm 10% đầu. Không dùng thứ hạng để phát cảnh báo. Bản đồ dev dùng quy tắc V4.1; bộ phân loại hai lớp vẫn `blocked_missing_labels`.

## Chạy lại từ thư mục gốc

Máy cần có kho dữ liệu offline, môi trường Python của dự án, Node 22.13+ và tài khoản DiDung. Các tệp nặng trong `didung-flood-ml/data` và `didung-flood-ml/reports` không theo Git. Lệnh đầu và thứ hai tái lập danh mục và trọng số độc lập với nhau. Có thể chạy riêng lệnh thứ ba nếu chỉ cần bản đồ với danh mục đã xuất.

```sh
didung-flood-ml/.venv/bin/python didung-flood-ml/src/flood_sites_v5.py
OPENBLAS_NUM_THREADS=1 didung-flood-ml/.venv/bin/python didung-flood-ml/src/flood_rank_v5.py
node --experimental-strip-types scripts/flood-local.mjs --history
didung-flood-ml/.venv/bin/python didung-flood-ml/src/flood_rank_v5.py --local
```

Đặt `NEXT_PUBLIC_FLOOD_MODE=local` trong `.env.local`, chạy `npm run dev`, đăng nhập và mở [bản đồ](http://localhost:3000/app#app-map). Chế độ này chỉ hoạt động trong development; xác thực vẫn cần Supabase nhưng phần dữ liệu ngập không cần khóa quản trị. Trở về `demo`, `live` hoặc `off` rồi khởi động lại dev để đổi chế độ.

Nếu chỉ đọc file, mỗi lần sang khung 3 giờ chạy `node --experimental-strip-types scripts/flood-local.mjs` để tạo phiên mới. Dùng `--history` khi cần bổ sung lịch sử 90 ngày. Chạy trước 12:00 để lưu phiên 00 UTC nếu đã phát, trước 21:00 để lưu phiên 06 UTC cho ngày sau. Chạy lại sau giờ chốt để tính kết quả. API từ chối phiên cũ hoặc sai mã băm. Bản tin dùng tệp đã rà `didung-flood-ml/reports/flood-watch-v4/bulletin.json` theo [quy trình V4](../flood-watch-v4/operations.md), tối đa 24 giờ từ lúc phát hành. Thiếu nguồn không chuyển sang minh họa.

## Supabase Local · Đã duyệt riêng cho pipeline ngập

[Spec](../../specs/2026-12-13-flood-supabase-local.md) · [Supabase CLI native](https://supabase.com/docs/guides/local-development/docker-and-native-runtimes) · [Cấu hình stack](https://supabase.com/docs/guides/local-development/running-multiple-local-projects) · [REST upsert](https://supabase.com/docs/reference/javascript/upsert).

Từ gốc repo, dùng lệnh sau thay lệnh chỉ đọc file khi cần tính từ DB. Cần có `segments.parquet` do bước huấn luyện tạo, cùng [14 vùng](zones.json). Chạy `--history` lần đầu hoặc khi thiếu lịch sử. Các lần sau có thể bỏ `--history`.

```sh
node --experimental-strip-types scripts/flood-local.mjs --supabase --history
didung-flood-ml/.venv/bin/python didung-flood-ml/src/flood_rank_v5.py --local
didung-flood-ml/.venv/bin/python didung-flood-ml/src/flood_rank_v5.py --preview
```

Lệnh Node tự khởi động Supabase CLI 3.6.0 qua npx trong `didung-flood-ml/reports/flood-watch-v5/db`, dùng Postgres và REST trên loopback. Dùng lại hai migration tạo địa điểm và bảng ngập, không chạy cron. CLI cấp khóa cho script qua bộ nhớ. Khởi động lần đầu cần mạng. Đăng nhập app vẫn qua Cloud. Lệnh nạp có khóa chống trùng, đọc lại `flood_sites` và `flood_inputs`, đối chiếu nội dung, dùng dữ liệu đọc lại để tính kết quả. Snapshot cho API nằm ở `local.json`, đầu vào xếp hạng ở `audit.json` cùng thư mục báo cáo local. Lệnh `--local` chỉ dùng dữ liệu kịp giờ chốt; `--preview` xuất riêng `preview-midnight.parquet` và `preview-midnight.geojson` cho 00:00–03:00 ngày kế tiếp, cho phép dữ liệu đến sau chốt, không phát lên bản đồ.

Lần chạy 13/12/2026: 19 hồ sơ (17 hoạt động), 956 bản ghi IFS và 2 bản ghi trạm. Nạp lại vẫn 958 khóa đầu vào duy nhất. Phiên 21:00 chỉ có 1 vùng đúng hạn; 5.043 đoạn đủ dữ liệu. Xem trước 00:00–03:00 ngày 14/12 có 14 vùng, đều 0 mm/3 giờ. Điểm và thứ hạng 25.681 đoạn khớp bản chạy từ file, không phải xác nhận ngập hoặc khô. Lịch sử 90 ngày theo hai chu kỳ phục vụ P90 cho 5 vùng có điểm đã rà. Không tự lên lịch. Dừng stack, giữ dữ liệu:

```sh
SUPABASE_EXPERIMENTAL_STACK_ENABLED=1 npx --yes supabase@3.6.0 stop --workdir didung-flood-ml/reports/flood-watch-v5/db
```

## V4.3–4.6 · Danh mục và ghép nguồn

- [Nguồn CSGT ngày 06/10/2026](source.json), bản gốc lưu tại `didung-flood-ml/reports/flood-watch-v5/csgt.html`. [Kiểm kê](catalog.json) giữ dòng gốc và tiêu đề cha của 83 mục mưa, 39 mục triều. Mã băm danh sách, OSM và lưới phải khớp khi tái lập. Thay đổi nội dung cần rà lại.
- [Danh mục local](sites.json) có 19 hồ sơ: 17 hình học đã đối chiếu trên bản đồ (15 giao lộ, 2 đoạn), 2 hồ sơ thí điểm chờ xác minh (Bảy Hiền và kè lô F). Giữ ID của cả 6 hồ sơ V4. 103 mục khác vẫn có trong kiểm kê. Ngoài 17 mục đã rà, 36 thiếu phạm vi, 32 thiếu mốc khớp, 13 cần kiểm tra địa danh, 10 có nhiều nút đầu/cuối, 9 ngoài phạm vi theo địa danh/tuyến, 3 ứng viên chưa duyệt, 1 có nhiều giao lộ, 1 qua nhiều vùng. Đường trùng tên không đủ xác lập địa giới.
- Nút chung OSM cùng mức, trong biên cũ. Giao lộ nhiều làn lấy nút thật gần tâm cụm, giữ các nút ứng viên. Đoạn phải nối liên tục giữa hai mốc duy nhất. Đường Vĩnh Lộc qua nhiều vùng chưa dùng. Địa hình theo chiều dài phần đường trong từng ô V15. 17 hình học đều có địa hình và một vùng IFS. Đối chiếu 9 ghi nhận lịch sử dạng điểm/giao lộ trên 3 hồ sơ, không suy rộng ra cả đường. `published: null` là chưa biết lúc công bố. Không cặp trạm–đường nào được xác minh. Đối chiếu bản đồ không thay khảo sát hiện trường.

## V4.7 · Phiên thực tế 21:00–00:00 ngày 13/12

[Nhật ký đầu vào, giờ UTC](local-20261213-21.json). Đã tải bổ sung 184 lô IFS, không lỗi tải. Năm vùng đã có kho lịch sử cho các lần chốt sau. Chỉ vùng `ifs:10.72056:106.69611` có dữ liệu kịp 21:00. Ba hồ sơ đủ thời gian rà: R3, T2 và T3. Mưa dự báo 0 mm/3 giờ, P90 là 4,79 mm (372 khung ướt, 89 ngày có mưa trong 90 ngày). Bản tin 08:50 của [Phú An và Nhà Bè](https://www.phongchonglutbaotphcm.gov.vn/phocadownload/2026/12-2026/HCMC_TVHN_20261213.pdf) không có đỉnh trong khung. Tháng 12 ngoài mùa Ridge V2. Không có cảnh báo; cả 17 ghim chỉ tham khảo. Không kết luận khô.

Với kho V4, dùng giờ sửa cuối của tệp cục bộ làm mốc có bản lưu; không chứng minh thời gian phát hành thực tế của nhà cung cấp. Phiên mới lưu giờ nhận riêng. Bốn vùng mới tải sau 21:00 và 14 vị trí rà sau 21:00 không được dùng ngược. `next` thiếu mưa kịp chốt; `tomorrow` chốt lúc 12:00 khi chưa có hồ sơ đã rà. Đúng 00:00 ngày 14/12 phải chạy lại lệnh local; không phát lại kết quả này như phiên mới.

## V5.0 · Huấn luyện, đánh giá và suy luận

[Trọng số, chuẩn hóa và SHA-256](model.json) · [17 khóa gốc và lý do loại](matches.json) · [5 ca đánh giá kèm thứ hạng](holdout.geojson) · [20 dòng đầu của phiên local](ranking-20261213-21.geojson).

1. Tạo nền trước khi đọc nhãn. Ghép đường xe có tên theo tuyến liên tục trên OSM, cắt theo vùng IFS trong biên cũ, giữ phần dài ít nhất 5 m. Loại đoạn thiếu địa hình hoặc độ phủ không khớp. Còn 25.681/25.799 đoạn. OSM 01/06/2026 tái dựng đường cho năm 2025 nên có sai lệch thời gian. Một đoạn có thể dài hơn phạm vi ngập đã thấy: nhãn chỉ có nghĩa từng ghi nhận ngập ở một phần đoạn.
2. Yêu cầu đúng nguồn, giờ bắt đầu trong khung, tên đường, vùng mưa và một đoạn duy nhất phủ hình học báo cáo (dung sai 0,5 m). Loại một khóa Mã Lò trùng. Năm phần Bình Quới không ghép đủ vì tuyến chứa phần thiếu địa hình. Không cộng nhãn ô lưới vào nhãn đường. Mưa lịch sử IFS dùng giả định trễ 6 giờ của V15, không dùng mưa quan trắc tương lai.
3. Học tháng 9–10/2025, thực tế chỉ còn 6 mẫu tháng 9 thuộc 3 đợt, gồm 5 mẫu Nguyễn Duy Trinh và 1 Mã Lò. Nền gồm 154.086 đoạn–khung trong 6 khung học, **không phải mẫu khô**. Chuẩn hóa trên nền học. Tối đa hóa tổng điểm tuyến tính của ca ghi nhận trừ log tổng hàm mũ điểm ứng viên cùng khung cho từng ca, phạt `0.5 × ||w||²`. Newton hội tụ sau 5 bước. Hệ số mưa âm trên mẫu nhỏ lệch địa bàn, không có ý nghĩa nhân quả.
4. Tháng 11/2025: 5 ca thuộc 3 đợt, tất cả trên đoạn chưa gặp. Mỗi ca xếp cùng 25.681 ứng viên trong khung, cộng phần `(0,1 × N − số cao hơn) / số đồng hạng` giới hạn trong [0,1]. Tổng điểm top 10% của mô hình 0/5, chỉ mưa 0,13476/5 sau chia đồng hạng. Không có ca trên đoạn đã gặp để báo chỉ số riêng. Đây là đánh giá hồi cứu trên các đợt tách biệt, không phải độ chính xác toàn thành phố.
5. `--local` nạp lại trọng số, kiểm tra kho đoạn và thời hạn, xuất `local-ranking.parquet` cùng `local-ranking.geojson` trong `didung-flood-ml/reports/flood-watch-v5/`. Phiên tối xếp 5.043 đoạn, loại 20.638 đoạn thiếu đầu vào kịp giờ. Chỉ một vùng có mưa hợp lệ nên khác biệt thứ hạng đến từ địa hình và khoảng cách thủy hệ. Đồng hạng sắp theo ID. Không dùng danh sách này làm thông tin điều hướng.

V15 có 80 ô–khung ngập và 0 ô–khung khô được xác nhận. Cần thêm các đợt quan sát độc lập trên cùng đơn vị đoạn–3 giờ, đủ cả ngập và khô, có vị trí, nguồn và thời gian phủ khung trước khi học phân loại.

### Tài liệu đối chiếu

[OpenStreetMap contributors, ODbL](https://www.openstreetmap.org/copyright) · [Nút chung](https://wiki.openstreetmap.org/wiki/Node) · [IFS Single Runs](https://open-meteo.com/en/docs/single-runs-api) · [Hạn mức Open-Meteo](https://open-meteo.com/en/pricing) · [Presence-only](https://pmc.ncbi.nlm.nih.gov/articles/PMC4258396/) · [GeoPandas](https://geopandas.org/en/stable/docs/reference/api/geopandas.GeoSeries.to_crs.html) · [Shapely](https://shapely.readthedocs.io/en/stable/strtree.html) · [NumPy](https://numpy.org/doc/stable/reference/generated/numpy.linalg.solve.html) · [pandas](https://pandas.pydata.org/docs/reference/api/pandas.read_parquet.html) · [Requests](https://requests.readthedocs.io/en/latest/user/quickstart/) · [Beautiful Soup](https://www.crummy.com/software/BeautifulSoup/bs4/doc/) · [Node.js](https://nodejs.org/docs/latest-v22.x/api/fs.html) · [Next.js](https://nextjs.org/docs/app/getting-started/route-handlers).
