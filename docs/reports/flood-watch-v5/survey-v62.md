# FloodNet V6.2 · Chuẩn bị khảo sát 04–31/01/2027

**Chưa có quan sát mới.** Ngày 16/12/2026, cả 448 lượt đều `pending`, chưa ghép dự báo hoặc nhãn tháng 1. [Giao thức](../../specs/2026-12-16-flood-v62.md) · [Lịch gốc](sample-v60.csv) · [Mã nguồn](../../../didung-flood-ml/src/flood_survey_v62.py).

## Thực hiện từ thư mục gốc

1. Chạy `npm run flood:survey`. Cần môi trường `.venv`, `pdftotext` và kho nghiên cứu cục bộ đã khóa SHA. Mỗi lần xuất một thư mục mới trong `didung-flood-ml/reports/flood-watch-v5/v62/`. Gửi người quan sát `schedule.csv`, `segments.geojson` (WGS84) và bản sao `observations.csv`. Giữ `audit.csv` và điểm dự báo riêng để tránh ảnh hưởng cách ghi nhận.
2. Lưu dự báo **từng ngày**. Ví dụ từ 19:00 ICT ngày 03/01/2027, chạy `npm run flood:survey -- --forecast 2027-01-04`. Cần thêm runtime V5.8. Nếu IFS chưa có, thử lại trước 00:00. Lệnh chạy một lần, không tự đặt lịch. Nếu muộn, vẫn có thể lưu trước 21:00 ngày đích cho các khung chưa bắt đầu. Phiên đầu tiên ở `v62/forecasts/<ngày>/` được giữ nguyên khi chạy lại. `flood:predict` riêng lẻ không thay thế phiên này.
3. Điền bản sao CSV, giữ `visit` và `segment`. Mỗi bằng chứng hoặc khoảng liên tục một dòng; có thể lặp khóa. Đặt tệp gốc cạnh CSV hoặc trong thư mục con. Mỗi lần nhập dùng bản CSV **tích lũy**, ví dụ `npm run flood:survey -- --observations /duong/dan/observations.csv`. Lệnh sao lưu CSV thành `review.csv`, kiểm SHA-256 tệp gốc tại chỗ, không sao chép video. Giữ nguyên thư mục bằng chứng để tái lập.

| Trường | Cách ghi |
|---|---|
| `kind` | `flood` hoặc `dry`. Mất quan sát: sau khi hết khung ghi `missed` và lý do trong `note`, để trống trường thời gian, độ phủ và tệp. |
| `start_ict`, `end_ict`, `basis` | ISO 8601 có `+07:00`. `point` chỉ nhập đầu. `continuous` cần cả hai mốc, chỉ khi chứng minh liên tục. Chia tại mỗi gián đoạn và biên khung. Không dùng khoảng bất định thời gian làm thời lượng. |
| `extent`, `verified`, `reviewer` | `full` toàn đoạn hoặc `partial` một phần. Chỉ ghi `1` sau khi người rà đối chiếu vị trí, tầng đường, giờ, độ phủ và nội dung; `0` chưa xác minh. Ghi mã người rà. |
| `file`, `sha256`, `note` | Đường dẫn tương đối tới bản gốc, 64 ký tự hex thường từ `sha256sum`, ghi mốc nhận dạng, cách kiểm và lý do mất quan sát nếu có. Băm tệp không xác thực nội dung. |

`audit.csv` giữ đủ 448 lượt. `temporal_coverage` là tỷ lệ thời gian có quan sát đã xác minh dù chỉ một phần đoạn. `full_dry_coverage` chỉ tính hợp các khoảng khô toàn đoạn. `dry_gaps_ict` ghi phần thời gian chưa có bằng chứng khô toàn đoạn, không có nghĩa là ngập. `target=1` khi xác nhận có ngập; `0` cần đủ 180 phút khô toàn đoạn sau khi hết khung. Mâu thuẫn, thiếu quan sát hoặc chỉ có ảnh khô để trống. `unreported` là đã hết khung nhưng chưa có phiếu. Mỗi lần chạy kiểm tra lại nguồn và xuất `manifest.json`.

## Kết quả chuẩn bị ngày 16/12/2026

- 383 đoạn, 14 vùng IFS × 8 khung × 4 tuần, 9–22 lượt/ngày. 82 lượt dài trên 1 km, dài nhất 10,95 km; 7 lượt đồng thời lúc 18–21h ngày 14/01. 38 lượt có cấu trúc hỗn hợp, 17 lượt cầu. Tổng nghịch đảo xác suất chọn 5.752.544 đoạn–khung. Trọng số thiết kế không khắc phục được mất quan sát có chọn lọc.
- [Trend V6.1](validation-v61.md) chạy ngày 16/12, khớp 17 ca chuẩn và SHA-256 bốn tệp dữ liệu của phiên 00:33. Lưu xong 01:23:14 ICT, 179.767/205.448 điểm kịp 7 khung từ 03:00. `ready_ict` theo đồng hồ máy sau khi ghi đầu ra mô hình; `before_midnight=false`. Loại 00–03h. Đây là lượt vận hành tháng 12, ngoài mẫu tháng 1. Không có chứng thực thời gian bên ngoài.
- `replay.csv` đối chiếu [P10, D02 và D03](evidence-v61.csv) cùng đoạn Phạm Hữu Lầu: ảnh ngập 26/10 đủ ghi `1`; hai mốc khô 16:00 và 17:08:26 ngày 25/11 không chứng minh thời lượng, giữ `weak_dry`. Chạy với lịch trống và nhập lại phiếu trống khớp SHA-256 cả 6 tệp chung.
- `station-slots.csv` gồm 2.464 dòng cho Phú An và Nhà Bè, 153 ngày tháng 7–11 và riêng 16/12. [Kho V6.1](bulletins-v61.csv) và [bản tin phát 15/12](https://www.phongchonglutbaotphcm.gov.vn/phocadownload/2026/12-2026/HCMC_TVHN_20261215.pdf): 149 bản qua kiểm tra, 1.155/1.192 cặp đủ giờ và mực nước, 5 ngày không có bản đạt chuẩn. Ô trống không phải mực nước 0. Chưa có liên kết trạm–đường đã xác minh hay nhật ký van đủ chuỗi.

Chưa có nhãn đại diện và căn cứ xác định tỷ lệ ngập nền. Giữ `probability=null`, `cause=null`. Không sử dụng lịch khảo sát làm dữ liệu huấn luyện.

Nguồn kỹ thuật: [Open-Meteo Single Runs](https://open-meteo.com/en/docs/single-runs-api), [Python CSV](https://docs.python.org/3.12/library/csv.html), [thời gian](https://docs.python.org/3.12/library/datetime.html), [SHA-256](https://docs.python.org/3.12/library/hashlib.html), [khóa tệp](https://docs.python.org/3.12/library/fcntl.html), [pandas](https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.merge.html), [GeoPandas](https://geopandas.org/en/stable/docs/reference/api/geopandas.GeoDataFrame.to_json.html), [npm run](https://docs.npmjs.com/cli/v11/commands/npm-run/).
