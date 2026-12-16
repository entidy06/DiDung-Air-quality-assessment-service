# 04 · Quy tắc kết hợp tại từng điểm

[Tổng quan](../2026-12-13-flood-watch-v4.md) · Đã duyệt

**Đơn vị quyết định** — Một điểm hoặc đoạn đã định danh, một thời điểm chốt T và một khung đích ba giờ. Tính hai khung độc lập. Mỗi kết luận ghi bằng chứng, giờ và phiên quy tắc.

## Bước 1 · Xác định từng tín hiệu trong khung ba giờ

| Trạng thái | Mưa | Triều |
|---|---|---|
| Có | Điểm nhạy mưa, vùng xác minh, tổng đủ ba giờ ≥ P90 | Điểm nhạy triều, liên hệ trạm xác minh, có đỉnh trong khung ≥ BĐ I |
| Chưa đạt | Đủ căn cứ nhưng tổng < P90 | Có đỉnh hợp lệ và tất cả dưới BĐ I, hoặc bảng đầy đủ không ghi đỉnh trong khung. Giữ riêng hai lý do |
| Chưa biết | Thiếu vùng, độ nhạy, phiên, số giờ hoặc lịch sử tính ngưỡng | Thiếu độ nhạy, liên hệ, bản tin, mốc khi có đỉnh hoặc dữ liệu lỗi |

Điểm chưa xác minh vị trí chỉ có hồ sơ chờ rà. Thông tin vùng hoặc trạm có nguồn hợp lệ vẫn được đọc riêng. Không biến một nhóm chưa có chứng cứ thành nhóm được xác nhận ít nguy cơ.

Nếu có nhiều trạm đại diện đã xác minh, xét riêng từng trạm. Chỉ cần một trạm đạt mốc để bật tín hiệu và nêu tên trạm đó. Khi tất cả trạm đại diện đều đủ dữ liệu và chưa đạt thì ghi “Chưa đạt”. Các trường hợp còn lại là “Chưa biết”. Nêu riêng trạm thiếu dữ liệu, kể cả khi trạm khác đã đạt mốc. Trạm chỉ dùng làm bối cảnh không tham gia phép gộp.

## Bước 2 · Kết hợp hai tín hiệu

| Mưa ↓ / Triều → | Có | Chưa đạt | Chưa biết |
|---|---|---|---|
| Có | Theo dõi mưa và triều | Theo dõi mưa | Theo dõi mưa + lý do thiếu triều |
| Chưa đạt | Theo dõi triều | Chưa ghi nhận tín hiệu theo tiêu chí đang dùng | Chưa đủ căn cứ + giữ số liệu mưa |
| Chưa biết | Theo dõi triều + lý do thiếu mưa | Chưa đủ căn cứ + giữ số liệu triều | Chưa đủ căn cứ + lý do từng nguồn |

Bất kỳ tín hiệu đủ điều kiện nào cũng hữu ích. Chỉ ghi **cả hai** khi cùng điểm, cùng thời điểm chốt và cùng khung. Ba giờ là độ phân giải của dữ liệu, chưa đủ để xác nhận mưa đúng phút triều đạt đỉnh. Không cộng điểm, không quy đổi sang xác suất, cấp ngập hoặc nhận định an toàn.

## Bước 3 · Ưu tiên thông tin chính thức

Đặt cảnh báo đã đối chiếu theo [03](03-tide.md) lên trước phần nhận định thử nghiệm. Ghi rõ cơ quan, phạm vi, khoảng hiệu lực, liên kết và khung liên quan. Khi nguồn chính thức và quy tắc khác nhau, giữ cả hai kèm nhãn riêng. Tránh câu phủ định gây hiểu lầm bằng cách ghi “Quy tắc thử nghiệm chưa phát hiện thêm tín hiệu” nếu cả hai chưa đạt. Không có bản tin đối chiếu thì bỏ dải cảnh báo và ghi tình trạng nguồn trong phần căn cứ.

## Ví dụ minh họa · Số liệu giả lập

| Điều kiện chốt lúc 15:00 | Kết quả | Lý do |
|---|---|---|
| R3 giả định đã xác minh vùng mưa, 15–18h có 18 mm, P90 = 14 mm. Nhà Bè 1,56 m lúc 17:10, chưa xác minh liên hệ | Theo dõi mưa | Giữ BĐ II ở phần trạm, chưa gán cho R3 |
| R3, 18–21h có 3 mm, cùng P90. Không ghi đỉnh trong khung, vẫn thiếu liên hệ | Chưa đủ căn cứ | Mưa dưới ngưỡng, chưa thể đánh giá triều tại điểm |
| Điểm giả lập A có đủ liên hệ, mưa 18 mm ≥ 14 mm và đỉnh BĐ II lúc 17:10 | Theo dõi mưa và triều trong 15–18h | Hai tín hiệu cùng khung |
| A có mưa vượt ngưỡng ở 15–18h, đỉnh đúng 18:00, khung sau mưa dưới ngưỡng | Theo dõi mưa rồi theo dõi triều | Đỉnh thuộc 18–21h |
| A thiếu một giờ mưa, đỉnh hợp lệ BĐ I | Theo dõi triều, thiếu mưa | Không bỏ tín hiệu hợp lệ |

**Nghiệm thu** — Từ kết quả phải truy ra hai trạng thái, từng điều kiện đã qua hoặc thiếu và bằng chứng. Không có trạng thái “đang ngập”, “đường khô” hoặc chỉ dẫn di chuyển do quy tắc tự tạo.

## V4.1 · Quyết định ngày mai và dữ liệu bản đồ

Ma trận trên áp dụng riêng cho từng khung ba giờ. Khi chọn **Ngày mai**, gom mưa theo [02](02-rain.md), xét triều theo [03](03-tide.md) và áp lại ma trận ở cấp ngày. Chỉ xét trạm đã liên kết và điểm nhạy triều. Tách bốn trường hợp sau.

| Cực đại bản tin | Ridge V2 | Cờ triều ngày tại điểm đủ điều kiện |
|---|---|---|
| Chạm BĐ I trở lên | Bất kỳ hoặc thiếu | Có, lý do bản tin. Nếu V2 thấp hơn thì hiện chênh lệch, không xóa tín hiệu gốc |
| Dưới BĐ I | Chạm mốc I trở lên | Có, lý do **chỉ mô hình**, hiển thị nét đứt hoặc ghim rỗng và nhãn thử nghiệm. Không gán cấp chính thức |
| Dưới BĐ I | Dưới I hoặc V2 không áp dụng | Chưa đạt theo nguồn hợp lệ. Nêu tình trạng V2 |
| Bản tin thiếu hoặc không đủ bao phủ ngày | Không suy luận trên dữ liệu lỗi | Chưa biết, trừ khi có đỉnh gốc hợp lệ đã vượt mốc thì giữ tín hiệu và ghi thiếu |

Chênh vài mm có thể đổi phía quanh BĐ I. Đếm riêng trường hợp chỉ V2 và đánh giá trước khi bật ngoài bản thử. Không cộng trọng số gấp đôi vì hai giá trị cùng xuất phát từ một bản tin. Khi mưa và triều cùng bật trong ngày, ghi “Mưa và triều trong ngày”, nêu riêng giờ mưa và giờ đỉnh gốc. Không kết luận trùng giờ. Đổi sang khung 3 giờ phải tính theo nhánh gốc có giờ.

**Đầu ra** — Trạng thái `rain`, `tide`, `both` được vẽ khi đã định vị. `below` và `unknown` chỉ đóng góp vào thông tin độ phủ. Trả riêng nguồn `official_peak`, `ridge_only` hoặc `none` cho lý do triều tại điểm. Cảnh báo chính thức đúng điểm có thể tạo mục `advisory` độc lập nếu chưa có cờ, dùng đúng phạm vi và giờ hiệu lực, không đếm hai lần. Cảnh báo cấp vùng chỉ hiện trong dải thông tin. Tên đường và hình học lấy từ cùng phiên danh mục, không sinh từ giá trị mm hoặc mét.
