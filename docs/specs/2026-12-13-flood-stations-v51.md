# DiDung V5.1 · Trạm triều theo vị trí

**Đã duyệt toàn bộ thiết kế và [bản vẽ](2026-12-13-flood-stations-v51.html).** Tiếp nối [V5.0](2026-12-13-flood-watch-v5.md) và [Supabase Local](2026-12-13-flood-supabase-local.md). Mục tiêu: trả lời trạm nào có cơ sở tham khảo, căn cứ gì, có được dùng để cảnh báo hay không. Mỗi điểm có kết quả, kể cả chưa xác định được trạm.

## Phạm vi và nguồn

19 hồ sơ: 17 đã định vị (5 nhạy triều, 12 nhạy mưa), 2 còn thiếu hình học. 25.681 đoạn của V5.0 dùng cho rà soát không gian offline. Giữ nguyên mưa IFS, quy tắc V4.1, Ridge V2 và trọng số xếp hạng V5.0. Không thay auth, Cloud, schema, cron, bộ nhãn, hay suy độ sâu và xác suất ngập. Tách kết quả rà thủy hệ khỏi dự báo vận hành.

### 5.1.1 · Trạm và mạng nước

- Dùng bản lưu [MucNuoc.xls](https://opendata.hochiminhcity.gov.vn/sites/default/files/MucNuoc.xls) và [ThuyHe_line.xls](https://opendata.hochiminhcity.gov.vn/sites/default/files/ThuyHe_line.xls) của TP.HCM; kiểm SHA-256 theo `source_audit.json`. Dùng LibreOffice có sẵn để xuất CSV tạm. Kiểm cột, trùng, tọa độ và số dòng. Dùng `kinhDo,viDo`, không dùng `toaDoX,toaDoY` bằng 0. Phú An (106.707777778, 10.7786111111), Nhà Bè (106.734722222, 10.6394444444). Kho 1995–2022 chỉ cấp tọa độ, không cấp mực nước hiện hành.
- [Bản tin Đài KTTV Nam Bộ 07/11/2025](https://www.phongchonglutbaotphcm.gov.vn/phocadownload/2025/11-2025/HCMC_TVHN_20251107.pdf) ghi Phú An – Sài Gòn, Nhà Bè – Đồng Điền. Đối chiếu với [IRD HCMC_water.gpkg](https://doi.org/10.23708/8Y16HU) (CC BY-NC 4.0, ghi công OSM), 2.430 vùng nước; đối chiếu tên, địa bàn, điểm đầu/cuối khi có. Lưu nguồn, SHA, hệ tọa độ, ID, tên và sai khác. Nhà Bè gần Rạch Dơi – Sông Kinh, chưa có căn cứ đồng nhất với Đồng Điền. Không tự đổi tên hoặc nối qua khoảng hở.

### 5.1.2 · Ghép không gian

- GeoPandas/Shapely, EPSG:32648. Chỉ chọn đa giác sông/kênh/rạch có tên cụ thể, hợp lệ; tách phần rời của MultiPolygon. Tạo cạnh vô hướng khi hai phần giao/chạm, không suy hướng truyền triều. Ghi các phần bị loại. Đối chiếu trạm với thủy hệ đúng tên trong phạm vi 100 m. Nếu tên không khớp, lưu ứng viên và cờ xung đột, chặn gán tự động cho trạm đó.
- Ghép hình học thật của từng điểm/đường với bờ gần nhất; lưu khoảng cách tối thiểu, ID, tên, chuỗi kết nối và độ trũng tương đối V15. Tách khoảng cách thật khỏi khoảng cách trung bình theo ô V5.0. Độ trũng là ngữ cảnh địa hình, không phải độ sâu hay bằng chứng thoát nước. Không chọn tùy ý khi đồng hạng khác thủy hệ. Bảo toàn ID, báo cả đoạn không khớp và 2 hồ sơ chưa định vị.

### 5.1.3 · Đối chiếu lịch sử

- Từ `flood_observation_log.parquet` V15 chỉ lấy `target=1` đúng hình học theo danh mục V5.0. Đối chiếu 9 liên kết ban đầu trên R3, T2 và CSGT-tide-09. Loại trùng theo địa điểm, đợt và thời gian; báo riêng số đợt độc lập. Không nhân quan sát theo ô hay gán cho đoạn lân cận.
- Cho từng trạm, so giờ quan sát (UTC+7) với đỉnh **thực đo** gần nhất trong ±3 giờ từ `thanh_da_pilot_v2/station_tide_extrema.parquet`. Ghi thời điểm, cao trình m, chênh lệch phút (quan sát trừ đỉnh), URL, ngày phát hành, lý do loại. Chỉ có khung hoặc khoảng giờ thì báo khoảng chênh lệch, không tự lấy giữa khung. Báo đồng hạng, thiếu dữ liệu, trùng đợt. Không coi chênh lệch này là độ trễ truyền triều đã hiệu chuẩn. Không dùng thực đo tương lai cho dự báo hoặc dùng lịch sử để tự xác minh trạm.

### 5.1.4 · Phân loại và rào chắn

1. `verified`: chỉ chấp nhận liên kết đã rà thủ công đúng vị trí, trạm, nguồn, ngày rà, thời gian hiệu lực bao trùm khung và nhạy triều theo [V4.1](2026-12-13-flood-watch-v4/01-sites.md). Không tạo bằng chứng giả. Lưu riêng thông tin gốc. Chỉ loại này được vào quy tắc triều đã có.
2. `estimated`: ứng viên nghiên cứu duy nhất khi bờ trong 500 m, có địa hình, cùng phần nước hoặc tối đa một cạnh tới phần nước khớp trạm, không có xung đột/đồng hạng. Chỉ đề xuất cho điểm nhạy triều; tập đoạn offline chỉ ghi ứng viên không gian. 100 m, 500 m và một cạnh là ngưỡng lọc thăm dò, không phải giới hạn vật lý. Giữ `verified:false`, không sinh cảnh báo hay sửa điểm ML.
3. `unknown`: mọi trường hợp khác, nêu lý do, kể cả chưa xác minh nhạy triều. Lưu cả căn cứ loại từng trạm. Bằng chứng đến sau giờ chốt chỉ hiện tham khảo, không hồi tố.

### 5.1.5 · Supabase Local, dự đoán và UI

- Xuất báo cáo JSON nhỏ, bảng đối chiếu lịch sử và Parquet đoạn trong kho local. Lệnh Node `--supabase --stations` đọc kết quả khóa theo hash danh mục, chỉ chạy trên stack native loopback đã duyệt. Ghi bản rà vào `flood_sites` dưới revision riêng không active, `station_links` và `evidence` JSONB sẵn có. Đọc lại, đối chiếu khóa, nội dung và revision gốc; từ chối xung đột. Ghép thông tin rà vào bản sao trong bộ nhớ của site đang hoạt động. Không ghi đè bản cũ, không sửa unique index, RLS hay DDL. Chạy lại 3 khung khả dụng và xếp hạng V5.0; kết quả tham khảo nằm trong snapshot có mã băm.
- MVVM: Model xuất trạng thái và căn cứ theo điểm cho API local đã xác thực; hook định dạng; View giữ thẻ chi tiết hiện có, thêm dòng trạm, trạng thái và giải thích như bản vẽ. Hiển thị cho điểm tham khảo và điểm có cảnh báo nếu có dữ liệu V5.1. Chỉ hiện mực nước theo bản tin còn hạn tại trạm, không gán cho đường. Không đổi giao diện khi không có dữ liệu V5.1.

## Kiểm tra, tác động và hoàn tác

Đối soát tổng danh mục, số đoạn, số trạm mỗi loại, nguồn và trường hợp thiếu; nạp lần hai không trùng. So cùng phiên trước/sau, khi không thêm liên kết đã xác minh thì cờ mưa/triều, số cảnh báo và điểm ML phải giữ nguyên. Kiểm `tsc`, lint, build và bộ có sẵn. Không tạo file test. Rủi ro: tên khác nhau, bản đồ cũ, đa giác chạm không chứng minh dòng chảy, cống/đê và mẫu lịch sử thưa. Không khẳng định đại diện thủy văn từ ứng viên. Hoàn tác: chạy lại `--supabase` không kèm `--stations`, giữ bản rà không active và dữ liệu gốc.

**Câu hỏi mở:** Có hồ sơ xác nhận Đồng Điền với Rạch Dơi – Sông Kinh hoặc liên kết trạm–đường cụ thể không? Nếu chưa có, vẫn triển khai và giữ trạng thái chưa xác minh.
