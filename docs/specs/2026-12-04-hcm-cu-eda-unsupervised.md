# Audit và đề xuất EDA cho phát hiện bất thường liên quan đến ngập tại TP.HCM cũ

## Mục tiêu và phạm vi

Xếp hạng các ô–ngày đáng kiểm tra bằng dữ liệu mưa, địa hình và triều khi có chuỗi đủ chất lượng. Đơn vị hiển thị là ô MODIS theo ngày địa phương từ 01/09 đến 30/11/2025. Đơn vị học tín hiệu thời tiết là vùng lưới mưa × ngày. Đầu ra ban đầu là điểm bất thường và thứ tự ưu tiên rà soát. Tập quan sát hiện có chỉ hỗ trợ đánh giá thăm dò.

Dùng địa giới TP.HCM trước 01/07/2025, gồm TP Thủ Đức và các quận, huyện cũ, trong đó có Củ Chi, Nhà Bè và Cần Giờ. Phạm vi phân tích là đất liền và các ô có phần đất ven sông, ven biển. Phần biển ngoài phạm vi phân tích ngập mặt đất. Chốt đường bờ và polygon trước khi chốt số ô. [Quyết định 1711/QĐ-TTg](https://datafiles.chinhphu.vn/cpp/files/vbpq/2025/01/1711-ttg.signed.pdf#page=2)

Số liệu thử dưới đây dùng GADM 4.1, lớp ADM1 Việt Nam gồm 63 đơn vị, đối tượng `VNM.25_1`. Phép đo UTM cho khoảng 2.109 km², trong khi quy hoạch nêu khoảng 2.095 km² phần đất liền. Do khác biệt giữa các bộ hình học, số ô hiện là số kiểm kê sơ bộ. Dùng bộ ranh giới cấp tỉnh trước sáp nhập có nguồn và giấy phép phù hợp để chốt lưới; đối chiếu đặc biệt đường bờ Cần Giờ. [GADM 4.1](https://gadm.org/download) · [Giấy phép GADM](https://gadm.org/license.html)

## Audit dữ liệu thực tế

| Nguồn | Kết quả đã kiểm tra | Hệ quả |
|---|---|---|
| Lưới MODIS | Polygon thử giao phần diện tích dương với **41.222 ô `h28v07`**, tương ứng 3.751.202 ô–ngày. Toàn bộ 1.936 ô thí điểm khớp ID và nằm trong tập kiểm kê. | Tái sử dụng ID và tệp vệ tinh hiện có. Giữ tỷ lệ phần ô trong ranh để nhận diện những ô chạm biên. |
| Open-Meteo | 364 lượt Single Runs, bốn lần khởi tạo mỗi ngày, đều trả cùng một vị trí lưới. 90/91 ngày thí điểm đủ 24 giờ. Ngày 01/09 thiếu mưa dự báo hợp lệ tại thời điểm ra quyết định. Tương quan Spearman giữa tổng mưa và cực đại mưa giờ là 0,91 theo ngày. | Giữ một dòng cho mỗi vị trí lưới × ngày. Kiểm tra mức trùng thông tin của hai biến mưa. Số dòng sau nhân theo ô chỉ phản ánh độ chi tiết đầu ra. |
| NASADEM | ZIP `n10e106` cho cao độ trung bình và cực tiểu ở **36.595/41.222 ô**. Trong 4.627 ô thiếu, 4.195 ở bắc vĩ tuyến 11°B và 432 ở phía đông giới hạn raster, không chồng nhau trong phép kiểm kê. | Kiểm kê bổ sung `n11e106` và `n10e107` theo ranh cuối. Sau khi ghép mosaic, đo tỷ lệ pixel DEM quan sát hợp lệ trong từng ô, nhất là vùng bờ. |
| MODIS | Đọc đủ 91 HDF tile `h28v07`. Mã 255 chiếm **81,94%** ở lớp 1 ngày và **84,39%** ở lớp 1 ngày đã che bóng mây. Có 20 ngày UTC toàn vùng thử mang mã 255 ở cả hai lớp. Lớp che bóng mây có 42.434 ô–ngày mang mã 3. | Phân tích tỷ lệ phát hiện trên các quan sát hợp lệ, kèm mẫu số và mức che phủ. Kiểm tra cụm mã 3 theo không gian, độ bền và vị trí ven nước. Mã 3 là bằng chứng vệ tinh cần đối chiếu, còn mã 255 biểu thị thiếu quan sát. |
| IRD và nguồn rà tay | **21 báo cáo IRD** có tọa độ đại diện trong ranh thử và ngày trong kỳ. `Cause` do nguồn ghi gồm 11 triều, 6 mưa, 4 kết hợp. Độ chính xác vị trí gồm 13 thấp, 6 trung bình, 2 cao. Cả 21 nguồn đều mới ở trạng thái có tham chiếu chưa xác minh trong bảng IRD. CSV có 13 dòng có nguồn, 2 nhãn ngập cùng đợt 06/11 và chưa có nhãn xác nhận khô. | Một báo cáo có thể mô tả đoạn hoặc khu vực. Lưu sai số vị trí, ngày quan sát và mã đợt để rà. Loại bỏ giả định rằng mọi ô–ngày trống đều khô. |
| Triều và VIIRS | Dữ liệu processed chưa có chuỗi triều. Bản tin chính thức ngày 12/09 có cả thực đo và dự báo đỉnh/chân triều, bao gồm Phú An và Nhà Bè. Chưa kiểm kê độ phủ chuỗi triều cả kỳ. Manifest VIIRS hiện chỉ có hai truy vấn vùng thí điểm trả 0 granule. | Ưu tiên kiểm kê bản tin triều lịch sử. VIIRS chưa đóng góp dữ liệu trong lần audit này. |

Ngày **06/11** có hai ô được xác nhận ngập, nhưng điểm IFS hiện có chỉ dự báo **0,5 mm** cả ngày và **0,1 mm** ở giờ lớn nhất. Ngày **08/11**, sáu ô có nguồn mới trong CSV, cùng điểm IFS cho **2,2 mm** cả ngày. Hai ngày này là ca đối chiếu cho EDA và giúp kiểm tra mức bỏ sót nếu chỉ xếp hạng bằng mưa. Mẫu báo chí và IRD không đại diện cho tần suất các nguyên nhân ngập trên toàn thành phố.

[Open-Meteo Single Runs](https://open-meteo.com/en/docs/single-runs-api) · [Danh mục NASADEM](https://cmr.earthdata.nasa.gov/search/site/collections/directory/LPCLOUD/gov.nasa.eosdis) · [Hướng dẫn MODIS](https://www.earthdata.nasa.gov/s3fs-public/2025-04/MCDWD_VCDWD_UserGuide_RevE_04.22.25.pdf?VersionId=Po3vfVbnwG3mscki7ncvcRSCxpe0HY60#page=27) · [IRD DataSuds](https://doi.org/10.23708/8Y16HU) · [Bản tin triều 12/09/2025](https://www.phongchonglutbaotphcm.gov.vn/phocadownload/2025/09-2025/HCMC_TVHN_20250912.pdf)

## EDA đề xuất

1. **Phủ dữ liệu theo địa bàn.** Bản đồ ô–ranh và vùng mưa IFS. Đếm số vị trí thực sự khác nhau từ tọa độ trả về. Thêm bản đồ tỷ lệ DEM hợp lệ, tỷ lệ ô mặt nước thường xuyên và tỷ lệ ngày MODIS quan sát được. Đọc riêng khu trung tâm, ven sông và Cần Giờ để kiểm tra sự khác biệt về bề mặt.
2. **Mưa và triều theo thời gian.** Dùng một dòng cho mỗi ô mưa × ngày hoặc trạm × ngày. Vẽ tổng mưa, cực đại theo giờ và đỉnh triều, ghi rõ thực đo hay dự báo, kèm giờ phát. Đánh dấu các ngày có bằng chứng ngập. Xem phân bố, tương quan và mức đồng thời của mưa lớn với triều cao. Đối chiếu riêng 06/11 và 08/11.
3. **Địa hình và khả năng thoát nước.** Xem phân bố cao độ và độ dốc theo địa bàn, mức tương quan giữa cao độ trung bình/cực tiểu và bản đồ cao độ tương đối trong vùng lân cận. Kiểm tra nhóm sông, rạch, rừng ngập mặn và ô ven bờ trước khi chọn biến. Nếu có dữ liệu sông rạch đúng phiên bản và giấy phép, thử khoảng cách đến đường thủy trong CRS mét.
4. **Kiểm chứng theo đợt.** Lập bảng IRD, bài báo và vệ tinh kèm ngày/giờ, mốc tọa độ và độ chính xác. So sánh lớp MODIS thường với lớp che bóng mây, xem số quan sát hợp lệ bên cạnh số mã 3. Dùng cửa sổ quan sát nếu nguồn đủ chi tiết. Báo cáo ngày hoặc vị trí không đủ bằng chứng riêng.

## Tiền xử lý đề xuất

| Bước | Quy tắc xử lý và đầu ra |
|---|---|
| 1. Ranh giới và khóa | Tái dùng cách sinh ID từ `tile_cells()`, chỉ chọn ô giao diện tích dương với polygon ranh đã chốt. Tính phần diện tích trong ranh và phần mặt nước trên CRS mét. Giữ đầy đủ ô để audit, phân loại bề mặt để mô hình đô thị không học mặt nước thường xuyên như một dạng ngập. Lưu `cells.parquet` và lớp GeoPackage tra cứu. |
| 2. Địa hình | Mở rộng `terrain_features()` để ghép các tile NASADEM đủ phủ, gộp pixel hợp lệ sang MODIS và lưu tỷ lệ phủ cùng cờ NoData. Tính độ dốc trên CRS mét và thử cao độ tương đối so với vùng lân cận. Giữ cao độ âm hợp lệ. Dùng tỷ lệ pixel hợp lệ để quyết định ô nào đủ đầu vào. |
| 3. Mưa | Mở rộng `load_rain_runs()` và `daily_forecast()` theo khóa vị trí lưới IFS thực tế, giờ khởi tạo và ngày. Chọn một run đủ 24 giờ và khả dụng trước 00:00 giờ Việt Nam. Giữ độ trễ 6 giờ như giả định, kiểm tra độ nhạy theo độ trễ. Giữ 0 mm hợp lệ và để trống ngày thiếu. Gắn mỗi ô MODIS với một vùng mưa và lưu ID vùng. IFS HRES có độ phân giải khoảng 9 km theo tài liệu. |
| 4. Triều | Giữ trạm, giờ phát, giờ hiệu lực, loại thực đo/dự báo, đơn vị, hệ quy chiếu cao độ và URL. Dùng đỉnh triều và giờ đỉnh từ dự báo đã có ở giờ quyết định. Dùng thực đo cùng ngày cho EDA hồi cứu. Bản tin chỉ có đỉnh/chân triều thì chỉ tính đặc trưng từ các mốc đó. Gắn trạm theo khu vực thủy văn đã kiểm tra, giữ thiếu nếu chưa xác định được trạm đại diện. |
| 5. Bằng chứng | Dùng `read_modis_window()` với ngày UTC gốc và cờ thiếu quan sát. Giữ raw/CS độc lập, dùng 2–3 ngày nếu báo cáo rõ cửa sổ của composite. Tra IRD và bài báo bằng ngày địa phương cùng độ chính xác vị trí. Nguồn báo chí, MODIS trong cửa sổ đích và nhãn đã rà nằm trong bảng bằng chứng dùng để đối chiếu. |
| 6. Bảng học và chất lượng | Lưu `weather_zone_daily.parquet` theo vị trí mưa × ngày, `cell_daily.parquet` theo ô × ngày với khóa vùng mưa/trạm và cờ dữ liệu, cùng bảng bằng chứng riêng. Kiểm tra khóa duy nhất, ngày thiếu, miền giá trị, trùng vị trí mưa, tỷ lệ phủ, thời điểm khả dụng và số mẫu thực tế sau bỏ trùng. Giữ feature thiếu để thống kê. Lần chạy đầu chấm điểm trên các dòng đủ biến của cấu hình tương ứng. |

Nếu phân tích **hồi cứu**, có thể dùng mưa đo hoặc ước tính theo thời gian quan sát và triều thực đo để hiểu đợt ngập. Nếu mô phỏng **dự báo lúc 00:00**, mọi biến động phải có tại thời điểm đó. Dữ liệu dùng để kiểm chứng cần được giữ ngoài đầu vào của mô hình. [Open-Meteo ECMWF](https://open-meteo.com/en/docs/ecmwf-api) · [NASA IMERG](https://cmr.earthdata.nasa.gov/search/site/collections/directory/GES_DISC/gov.nasa.eosdis)

## Mô hình và đánh giá

1. **Đường cơ sở.** Xếp hạng tín hiệu mưa theo ô mưa × ngày và tín hiệu triều theo trạm × ngày. Dùng nhóm địa hình thấp và độ dốc nhỏ để ưu tiên các ô trong từng vùng có tín hiệu. Chạy được với mưa hiện tại như một thử nghiệm 90 ngày ở một vị trí. Ghi rõ mức đại diện của mỗi điểm đo.
2. **Isolation Forest.** Huấn luyện trên bảng thời tiết vùng × ngày sau bỏ trùng. Thêm triều khi có đủ dữ liệu ở thang thời gian và không gian tương ứng. Chốt danh sách biến sau EDA để tránh đặt trọng số lặp cho hai cột mưa tương quan cao. Dùng `-score_samples` để xếp mức bất thường. Khi lập danh sách nghi ngập, ưu tiên dị thường kèm tín hiệu theo hướng mưa mạnh hoặc triều cao. Chọn số vị trí rà theo ngân sách kiểm chứng. Điểm mô hình biểu thị mức bất thường.
3. **Đánh giá.** Chia theo thời gian và giữ trọn mỗi đợt ở một tập. Khi dùng đặc trưng tích lũy, chừa khoảng cách quanh ranh chia theo độ dài cửa sổ. Đối chiếu hạng của các ô có bằng chứng và số đợt có ít nhất một ô trong top K. Rà thêm mẫu có quan sát từ các nhóm điểm cao và thấp, gồm ngày triều cao ít mưa và ngày mưa lớn. Báo số mẫu và độ phủ quan sát kèm tỷ lệ xác nhận trong nhóm được rà. Hai nhãn dương hiện hữu là một ca kiểm tra, chưa đủ để ước lượng precision/recall cho toàn thành phố.

[Isolation Forest](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.IsolationForest.html) · [Chia tập theo thời gian](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html)

## Thứ tự triển khai và tiêu chí bàn giao

1. Chốt ranh giới lịch sử, mask đất/nước và ghép đủ NASADEM. Kết quả phải giữ đúng khóa MODIS đã có và công bố phạm vi cùng số ô đủ đầu vào.
2. Lập bản đồ số vị trí IFS thực tế, kiểm kê phần triều có thể dùng và viết bảng chất lượng. Chạy EDA với dữ liệu đã phủ, đánh dấu rõ vùng và ngày chưa phủ.
3. Chạy đường cơ sở và Isolation Forest trên cùng phạm vi đủ biến. Bàn giao danh sách ô–ngày xếp hạng có lý do, cờ chất lượng và kết quả đối chiếu từng đợt.

Đây là đề xuất cho pipeline offline. Audit đã đọc lại dữ liệu local và dùng GADM để tính sơ bộ. Ranh lịch sử cuối cùng, độ phủ của kho triều và khả năng phân biệt theo vị trí của các điểm IFS bổ sung vẫn cần xác nhận trước khi triển khai toàn địa bàn.
