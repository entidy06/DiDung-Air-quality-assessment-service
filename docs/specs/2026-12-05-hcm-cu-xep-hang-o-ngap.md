# Xếp hạng các ô cần kiểm tra ngập tại TP.HCM trước khi sáp nhập

Bản đề xuất đang chờ phê duyệt trước khi triển khai.

## Bối cảnh và mục tiêu

DiDung hiện có 16 vùng IFS và 41.222 ô MODIS với độ phân giải danh nghĩa 250 m. Các ô trong cùng một vùng dùng chung dự báo mưa của ngày đó. Đỉnh triều dự báo tại hai trạm cung cấp thông tin về điều kiện triều. Quy trình hiện có bảng dữ liệu theo vùng và ngày, cùng bảng tra cứu các ô, nhưng chưa tính điểm ưu tiên. Mục tiêu của thử nghiệm là giữ thông tin mưa và triều ở cấp vùng–ngày, sau đó dùng địa hình, sông rạch và lớp phủ đất để xác định thứ tự kiểm tra các ô trong từng vùng. [Kiểm tra dữ liệu sau tiền xử lý](2026-12-04-hcm-cu-audit-sau-preprocess.md) · [Kiểm tra các đặc trưng mưa và triều](2026-12-04-hcm-cu-audit-feature-engineering.md)

## Phạm vi

- Thử nghiệm ngoại tuyến trên lưới MODIS hiện có, trong địa giới TP.HCM trước khi sáp nhập và trong giai đoạn từ 01/09 đến 30/11/2025 theo giờ địa phương. Giữ nguyên các khóa `cell_id`, `weather_zone_id` và `local_date`. Chỉ xếp hạng các ô thuộc nhóm `land_candidate` có dữ liệu đầu vào đạt yêu cầu.
- Sử dụng các biến mưa và triều đã có tại thời điểm 00:00 theo giờ địa phương. Bổ sung các đặc trưng không gian từ NASADEM, IRD và WorldCover. Sau khi chấm điểm, dùng hồ sơ ghi nhận ngập theo từng đợt để kiểm chứng kết quả.
- Thử nghiệm gồm xếp hạng ô, lập danh sách kiểm tra và chuẩn bị dữ liệu đã rà để có thể dùng cho mô hình học có giám sát ở giai đoạn sau. Các nội dung ngoài phạm vi gồm huấn luyện mô hình có giám sát, dự báo độ sâu ngập, hiệu chỉnh xác suất ngập, chỉ đường, giao diện, API, lược đồ Supabase, tích hợp dữ liệu theo thời gian thực và mô hình thủy lực. Nhật ký ngập gần năm 2025, dữ liệu mưa cục bộ và dữ liệu mạng lưới thoát nước sẽ được xem xét khi có nguồn phù hợp và được phép sử dụng.

## Nguồn dữ liệu và đặc trưng theo ô

| Nguồn | Đặc trưng đề xuất | Điều kiện và cách xử lý dữ liệu |
| --- | --- | --- |
| `terrain_cells.parquet`, tổng hợp từ NASADEM | `relative_depression_m` được tính bằng cách lấy trung vị của các giá trị cao độ trung bình tại những ô ứng viên đất có tâm trong bán kính **750 m**, rồi trừ đi cao độ trung bình của ô đang xét. Giá trị dương cho biết ô đang xét thấp hơn khu vực lân cận. Sử dụng hệ tọa độ EPSG:32648. Các ô lân cận có thể thuộc vùng IFS khác. | Loại ô đang xét khỏi tập ô lân cận. Chỉ dùng các ô có `dem_valid_fraction ≥ 0,5` và yêu cầu ít nhất **8 ô lân cận hợp lệ**. Giữ các giá trị âm hợp lệ và ghi lại số ô lân cận. Bán kính thử nghiệm `750 m` tương đương khoảng ba ô MODIS. |
| `HCMC_water.gpkg` trong bộ dữ liệu IRD | `distance_to_named_waterway_m` là khoảng cách từ tâm ô đến đa giác sông, kênh, kinh hoặc rạch gần nhất trong lớp IRD, tính bằng mét. Khoảng cách bằng 0 nếu tâm ô nằm trong đa giác. | Kết quả kiểm tra tệp hiện có cho thấy cả 2.430 đa giác đều mang giá trị `fclass=water`. Chuẩn hóa mã Unicode, chữ hoa, chữ thường và khoảng trắng trong tên đối tượng. Sau đó, chọn các tên chứa từ `sông`, `kênh`, `kinh` hoặc `rạch`. Kết quả sơ bộ có 239 đa giác ứng viên. Kiểm tra lại danh sách tên trước khi chấm điểm và ghi nhận số đối tượng được chọn, độ phủ và các trường hợp ngoại lệ theo vùng. |
| ESA WorldCover 2021 v200, lớp `Map` có độ phân giải 10 m, mảnh dữ liệu `N09E105` | Trong phần ô nằm trong ranh giới nghiên cứu, `built_up_fraction` là tỷ lệ diện tích xây dựng (mã `50`) trên tổng diện tích có dữ liệu hợp lệ sau khi loại mặt nước thường xuyên (mã `80`). `worldcover_valid_fraction` là tỷ lệ diện tích có mã lớp hợp lệ trên toàn bộ phần ô nằm trong ranh giới nghiên cứu. | Giữ nguyên lớp phân loại gốc và tính các tỷ lệ theo diện tích giao. Chỉ tính tỷ lệ xây dựng khi dữ liệu hợp lệ phủ ít nhất **50%** diện tích phần ô nằm trong ranh giới và mẫu số sau khi loại mặt nước lớn hơn 0. Giá trị nằm trong `[0, 1]` hoặc được để trống nếu thiếu dữ liệu. Lưu phiên bản, URL, mã kiểm tra SHA-256 và thông tin ghi công ESA. |

Lấy ranh giới và tọa độ từ `cell_lookup.gpkg`. Kiểm tra vị trí trong hệ tọa độ EPSG:32648. Cả ba đặc trưng trong bảng được tính **riêng cho từng ô MODIS**. Vùng IFS chỉ xác định nhóm ô dùng chung dự báo. Việc lọc theo tên giúp phân biệt một số sông rạch với ao hồ, song sẽ bỏ sót các sông rạch chưa có tên trong dữ liệu IRD. Vì vậy, giá trị khoảng cách chỉ phản ánh các đối tượng đã được lập bản đồ và đưa vào danh sách.

Lần thử đầu tiên dùng hai nhóm diện tích trong phần ô có dữ liệu hợp lệ sau khi loại mặt nước thường xuyên, gồm **diện tích xây dựng** và **diện tích thuộc các lớp còn lại**. Nhóm còn lại có thể gồm cây xanh, đất trống hoặc các lớp phủ khác. `worldcover_valid_fraction` đo độ phủ dữ liệu để kiểm tra chất lượng. Tỷ lệ xây dựng là chỉ báo gần đúng về bề mặt ít thấm nước. Khả năng thoát nước thực tế còn phụ thuộc vào mạng cống, cửa xả, trạm bơm và tình trạng vận hành. Hiện chưa có các dữ liệu này ở cấp ô, nên kết quả ghi rõ hạn chế khi giải thích điểm. [IRD DataSuds](https://dataverse.ird.fr/file.xhtml?fileId=50145&version=1.0) · [ESA WorldCover](https://esa-worldcover.org/en/data-access) · [Chú giải lớp phủ ESA](https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/docs/WorldCover_PUM_V2.0.pdf) · [GeoPandas về phép ghép gần nhất](https://geopandas.org/en/stable/docs/reference/api/geopandas.sjoin_nearest.html)

## Điểm vùng và thứ hạng ô

### Mưa và triều ở cấp vùng–ngày

Dùng các cột dự báo đã có trong `unsupervised_zone_daily.parquet`. Chỉ dùng lượt dự báo và bản tin có khả năng sử dụng tại 00:00 theo giờ địa phương, theo quy tắc về thời điểm khả dụng của bộ dữ liệu. Nếu sau này có bảng điểm vùng đã được kiểm chứng, có thể nhận điểm theo khóa `(weather_zone_id, local_date)`, kèm phiên bản và thời điểm khả dụng.

| Biến | Vai trò |
| --- | --- |
| `forecast_rain_sum_mm` | Tổng mưa dự báo trong 24 giờ của ngày địa phương. |
| `forecast_rain_max_3h_mm` | Tổng mưa lớn nhất trong một cửa sổ gồm ba giờ liên tiếp. Dùng để nhận diện mưa tập trung trong thời gian ngắn. |
| `forecast_wet_hours_24h` | Số giờ có lượng mưa dự báo từ **0,1 mm** trở lên. Dùng để mô tả số giờ có mưa, kể cả khi những giờ này rải rác trong ngày. |
| `tide_phu_an_peak_m` | Đỉnh triều Phú An dự báo cho ngày đang xét, dùng chung giữa các vùng. |

Ví dụ, hai vùng–ngày đều có tổng mưa **24 mm**. Nếu toàn bộ mưa rơi trong ba giờ liên tiếp, tổng mưa lớn nhất trong ba giờ là **24 mm** và số giờ mưa có thể là **3 giờ**. Nếu mưa đều **1 mm mỗi giờ** trong cả ngày, tổng lớn nhất trong ba giờ là **3 mm** và số giờ mưa là **24 giờ**. Hai biến bổ sung giúp nhận diện sự khác nhau về mức tập trung và số giờ mưa.

Từ ngày 01/10, tính phân vị của tổng mưa ngày, mưa lớn nhất trong ba giờ và đỉnh triều so với ít nhất **20 ngày hợp lệ trước đó**. Tính phân vị mưa riêng theo vùng và phân vị triều một lần mỗi ngày. Các giá trị bằng nhau nhận thứ hạng trung bình. Dữ liệu tháng 9 dùng để tạo tập tham chiếu ban đầu.

| Cấu hình thử nghiệm | Cách tính điểm vùng |
| --- | --- |
| Chỉ mưa | Dùng phân vị tổng mưa ngày. |
| Mưa và triều | Lấy giá trị lớn hơn giữa phân vị tổng mưa ngày và phân vị đỉnh triều. |
| Mưa, mức độ tập trung của mưa và triều | Lấy giá trị lớn nhất trong ba phân vị của tổng mưa ngày, mưa lớn nhất trong ba giờ và đỉnh triều. |

So sánh thứ hạng của cả ba cấu hình trên cùng tập vùng–ngày đủ biến. Đưa số giờ mưa vào báo cáo đối chiếu, nhất là giữa các trường hợp có tổng mưa tương đương. Chỉ đề xuất đưa biến này vào công thức điểm sau khi có đủ ca kiểm chứng để đánh giá vai trò của mưa kéo dài. Vào ngày thiếu triều, lưu điểm của cấu hình chỉ mưa và đánh dấu chế độ này. Khi nhiều vùng nhận cùng điểm do đỉnh triều, ghi nhận đồng hạng. [Định nghĩa biến mưa theo giờ của Open-Meteo](https://open-meteo.com/en/docs/ecmwf-api) · [Cách tính các đặc trưng từ dữ liệu đã có](2026-12-04-hcm-cu-feature-engineering-open-meteo.md)

### Thứ hạng của ô trong vùng

Dùng cùng một tập ô có đủ cả ba đặc trưng cho mọi cấu hình. Chuyển từng đặc trưng thành phân vị trong vùng sao cho ô trũng hơn, gần sông rạch hơn hoặc có tỷ lệ xây dựng cao hơn nhận phân vị cao hơn ở đặc trưng tương ứng. So sánh bốn cấu hình gồm **chỉ độ trũng**, **độ trũng và tỷ lệ xây dựng**, **độ trũng và mức độ gần sông rạch**, và **cả ba đặc trưng**. Trong lần chạy đầu tiên, điểm ô là trung bình các phân vị của cấu hình với trọng số bằng nhau. Nếu nhiều ô bằng điểm, dùng `cell_id` để sắp xếp nhất quán và ghi lại số ô đồng điểm tại ngưỡng báo cáo.

Ghép điểm vùng với ô theo `weather_zone_id, local_date`. Lưu riêng điểm và thứ hạng vùng trong ngày, điểm và thứ hạng ô trong vùng, giá trị gốc của các biến và cờ chất lượng. Điểm vùng thay đổi theo ngày. Thứ tự các ô trong từng vùng được giữ cố định trong lần chạy đầu tiên. Tách hai thứ hạng giúp xác định một trường hợp bị xếp thấp ở bước chọn vùng hay ở bước ưu tiên ô. Lưu cả lý do khi ô thiếu dữ liệu hoặc ngày thiếu dự báo.

## Từ điểm ưu tiên đến kết quả kiểm tra ô

1. **Lập danh sách kiểm tra.** Với mỗi ngày được chọn, dùng cấu hình mưa, mức độ tập trung của mưa và triều để lấy **3 vùng đứng đầu**. Nếu thiếu triều, dùng cấu hình chỉ mưa và ghi rõ. Trong mỗi vùng được chọn, lấy tối đa **5 ô đứng đầu** theo cấu hình đủ ba đặc trưng và tối đa **2 ô đối chiếu** lấy từ nửa dưới bảng xếp hạng. Lưu tham số lấy mẫu để có thể chọn lại cùng các ô đối chiếu. Nếu vùng đồng điểm tại vị trí cắt danh sách, dùng `weather_zone_id` để chọn nhất quán và ghi nhận các vùng đồng hạng. Các số này là ngân sách thử nghiệm cho việc kiểm tra thủ công. Danh sách có `cell_id`, ngày địa phương, vùng, vị trí hoặc hình học ô, thứ hạng, điểm vùng, điểm ô, nhóm chọn và lý do chọn để người kiểm tra tìm đúng vị trí.
2. **Đối chiếu bằng chứng theo vị trí và thời gian.** Tra hồ sơ hiện có trong `label_reviews.csv`, IRD, hồ sơ ngập đường và ảnh hoặc nhật ký hiện trường khi có. Xác định đoạn hoặc điểm được ghi nhận nằm trong ô nào, thời gian quan sát thuộc ngày địa phương nào và nguồn có đủ rõ để xác định tình trạng ngập hay không. Dùng MODIS làm bằng chứng bổ trợ theo cửa sổ UTC của ảnh. Các đoạn đã xác nhận độc lập vẫn được đối chiếu với thứ hạng dù nằm ngoài danh sách ưu tiên, để phát hiện các ca bị xếp thấp.
3. **Ghi kết quả kiểm tra.** Mỗi kết quả lưu `cell_id`, `local_date`, `event_id` nếu xác định được, vị trí hoặc đoạn đường, thời điểm hoặc khoảng thời gian quan sát, `source_ref`, độ chính xác vị trí, trạng thái và lý do. Gán `flood_label=1` khi bằng chứng xác nhận ngập ở đúng ô và trong ngày đang xét. Gán `flood_label=0` khi có bằng chứng đủ về phạm vi và thời gian để xác nhận ô khô trong cửa sổ đánh giá. Một ảnh chụp đường khô tại một thời điểm chỉ xác nhận trạng thái lúc chụp. Hồ sơ thiếu bằng chứng, không định vị được hoặc có nguồn mâu thuẫn giữ nhãn trống. Các kết quả rà được lưu trong tệp riêng để bảo toàn dữ liệu gốc.
4. **Chuẩn bị dữ liệu cho mô hình học sau này.** Ghép nhãn đã xác nhận với đặc trưng theo `(cell_id, local_date)`. Chỉ đưa ô–ngày đủ đặc trưng và có nhãn `0` hoặc `1` vào bảng ứng viên huấn luyện. Cột đầu vào gồm dự báo khả dụng trước giờ chấm điểm và các đặc trưng không gian. `flood_label` là biến đích. Giữ `event_id` và ngày để chia tập theo thời gian và giữ các ghi nhận cùng một đợt trong cùng tập. URL nguồn, tình trạng quan sát, ảnh vệ tinh cùng ngày và lý do rà dùng để truy xuất và kiểm chứng. Khi chưa có cả hai lớp và đủ các đợt độc lập để chia tập, dùng kết quả cho đánh giá thăm dò thứ hạng và báo rõ độ phủ nhãn.

## Kiểm chứng qua nhiều đợt

- **Giai đoạn năm 2025 có điểm vùng theo ngày.** Bắt đầu với hai ô đã được xác nhận ngập trong đợt ngày 06/11. Kiểm tra riêng vị trí và thời điểm quan sát của sáu ô có nguồn ghi nhận ngày 08/11 trước khi xác nhận nhãn. Chỉ đối chiếu thêm hồ sơ khi có thể xác định được đoạn đường hoặc mốc ngập cụ thể. Khi chia tập dữ liệu, giữ toàn bộ các ghi nhận của cùng một đợt trong cùng một tập. Nếu vẫn chỉ xác nhận được một đợt trong giai đoạn này, báo cáo kết quả của đợt đó và ghi rõ số đợt còn thiếu để đánh giá qua nhiều đợt.
- **Hồ sơ EPT 2010–2013 dùng để kiểm tra thứ hạng theo vị trí.** Đọc tệp `RiskComponents/flood_events/EPT_FloodedStreets_2010-2013.xlsx` trong gói dữ liệu trên Zenodo. Lưu mã đợt, ngày, nguồn, mốc đầu và mốc cuối hoặc tọa độ, sai số vị trí, lý do chấp nhận bằng chứng và khóa của các ô được đối chiếu. Sử dụng những đoạn ngập có thể xác định từ hồ sơ. Giữ trạng thái cần kiểm tra đối với hồ sơ chỉ ghi tên một tuyến đường dài. Đối chiếu hồi cứu các đoạn đường với lớp địa hình và lớp phủ hiện có. Với WorldCover 2021, phép đối chiếu phản ánh lớp phủ năm 2021 tại các vị trí có ghi nhận ngập từ năm 2010 đến năm 2013. Báo cáo kết quả từ hồ sơ cũ với mẫu số riêng cho giai đoạn 2010–2013.
- **Thước đo đánh giá.** Xác định trước hai ngưỡng gồm **5% và 10% số ô đứng đầu trong vùng**. Với mỗi đợt, ghi thứ hạng của vùng nếu đã tính được điểm vùng trong ngày. Ghi thứ hạng cao nhất trong số các ô được xác nhận ngập và kiểm tra xem có ít nhất một ô được xác nhận ngập lọt vào nhóm đầu ở từng ngưỡng hay không. Báo cáo số đợt, số đoạn đường và số ô đủ điều kiện, số ô đồng điểm tại ngưỡng và lý do loại từng trường hợp. Đếm số ô thuộc cùng một đoạn đường trong cùng một đợt để mô tả phạm vi. Dùng đợt ngập làm đơn vị so sánh chính. Các hồ sơ chưa rõ hoặc thiếu quan sát được giữ ở trạng thái chưa xác định. Phạm vi đánh giá hiện tại là thứ hạng của các trường hợp đã được kiểm tra.

[Hồ sơ EPT và mô tả gói dữ liệu](https://zenodo.org/records/13912900) · [Nguồn rà sáu ô ngày 08/11](../../didung-flood-ml/reports/doi-chieu-nguon-ngap-2025-09-11.md)

## Bàn giao, tác động và rủi ro

| Đầu ra ngoại tuyến | Nội dung |
| --- | --- |
| Bảng đặc trưng theo `cell_id` | Các giá trị không gian gốc, trạng thái chất lượng và phiên bản nguồn. |
| Bảng điểm vùng–ngày và bảng xếp hạng ô–ngày | Điểm và thứ hạng theo cấu hình. Bảng vùng dùng khóa `(weather_zone_id, local_date)`. Bảng ô dùng khóa `(cell_id, local_date)`. |
| Danh sách kiểm tra và bảng kết quả đã rà | Danh sách chỉ ra ô nào cần kiểm tra, ở đâu và vào ngày nào. Bảng kết quả ghi nhận trạng thái xác minh, nguồn, thời điểm quan sát và nhãn nếu đủ bằng chứng. |
| Bảng ứng viên huấn luyện và báo cáo kiểm chứng | Bảng ứng viên gồm đặc trưng đầu vào và nhãn đã xác nhận theo ô–ngày. Báo cáo ghi số đợt, mức độ bao phủ của nhãn, thứ hạng qua từng cấu hình và các trường hợp thiếu bằng chứng. |

- Lưu các kết quả vào thư mục dành riêng cho thử nghiệm ngoại tuyến. Kiểm tra tính duy nhất của khóa, tính nhất quán của phép ghép, tỷ lệ dữ liệu thiếu, thời điểm dữ liệu có thể được sử dụng và phạm vi địa lý của đầu ra. Bảng chi tiết lưu trạng thái chất lượng, phiên bản dữ liệu và lý do từng ô không đủ điều kiện.
- Lưu riêng các tệp nguồn và kết quả mới để có thể chạy lại thử nghiệm theo từng phiên bản dữ liệu. Dữ liệu IRD được cấp phép theo CC BY-NC 4.0. Trước khi chia sẻ dữ liệu dẫn xuất, đối chiếu điều khoản của từng nguồn và ghi công theo yêu cầu.
- Các rủi ro chính gồm sai số cao độ của DEM trong đô thị, chênh lệch thời gian giữa lớp phủ năm 2021 và kỳ dự báo, thiếu sông rạch chưa có tên trong dữ liệu, thiếu thông tin kết nối thủy văn với các trạm và sai số định vị trong hồ sơ ngập đường. Phân tích kết quả theo vùng và theo nguồn để xác định những nơi có độ phủ thấp. Các ngưỡng, bán kính và trọng số là giá trị thử nghiệm được xác định trước khi xem thứ hạng của các trường hợp dùng để kiểm chứng.

## Câu hỏi mở

- Có thể tiếp cận nhật ký ngập đã được xác minh của SCFC hoặc Sở Xây dựng trong giai đoạn năm 2025 không? Nếu có, dữ liệu được phép sử dụng trong phạm vi nào?
- Lớp IRD có bỏ sót các kênh quan trọng ở những vùng mà EPT hoặc IRD ghi nhận ngập không? Nếu cần bổ sung nguồn dữ liệu đường thủy hoặc xác định trạm thủy văn đại diện sau khi kiểm tra, cần cập nhật tài liệu đặc tả.
- Khi có đủ các đợt ngập độc lập để kiểm chứng, việc bổ sung tỷ lệ xây dựng và khoảng cách đến sông rạch có giúp các ô đã ngập được xếp hạng cao hơn so với cấu hình chỉ dùng độ trũng không?
