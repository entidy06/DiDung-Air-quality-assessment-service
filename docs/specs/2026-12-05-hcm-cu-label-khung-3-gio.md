# Dữ liệu và nhãn ngập theo khung 3 giờ tại TP.HCM trước sáp nhập

**Trạng thái** — Đã duyệt triển khai tiền xử lý ngoại tuyến.

## Bối cảnh và mục tiêu

DiDung hiện lưu nhãn theo ô–ngày và dự báo mưa theo vùng–ngày. Một đoạn đường có thể ngập lúc triều lên rồi khô trong cùng ngày. Chia ngày thành tám khung 3 giờ giúp mô tả diễn biến đó và đối chiếu ngập với lượng mưa trong khung tương ứng.

Thực hiện ngoại tuyến trên lưới MODIS 250 m danh nghĩa, trong địa giới TP.HCM trước sáp nhập, từ 01/09 đến hết 30/11/2025. Kỳ này có 91 ngày, 16 vùng IFS và 41.222 ô trong bảng tra cứu. Bảng ô–ngày có 3.751.202 dòng. Nếu lưu toàn bộ ô–khung theo dạng dày, số dòng sẽ lên 30.009.616. Giảm số dòng lưu trữ bằng cách lưu thời tiết một lần theo vùng–khung, triều theo trạm–khung, đặc trưng tĩnh một lần theo ô và nhãn theo các ô–khung có bằng chứng. Ghép thành bảng ô–khung theo phạm vi của lần chạy.

Ngoài phạm vi gồm huấn luyện mô hình, lấy dữ liệu từ hệ thống cần quyền truy cập, thêm nguồn tự động, giao diện, API, Supabase và dự báo độ sâu ngập. Tái sử dụng dữ liệu và quy tắc giờ khả dụng của [spec xếp hạng](2026-12-05-hcm-cu-xep-hang-o-ngap.md).

## Khung thời gian và bảng đầu ra

Mỗi ngày địa phương `Asia/Ho_Chi_Minh` có các khung **00–03, 03–06, 06–09, 09–12, 12–15, 15–18, 18–21 và 21–24**. Mỗi khung bao gồm giờ bắt đầu và loại giờ kết thúc. Ví dụ, quan sát đúng 18:00 thuộc khung 18–21. Khung 21–24 kết thúc lúc 00:00 ngày sau. `slot_id` nhận giá trị từ 0 đến 7. Cửa sổ toàn kỳ kết thúc lúc 00:00 ngày 01/12/2025.

| Bảng | Khóa | Nội dung |
| --- | --- | --- |
| `time_slots_3h.parquet` | `local_date, slot_id` | 728 dòng chứa giờ bắt đầu và kết thúc theo giờ địa phương và UTC. |
| `forecast_zone_3h.parquet` | `weather_zone_id, local_date, slot_id` | 11.648 dòng. Tổng mưa, mưa lớn nhất trong một giờ, số giờ có mưa trong khung, số giờ hợp lệ, mã lượt dự báo và giờ khả dụng. Thiếu số liệu giữ giá trị trống và cờ chất lượng. |
| `tide_station_3h.parquet` | `station_id, local_date, slot_id` | 1.456 dòng. Lưu giờ và mực nước của các đỉnh và chân triều có trong bản tin, kèm giờ phát hành. Khung thiếu mốc triều vẫn có khóa và giá trị trống. |
| `weather_history_3h.parquet` | `dataset, weather_zone_id, local_date, slot_id` | Tổng hợp các trường theo giờ của từng sản phẩm lịch sử. Mưa cộng theo khoảng tích lũy. Với nhiệt độ, độ ẩm và các trường tức thời, ghi rõ phép tổng hợp và số mẫu hợp lệ. |
| `cell_labels_3h.parquet` | `cell_id, local_date, slot_id` | Các ô–khung có bằng chứng gán được vào khung, kèm trạng thái quan sát, `target` có thể trống, khóa nguồn và mã đợt. |

Đọc `weather_zone_id` và đặc trưng tĩnh từ bảng theo `cell_id`. Tập tĩnh hiện có 41.222 dòng. Giữ `label_reviews.csv` làm bảng rà soát ở định dạng hiện tại và dùng bảng ô–khung làm đầu ra dẫn xuất. Giữ hạt gốc của IRD và MODIS theo thời gian mà nguồn cung cấp. Sản phẩm MODIS hiện dùng các cửa sổ theo ngày UTC, vì vậy dùng làm bằng chứng bổ trợ tại cửa sổ gốc. [NASA MODIS MCDWD_L3](https://ladsweb.modaps.eosdis.nasa.gov/missions-and-measurements/products/MCDWD_L3)

Các bảng khóa ghép với nhau theo ngày địa phương và `slot_id`. Bảng ô–khung dùng trực tiếp cho tập train hoặc đánh giá được tạo theo khóa cần dùng. Khi cần xem đủ tám khung của một ô–ngày, ghép hàng đó với lịch khung và để trống nhãn của các khung chưa có bằng chứng. Bốn bảng lịch, mưa dự báo, triều và ô tĩnh có tổng 55.054 dòng trước các bảng bằng chứng và thời tiết lịch sử.

Lệnh dựng bảng là `.venv/bin/python src/build_hcm_old_3h.py` khi chạy từ `didung-flood-ml`. Thư mục đầu ra mặc định là `data/processed/hcm_old_3h_v1/`. Bản gán nhãn đã rà nằm ở `data/annotations/cell_label_reviews_3h.parquet`, ngoài các thư mục được dựng lại bởi pipeline ngày. Dùng `--labels` để chỉ định bản rà khác và `--output` để xuất một phiên bản riêng khi nguồn thay đổi.

## Tổng hợp mưa và triều

- **Mưa dự báo.** Dùng lượt IFS khả dụng tại 00:00 giờ TP.HCM cho cả tám khung. Giữ thời điểm khởi tạo và khả dụng để kiểm tra. Open-Meteo ghi lượng mưa tích lũy của giờ trước, nên tổng mưa khung 00–03 dùng các giá trị kết thúc lúc 01:00, 02:00 và 03:00. Áp dụng cùng quy tắc cho runoff khi nguồn xác nhận đó là lượng tích lũy theo giờ. Dữ liệu hiện tại có đủ ba giờ mưa hợp lệ trong cả 11.648 vùng–khung theo quy tắc lượt khả dụng đang dùng. [Open-Meteo ECMWF](https://open-meteo.com/en/docs/ecmwf-api)
- **Triều dự báo.** Đọc từng cặp giờ–mực nước đỉnh, chân triều từ bản tin phát hành đủ sớm. Bảng ngày hiện chỉ lưu đỉnh cao nhất. Dùng bản tin gốc để đưa từng mốc vào khung tương ứng. Giá trị 24:00 là mốc 00:00 của ngày kế tiếp và vẫn phải qua điều kiện giờ khả dụng của ngày đích. Đặt tên biến theo ý nghĩa mốc được dự báo. Nếu một khung thiếu mốc, giữ `null`. Các bản tin đỉnh, chân triều chưa cung cấp chuỗi mực nước liên tục cho mỗi khung. [Bản tin thủy triều 24/10/2025](https://www.phongchonglutbaotphcm.gov.vn/phocadownload/2025/10-2025/HCMC_TVHN_20251024.pdf)
- **Thời tiết lịch sử.** Giữ riêng phục vụ đối chiếu. Lấy trung bình của nhiệt độ, độ ẩm và độ ẩm đất, giá trị nhỏ nhất của áp suất và lớn nhất của tốc độ gió trên ba mẫu tức thời tại giờ bắt đầu khung và hai giờ tiếp theo. Ghi số mẫu hợp lệ cho từng biến và để trống thống kê nếu thiếu mẫu. Tập đầu vào dự báo chỉ sử dụng dữ liệu khả dụng trước hoặc đúng thời điểm ra dự báo.

## Nhãn và bằng chứng

Mục tiêu dự báo là có ghi nhận ngập ở đoạn đường hoặc vị trí thuộc ô trong khung 3 giờ. Lưu vùng nhìn thấy của nguồn, thời gian quan sát và độ chính xác của vị trí. Dùng `event_group_id` để giữ cùng một đợt trong một tập khi chia dữ liệu, cùng với việc tách theo thời gian. Nếu thiếu mã nhóm, dùng `event_id`.

| Bằng chứng | Cách ghi ở cấp ô–khung |
| --- | --- |
| Điểm hoặc đoạn đã xác nhận ngập, có thời gian đủ rõ | `target=1` ở khung chứa mốc ngập. Với nhiều khung, bằng chứng phải ghi nhận ngập ở từng khung hoặc mô tả một khoảng ngập liên tục trên đúng phạm vi. |
| Khô và đủ độ phủ thời gian, phạm vi | `target=0` khi nguồn đủ chứng minh đoạn đường hoặc vị trí được chọn khô trong khung. Giữ số lần quan sát, phần được quan sát và khoảng mất ảnh để rà độ phủ. |
| Ảnh khô tại một thời điểm, giờ gần đúng sát ranh hoặc nguồn chỉ nêu buổi | Lưu trạng thái quan sát. `target` để trống khi không xác định được cả khung hoặc cả khoảng giờ có thể nằm ở hai khung. Giữ các khóa nguồn ở bảng rà nếu chưa gán được vào khung. |
| Cảnh báo, mâu thuẫn hoặc thiếu quan sát | `target` để trống. Đọc trạng thái kiểm chứng cùng với giá trị nhãn gốc. |

Các mốc báo chí lưu trong `observed_start_local` và `observed_end_local` là giới hạn hoặc thời điểm quan sát theo giải thích tại `observed_time_note`. Từng mốc chỉ được coi là giờ bắt đầu hoặc kết thúc ngập khi nguồn có căn cứ cho trạng thái chuyển tiếp đó. Khi có chuỗi ảnh, thời điểm bắt đầu nằm giữa ảnh khô cuối và ảnh ngập đầu. Thời điểm hết ngập nằm giữa ảnh ngập cuối và ảnh khô tiếp theo. Nước bắt đầu rút vẫn là bằng chứng nước đang hiện diện.

Các hồ sơ mới cho thấy ba trường hợp cần xử lý. Hai ô đoạn Mã Lò ngày 11/09 có ghi nhận ngập khoảng 19:30 trong khung 18–21. Năm ô trên đoạn Bình Quới ngày 24/10 có nguồn nêu ngập khoảng 04:00 và bắt đầu rút khoảng 07:30 ở cấp đoạn. Trước khi tạo nhãn ở cả hai khung cho từng ô, cần kiểm tra nguồn có mô tả ngập liên tục tại phần đoạn trong ô hay chỉ mô tả diễn biến chung. Đường 15B chiều 19/11 chỉ có ghi nhận khô tại lúc khảo sát và chưa đủ để gán nhãn âm cho khung. [Tuổi Trẻ ngày 11/09](https://tuoitre.vn/tp-hcm-mua-hon-160mm-ngay-gio-tan-tam-cay-xanh-nga-do-20250911185632734.htm) · [Znews ngày 24/10](https://znews.vn/trieu-cuong-len-cao-sang-som-nguoi-dan-tphcm-loi-nuoc-di-lam-post1596491.html) · [Thanh Niên ngày 19/11](https://thanhnien.vn/trieu-cuong-dat-dinh-o-tphcm-mot-so-tuyen-duong-o-khu-nam-lai-ngap-185251119185320274.htm)

## Tác động và kiểm tra bàn giao

- Đặt các bảng Parquet theo khung cùng manifest và báo cáo chất lượng trong thư mục tạo dữ liệu riêng có phiên bản. Đọc các bảng ngày hiện tại và dữ liệu gốc làm đầu vào. Quay lại phiên bản ngày bằng cấu hình đầu vào của tác vụ, với các bảng ngày vẫn có sẵn.
- Kiểm tra mỗi ngày có tám khung và mỗi bảng có khóa duy nhất. Đối chiếu tổng mưa tám khung với tổng mưa ngày cho vùng–ngày đủ dữ liệu. Xác minh mốc 18:00, 24:00 và ngày cuối kỳ.
- Báo cáo số khung có mưa, có mốc triều, có nhãn dương, có nhãn âm, có quan sát một phần và có giờ chưa xác định. Đếm theo đợt bên cạnh số ô–khung để thấy sự lặp lại giữa các ô trên cùng một đoạn.
- Các trường hợp cần kiểm tra gồm dữ liệu triều thiếu, giờ chụp gần ranh khung, vùng quan sát camera nhỏ hơn ô MODIS, thời gian khả dụng của nguồn và nguy cơ đưa thông tin quan sát sau giờ dự báo vào đặc trưng.

## Câu hỏi mở

- Có thể tiếp cận dữ liệu có giờ, vị trí và độ phủ quan sát cho các ngày trong kỳ từ FEDS hoặc đơn vị quản lý camera không?
- Khi có mẫu camera cụ thể, khung cần bao nhiêu ảnh và khoảng gián đoạn tối đa là bao nhiêu để kết luận khô trong cả khung ở đúng đoạn đường?
