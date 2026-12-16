# V5.7–V5.8 · Nhãn PU và biểu diễn tự giám sát

Phạm vi pipeline đã chốt: nghiên cứu offline, ưu tiên Nam Bộ và mạng TP.HCM cũ V5.5. Giữ nguyên baseline, dữ liệu gốc, DB, API và UI. Ghi riêng `v57`, `v58`, nguồn và môi trường Chronos trong `didung-flood-ml/reports/flood-watch-v5/`. Quay lui bằng cách ngừng dùng đầu ra mới.

## V5.7

- Giữ khóa `segment × [start, start+3h)` ICT. Lưu độ gần tâm tuyến tính `2 min(d1,d2)/180` và bậc hai `4 d1 d2/180²` khi có giờ điểm; khoảng bất định không chứng minh quan sát liên tục. Độ phủ thời gian và chiều dài phải có chứng cứ; tách độ tin cậy nguồn, vị trí, nhãn, không biến chúng thành xác suất.
- Groundsource v2: lọc điểm đại diện trong ranh GADM 4.1 Việt Nam, Nam Bộ 19 tỉnh/thành, TP.HCM cũ. Rà thêm giao đa giác với đoạn dương cùng ngày. Chỉ bằng chứng vùng–ngày, không tạo nhãn đoạn hay đếm thêm ca trùng.
- Positive giữ một dòng mỗi khóa xác nhận ngập. Unlabeled là lưới tách bảng trừ khóa dương. Weak lưu riêng nguồn phụ, quan sát thiếu độ phủ, vị trí chưa chắc và lý do loại. `0` đòi hỏi khô trọn 180 phút trên toàn đoạn. Tách nhóm đợt theo thời gian.

## V5.8

- Hai lượt tiến thời gian: học trước 01/10 và 01/11/2025, đánh giá tháng kế tiếp. Chuẩn hóa, bù thiếu, PCA, cụm và encoder chỉ fit trên phần học. Không dùng nhãn, bằng chứng hoặc thông tin sau chốt. Mạng đường cố định, tách nhóm đường đánh giá tái tạo. Không đưa trạm chưa xác minh vào vector đường.
- Weather, Spatial, Hydro & Time mỗi nhóm 4 chiều. So PCA, Autoencoder và Denoising Autoencoder bằng sai số tái tạo cùng thang đo, lưu hệ số, embedding, lịch sử và manifest. Tách Chronos đóng băng cho chuỗi IFS và khảo sát triều tại trạm. AlphaEarth 2024: trung bình pixel 10 m trong đệm 20 m, kiểm tra chiều trục, độ phủ, PCA và đối chiếu địa hình.
- Rủi ro: báo chí thiên lệch, ngày không có giờ, OSM hồi cứu, thời điểm phát hành nguồn vệ tinh, giả định độ trễ IFS, thiếu triều. Câu hỏi mở: tỷ lệ ngập thực, nhãn âm độc lập và khả năng cải thiện xếp hạng. Chưa huấn luyện phân loại PU, hiệu chỉnh hay phục vụ xác suất (V5.9–V6.0).
