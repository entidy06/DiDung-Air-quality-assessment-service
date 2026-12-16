# V5.4 · Nguy cơ theo đoạn đường trong 3 giờ

**Đã duyệt V5.4 local** · [Bản vẽ](2026-12-14-flood-segment-risk.html) · [V5.3](2026-12-14-flood-rank-v53.md)

## Mục tiêu và phạm vi

Trong chế độ `local`, thêm mục «Xếp hạng ML» cạnh «Điểm đã rà» của lớp ngập. Mặc định mở xếp hạng ở khung 3 giờ hiện tại. Cho biết đoạn nào được xếp cao, điều kiện tại đó, mức độ có thể kết luận và khi nào có xác suất. Giữ nguyên lớp điểm cũ, AQI, Cloud, schema, xác thực và trọng số. Không phát cảnh báo tự động từ thứ hạng. Không mở rộng dự báo 3 giờ thành xác suất cả ngày.

## Dữ liệu và hiển thị

- `flood:watch` chạy xếp hạng sau khi tạo snapshot V5.2 thành công. Tái sử dụng `original_drop0` V5.3 (trung bình ba seed, mô hình thử nghiệm đã chọn từ benchmark), dữ liệu IFS đúng chốt, địa hình và thủy hệ. Tính riêng từng khung hiện tại và kế tiếp với mưa của khung đó. Không tự gán 0 cho vùng thiếu mưa. Đầu ra mới riêng, ghi nguyên tử, không thay Parquet nghiên cứu. Lỗi ML không chặn cập nhật điểm đã rà.
- Ghép `segment` với `segments.parquet`, lấy đường thực, độ dài theo mét trước khi chuyển sang WGS84, hai đầu đoạn, tên, thời gian, mã phiên, SHA mô hình và số đoạn đủ dữ liệu. Xếp giảm dần, đồng điểm cùng hạng, sắp tiếp theo ID. Trả 5 đoạn đầu và các đoạn đồng hạng cuối, có bộ lọc theo tên đường trên toàn tập; giữ hạng toàn cục khi lọc. Báo số đoạn bị loại khi thiếu vùng. Không suy kết quả cho cả con đường hoặc phân biệt mặt cầu và đường dưới cầu từ địa hình ô lưới.
- API local đã xác thực chỉ trả đoạn của đúng khung, mã phiên, phiên bản mô hình và thời gian nhận hợp lệ. Model chuẩn bị dữ liệu, ViewModel định dạng và giữ lựa chọn đồng bộ danh sách với Mapbox. Chọn hàng để thấy hai đầu A/B, chiều dài và vị trí chính xác, chỉ tô đoạn được chọn. Khi tải: «Đang tính thứ hạng…». Thiếu/sai/hết hạn: «Chưa có xếp hạng cho khung này». Không khớp tên: «Không tìm thấy đoạn đường». Khung ngày mai: «Xếp hạng chỉ có cho khung 3 giờ» và cho phép xem điểm đã rà. Không giữ kết quả khung trước. Thiếu nền bản đồ vẫn có danh sách và tọa độ.
- **Nguyên nhân:** mặc định «Chưa xác định». Tách ghi nhận có nguồn khớp đoạn và thời gian khỏi yếu tố dự báo. Chỉ ghi nguyên nhân khi báo cáo kiểm chứng nêu rõ nguyên nhân và phạm vi áp dụng; kèm nguồn, thời gian. Mưa dự báo, cao độ tương đối và khoảng cách thủy hệ theo ô lưới không chứng minh nguyên nhân. Không quy cho triều, cống hoặc thoát nước từ dữ liệu này. Với từng đầu vào, thay riêng giá trị bằng trung bình tập học trong trọng số, giữ nguyên hai giá trị khác, tính chênh lệch điểm. Chỉ nêu yếu tố làm điểm giảm nhiều nhất khi thay thế nếu chênh lệch dương; đây là độ nhạy của mô hình, không phải phần trăm đóng góp hay tác động nhân quả. Lưu ý nếu mô hình ưu tiên cầu, vị trí cao hoặc ít mưa.

## Điều kiện hiển thị xác suất

Đại lượng cần ước lượng: xác suất ít nhất một phần mặt đường trên đoạn bị ngập trong khung 3 giờ, theo dữ liệu có tại giờ chốt. Hiện `probability = null`, hiển thị «Chưa đủ dữ liệu», không hiện 0%. Không chuyển điểm, softmax giữa các đoạn, thứ hạng, tỷ lệ seed hay phân vị thành xác suất. Tập nền không có nhãn khô, 5 ca benchmark đã dùng xem kết quả.

Để mở phần trăm cần thống nhất tiêu chí ngập và phạm vi quan sát, thu nhãn ngập và không ngập đại diện đúng đoạn–khung (nhãn âm phải quan sát đủ toàn đoạn và thời gian), biết tỷ lệ nền hoặc thiết kế lấy mẫu. Chia theo đợt và thời gian, tách tập huấn luyện, hiệu chỉnh và kiểm tra độc lập. Đối chiếu biểu đồ độ tin cậy, Brier so với tỷ lệ nền, sai số theo địa bàn và mùa, độ bất định và độ phủ. Chốt tiêu chí đạt trước khi kiểm định, duyệt mô hình riêng trước khi bật «Xác suất ngập trong 3 giờ: …%». Ngoài miền đã kiểm định vẫn để null. Không huấn luyện bộ phân loại hoặc tích hợp nguồn mới trong bản này.

## Đối chiếu, tác động và hoàn tác

Đối chiếu khung 12:00–15:00 ngày 14/12: D9 `f991b30b525e0300368c`, 106,4 m, hạng 4/25.681, mưa 1,0 mm, độ trũng −0,891 m (địa hình cao hơn xung quanh), cách thủy hệ theo ô 14,8 m. Thay khoảng cách bằng trung bình học thì điểm giảm 4,037; thay độ trũng giảm 1,255; thay mưa giảm 0,143. Không suy ngập thật. Kiểm tra khung thiếu mưa, trùng tên, đồng điểm, phiên cũ, thu hẹp màn hình và lỗi ML. Chi phí: chạy Python mỗi phiên, đọc hình học và ghi tệp local. Hoàn tác bằng dừng bước xếp hạng và dùng lớp điểm V5.2. Câu hỏi mở: nguồn nào có quan sát đủ cả khung, tiêu chí nào phân biệt ngập với đọng nước?

Nguồn: [hiệu chỉnh xác suất](https://scikit-learn.org/stable/modules/calibration.html), [Mapbox LineString](https://docs.mapbox.com/mapbox-gl-js/example/geojson-line/), [GeoPandas](https://geopandas.org/en/stable/docs/reference/api/geopandas.GeoDataFrame.to_crs.html), [dữ liệu và giới hạn V5](../reports/flood-watch-v5/README.md).
