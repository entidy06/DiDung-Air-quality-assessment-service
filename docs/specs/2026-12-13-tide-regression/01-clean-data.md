# 01 · Làm sạch và ghép dự báo với thực đo

[Spec tổng](../2026-12-13-didung-canh-bao-mua-trieu-theo-diem.md) · V1 ngoại tuyến · Đã duyệt và triển khai · 13/12/2026 · [Kết quả](../../reports/tide-d1-v1/README.md)

## Mục tiêu và đầu vào

Dựng đúng một dòng cho mỗi trạm và ngày đích có đủ bằng chứng. Không gán nhãn ngập, không thay dữ liệu gốc và không tải lại bản tin. Đường dẫn tính từ `didung-flood-ml/`.

| Nguồn cục bộ | Cách đọc và vai trò |
|---|---|
| `data/processed/hcm_old_3h_v3/tide_station_3h.parquet` | Bảng theo khung 3 giờ. Mở danh sách tide_extrema và giữ station_id, at_local, level_m, issued_at_local, nominal_date, source_ref của từng peak |
| `data/processed/thanh_da_pilot_v2/station_tide_extrema.parquet` | Quan trắc theo cực trị. Giữ station_id, observed_at_local, level_m, issued_at_local và source_ref của từng peak |

Mã SHA-256 đã đọc ở thời điểm soạn spec, theo thứ tự hai nguồn trên:

- `2699062d90abfb67586e3cc0951b83be4049a116017c2a229e8998c5e52f24fc`
- `8849092c95cac68b40af559e906cb7bef8d86a8ef67d3fe67938f9da0533c026`

Nếu khác hash, ghi phiên bản mới và giải thích chênh lệch. Thiếu tệp hay sai schema thì dừng và nêu rõ đầu vào lỗi. Tệp Parquet nằm trong thư mục Git bỏ qua.

## Hợp đồng xử lý

1. Tạo lịch tham chiếu 91 ngày từ 01/09 đến 30/11/2025 × hai trạm phu_an, nha_be. D là ngày địa phương của thời điểm cực trị theo Asia/Ho_Chi_Minh. Dùng khoảng nửa mở từ 00:00 D đến trước 00:00 D+1. Giờ 24:00 đã được quy đổi ở nguồn. Giữ nominal_date để truy vết. Các cực trị ngoài kỳ chỉ tính vào nhật ký nguồn.
2. Bỏ chân triều. Danh sách trống trong khung không đồng nghĩa mực nước 0. Giữ số hữu hạn có đơn vị m và cặp giờ hợp lệ. Không nội suy, không cắt giá trị cao theo phân vị. Phân biệt giờ phát dự báo với giờ phát bản tin chứa thực đo.
3. Chốt dự báo lúc 12:00 ICT ngày D−1. Chỉ chọn một bản tin phát đúng D−1, mới nhất không muộn hơn lúc chốt. Không ghép hai bản tin để đủ hai đỉnh, không lấy dự báo cũ D−2. Parquet nguồn đã chọn sẵn snapshot, nếu không còn bản phù hợp thì ghi thiếu. Giờ phát là giả định về giờ khả dụng.
4. Gộp dòng trùng hoàn toàn và ghi số lượng. Cùng trạm, loại, thời điểm, phiên bản mà mực nước mâu thuẫn hoặc cùng giờ phát có nguồn không nhất quán thì cách ly khóa và giữ chi tiết. Với thực đo yêu cầu bản tin công bố sau ngày D, lưu lúc công bố nhãn. Không thay thực đo bằng dự báo.
5. Chỉ giữ khóa có đúng hai đỉnh khác giờ ở mỗi phía, đủ thông tin. Đỉnh cao bằng nhau vẫn hợp lệ, chọn mốc sớm hơn để truy vết. Hai phía chọn cực đại riêng theo ngày, không khẳng định cùng một đỉnh vật lý. Giữ cả giá trị thứ hai của dự báo. Ghép theo (station_id, target_date) một–một. Không dùng giờ đỉnh thực đo làm khóa ghép.
6. Mỗi khóa có một trạng thái chính theo thứ tự ưu tiên xung đột → dữ liệu không hợp lệ → thiếu dự báo đúng hạn → thiếu quan trắc → số đỉnh không phù hợp → giữ. Ghi cả các nguyên nhân phụ và số đỉnh hai phía. Không tự ý bỏ ngày hợp lệ của trạm còn lại.

## Bàn giao và kiểm tra

- Module `src/tide_clean.py`. Kết quả trong `clean/` của lần chạy.
- `daily_pairs.parquet` gồm khóa, decision_at, giờ phát và nguồn hai phía, hai độ cao đỉnh dự báo, thời điểm hai đỉnh, observed_peak_m, observed_peak_at và thời điểm nhãn khả dụng. Giữ khóa và thời gian để đối chiếu.
- `key_audit.csv` có 182 khóa, trạng thái chính và lý do. `quality.json` có tệp, hash, số dòng ban đầu, số trùng, thiếu, giữ và loại theo trạm/tháng.
- Kiểm kê trước làm sạch cho 179 khóa ghép được, 171 đúng ngày phát và 150 có đủ hai đỉnh mỗi phía. Các kiểm tra chặt hơn có thể làm số cuối thấp hơn. Tổng giữ và loại phải bằng 182. Nếu sai, dừng trước khi fit.

**Giới hạn** — Ngày có một đỉnh thật cũng có thể bị loại. Chưa có quy tắc xác minh ngày một đỉnh, giữ chúng trong audit để nghiên cứu sau. Không xem tập đã lọc là đại diện mọi ngày.

**Căn cứ** — [Cách chuẩn hóa dự báo](../../../didung-flood-ml/src/hcm_old_3h_evidence.py), [cách đọc quan trắc](../../../didung-flood-ml/src/hcm_old_pilot_gauges.py), [pandas đọc Parquet](https://pandas.pydata.org/docs/reference/api/pandas.read_parquet.html), [pandas kiểm tra quan hệ ghép](https://pandas.pydata.org/docs/reference/api/pandas.merge.html).

[Tổng quan](../2026-12-13-didung-canh-bao-mua-trieu-theo-diem.md) · [EDA và kiểm tra độ đại diện →](02-eda.md)
