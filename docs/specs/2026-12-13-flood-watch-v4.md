# DiDung V4.1 · Bản đồ dự báo nguy cơ ngập theo đường

**13/12/2026 · Đã duyệt A–C và triển khai trong repo. Chưa phát hành Cloud.** [Xem bản đồ mẫu](2026-12-13-flood-watch-v4/preview.html) · [Xem phản hồi GeoJSON](2026-12-13-flood-watch-v4/09-api.md) · [Thiết kế Supabase](2026-12-13-flood-watch-v4/08-database.md)

## Kết quả người dùng cần

Vào **/app#app-map → Nguy cơ ngập**, chọn khung giờ hoặc ngày mai. Web đánh dấu giao lộ bằng ghim và tô theo hình dạng đoạn đường được xác minh. Chọn trên bản đồ hoặc danh sách để xem tên đường, hai mốc giới hạn, tọa độ, thời gian, lý do, độ đầy đủ và nguồn. Tên đường và hình học là phần bắt buộc của mỗi dự báo được vẽ. Danh sách chưa định vị tách riêng.

Bản trước dừng ở thẻ phát lại. Bản này đưa dự báo lên bản đồ đang có, thêm luồng dữ liệu thật, lưu phiên trong Supabase và dùng Ridge V2 cho ngày mai. Phần phát lại phục vụ đánh giá và không được lẫn với dữ liệu trực tiếp. Đề xuất mở rộng ngoài [phạm vi F04 của PA5](2026-12-13-pa5/16-eda.md), chưa thay đổi tiêu chí nghiệm thu PA5.

## Dữ liệu đi tới bản đồ như thế nào?

1. Từ danh mục địa điểm có bằng chứng, xác định hình học đường theo OpenStreetMap, vùng mưa IFS, các tác nhân và liên hệ trạm. Xác minh một lần theo phiên bản. Địa danh và tọa độ đi theo mã địa điểm xuyên suốt.
2. Lấy lượng mưa theo giờ từ Open-Meteo cho từng vùng, chuẩn hóa thành tổng ba giờ và so với P90. Đọc hai trạm từ bản tin thủy văn gốc. Lúc 12 giờ, chạy thêm Ridge V2 cho cực đại ngày mai khi hợp lệ.
3. Bộ quy tắc tại Model xét riêng mỗi điểm và thời gian. Kết quả gồm cờ mưa, cờ triều, căn cứ của V2 và trạng thái kết hợp. Chỉ bật dự báo tại đường khi tín hiệu khớp đặc tính đã xác minh.
4. Supabase lưu nguồn, danh mục, phiên tính và từng kết quả. API đọc phiên hoàn tất đã công bố, trả GeoJSON theo thời hạn. Mapbox vẽ đúng hình học và danh sách dùng chung kết quả.

| Chế độ | Mưa | Triều | Ý nghĩa |
|---|---|---|---|
| Khung hiện tại và kế tiếp, mỗi khung 3 giờ | Tổng ba giờ cùng phiên IFS | Đỉnh gốc có giờ trong khung | Biết khung nào cần theo dõi. Hiện giờ bắt đầu thực tế kể cả khi khung đã bắt đầu |
| Ngày mai, phát từ 12:00 | Tám tổng ba giờ, nêu khung đạt ngưỡng | Cực đại gốc và cực đại hiệu chỉnh Ridge V2 | Nêu nguy cơ theo ngày. Hai yếu tố có thể xảy ra khác giờ |

## Chọn mô hình

[Đánh giá V2](../reports/tide-d1-v2/README.md) chọn Ridge α = 100 theo tiêu chí validation. Trong 161 mẫu kiểm tra năm 2026, MAE 4,967 cm so với 5,025 cm của bản tin, Balanced MAE 5,004 so với 5,100 cm, cùng bỏ sót 6/28 mẫu cấp III. OLS đạt MAE test 4,936 cm nhưng bị loại do tăng bỏ sót trên validation. [V3](../reports/tide-d1-v3/README.md) không tìm được bộ biến mới tốt hơn trên sáu fold. Không so trực tiếp hai kỳ test khác nhau.

Chọn [tệp Ridge V2 đã khóa trên 316 mẫu](../reports/tide-d1-v2/final/model.json) để tái lập, giữ nguyên ba biến và hệ số. Đầu ra là số mét tại trạm. Việc gán nguy cơ cho đường do quy tắc đảm nhiệm. Không huấn luyện lại bằng nhãn ngập giả hoặc tự động thay bằng tệp V3 refit 477 mẫu.

## Các phần đã duyệt

| Giai đoạn | Tài liệu | Đầu ra |
|---|---|---|
| A | [01 · Địa điểm](2026-12-13-flood-watch-v4/01-sites.md) · [02 · Open-Meteo](2026-12-13-flood-watch-v4/02-rain.md) · [03 · Triều và V2](2026-12-13-flood-watch-v4/03-tide.md) | Danh mục sáu ứng viên, ghép vùng và trạm, bản tin và suy luận V2 |
| A | [04 · Bộ quy tắc](2026-12-13-flood-watch-v4/04-decision.md) · [07 · Đánh giá](2026-12-13-flood-watch-v4/07-evaluation.md) | Quyết định theo điểm, theo ngày và theo khung. Đối chiếu từng nguồn |
| B | [05 · Kiến trúc và lịch chạy](2026-12-13-flood-watch-v4/05-integration.md) · [08 · Database, DDL, quyền và rollback](2026-12-13-flood-watch-v4/08-database.md) · [09 · API](2026-12-13-flood-watch-v4/09-api.md) | Migration có phiên bản, đồng bộ, truy vấn bản đồ có xác thực |
| C | [06 · Giao diện](2026-12-13-flood-watch-v4/06-ui.md) · [Bản vẽ](2026-12-13-flood-watch-v4/preview.html) | Lớp nguy cơ ngập trong MapCard hiện có, điểm và đoạn đường, danh sách đồng bộ |

## Giới hạn và câu hỏi mở

- Đã tìm thấy nút đường và chuỗi đoạn trong dữ liệu OSM cục bộ. Cần rà đúng phạm vi lịch sử và liên hệ trạm trước khi đưa vào luồng thật. Chưa xác minh được trạm thì vẫn có thể hiện nguy cơ do mưa nếu đủ căn cứ. Vị trí chưa có trong danh mục là ngoài độ phủ.
- Chưa có bằng chứng cho độ sâu, phần trăm ngập hay khả năng lưu thông. Không vẽ vùng ngập suy diễn, không phát chỉ dẫn đường đi hay gửi thông báo. Tách tin chính thức khỏi nhận định thử nghiệm.
- Đề xuất khởi đầu bằng nhập bản tin qua công cụ có người rà mỗi ngày, tự động hóa mưa và tính toán. Cần thống nhất người phụ trách rà bản tin, trạm và hình học trước khi mở vận hành. Không lưu thông tin vị trí cá nhân.
- Đã duyệt A–C, DDL, nguồn, lịch và bản vẽ. Xem [báo cáo triển khai](../reports/flood-watch-v4/README.md) và [hướng dẫn phát hành](../reports/flood-watch-v4/operations.md).
