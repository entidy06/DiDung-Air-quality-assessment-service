# V5.8.6–V5.9 · Mở rộng Nam Bộ và đánh giá PU offline

Theo lộ trình đã chốt, ưu tiên dữ liệu trước mô hình. Chỉ ghi thư mục phiên bản mới dưới `didung-flood-ml/reports/flood-watch-v5` và báo cáo. Không thay DB, nguồn đồng bộ, ứng dụng, trọng số cũ hay quyết định vận hành. Quay lui bằng cách bỏ chọn đầu ra mới.

## Hoàn thành V5.8 trước

1. V5.8.6: lưu toàn bộ Groundsource Nam Bộ theo ranh trước sáp nhập, kiểm tra bản trùng. Bổ sung Open-Meteo IFS Single Runs tại điểm đại diện từng vùng từng ngày giao kỳ 09–11/2025. Mốc chốt 00:00 ICT, chu kỳ 06 UTC ngày trước, trễ giả định 6 giờ. Đây là mẫu chọn theo sự kiện, không làm nền PU hoặc suy diễn lượng mưa trên mọi đường. Rà lại 202 hồ sơ yếu bằng hình học, nguồn và quy tắc V5.6. Chỉ thêm khóa dương vào bản mới khi có bằng chứng rõ giờ, đúng mặt đường, duy nhất đoạn, cùng vùng; giữ nhóm đợt.
2. V5.8.7: tạo bag đoạn–khung cho đường trùng tên và giao hình học tại TP.HCM, ghi nhóm riêng cho nguồn địa phương đã rà. Loại mơ hồ tầng đường, trùng khóa dương, nhóm không có căn cứ mặt đường. Không gán dương từng instance; phân biệt ứng viên và nhóm xác nhận, giữ provenance.
3. V5.8.8: kiểm tra thiên lệch theo vùng, đường, thời gian; cận dưới thực nghiệm nếu mọi ca đúng, mức ghi nhận hàm ý theo sáu giả định π; không ước lượng điểm khi thiếu điều kiện nhận dạng. Kiểm tra khóa, thời gian, SHA, khả năng ghép vector. Ghi quyết định trước V5.9.

## V5.9 có điều kiện

Chỉ thí nghiệm xếp hạng nếu đủ khóa, nhóm đợt tách thời gian và dữ liệu hữu hạn. Tập P gồm ca kiểm chứng. Lấy nền từ toàn bộ lưới đoạn–khung trước mốc chia, gồm cả P. Không coi thiếu tin là khô; không đưa bag chưa xác minh, giờ quan sát hoặc trạm ước đoán vào feature. So logistic PU với nnPU tanh 4/8/8–4, dropout 0/20%, L2, dừng sớm, nhiều seed, ablation và độ nhạy π. Đánh giá theo đợt, đường chưa thấy, Recall@1/5/10%, MRR và tỷ lệ đứng trước. So V5.0/V5.3 ở tháng 11 vì đã dùng tháng 10 để học. Không chọn theo tháng đánh giá. Không hiệu chỉnh hoặc công bố xác suất. Nếu thiếu điều kiện, dừng và báo nguyên nhân.

Rủi ro và câu hỏi mở: nguồn báo thiên lệch, thiếu Negative đại diện và xác suất ghi nhận, trùng tin giữa nguồn, OSM tĩnh hồi cứu, tháng 11 đã xem. Cần dữ liệu độc lập để biết mức cảnh báo sai và π thực tế.
