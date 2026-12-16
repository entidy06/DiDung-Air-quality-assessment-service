# V5.5–V5.6 · Dữ liệu nghiên cứu đoạn đường

Mục tiêu theo yêu cầu V5.5–5.6: mở rộng đặc trưng và bằng chứng cho cùng đơn vị `segment × [start, start + 3h)` giờ Việt Nam. Chỉ xử lý offline từ nguồn hiện có và rà thủ công báo/ảnh công khai. Không đổi schema, kiến trúc, nguồn đồng bộ ứng dụng, UI, trọng số, nhãn gốc hay ngưỡng cảnh báo. Không học V5.7.

## V5.5

- Giữ ID, lưới và SHA V5.3. Địa hình theo chiều dài trong từng ô cùng vùng IFS; cực tiểu lấy min các ô chạm có chiều dài dương. Đối soát hai biến cũ. Tách dấu hiệu OSM cầu, hầm, lớp, giao dưới cầu và đoạn hỗn hợp. DEM không đo mặt cầu. OSM 2026 áp hồi cứu 2025 là giả định tĩnh.
- Lưu riêng bảng đoạn, vùng–khung và trạm–khung. IFS lượng mưa giờ kết thúc tại mốc ghi. So tổng 3h, max 1h và giờ ≥0,1 mm với V15. Cộng 6/12/24/72 giờ kết thúc lúc bắt đầu khung từ dự báo đã có lúc chốt, không dùng quan trắc tương lai. Phân vị giữa các giá trị bằng nhau, phân phối 3h tối đa 90 ngày trước ngày dự báo trong vùng, tối thiểu 7 ngày đủ. Thiếu để trống. Tách độ trễ giả định 6h khỏi thời gian nhận thật của snapshot Supabase Local.
- Cực đại dự báo trong khung phải phát trước chốt, không quá 24 giờ. Chỉ cho phép gán triều và tương tác cho đường nếu trạm đã xác minh, có nguồn, còn hiệu lực. V5.2 chỉ có ứng viên không gian: giữ hai biến tại đường rỗng, khảo sát tại trạm riêng.

## V5.6

- Nhật ký V15, pilot 500 m, bằng chứng bổ sung có URL, hình học/giới hạn định vị, giờ và căn cứ, nhóm đợt, độ tin cậy, độ sâu và tác nhân theo nguồn nếu có. Không dùng trường sau sự kiện làm đặc trưng. Lưu bản tải và hash ngoài Git.
- Chỉ nhận `1` nếu thấy ngập trên đường xác định trong khung, chỉ một đoạn phù hợp tên, tầng và hình học. Điểm/đường phải được bao trọn (sai số 0,5 m); vùng chỉ dùng mặt tiền đã rà giao duy nhất một đoạn đúng tên. Không suy toàn đoạn ngập. Cùng khóa chỉ tính một lần; giữ nguồn phụ. `0` cần xác nhận liên tục đủ toàn đoạn và cả 180 phút. Còn lại `NULL`, có lý do. Không dùng im lặng, cảnh báo, mưa bằng 0 hoặc ảnh khô tức thời làm nhãn âm.
- So khớp toàn bộ khóa V5.3, tách tháng 11 đã xem, không chia ngẫu nhiên cùng đợt. Kiểm tra khóa, thời gian, độ phủ, SHA, thiếu một lớp thì chặn xác suất. Chưa biết khi nào có camera lịch sử đủ vùng nhìn, dữ liệu vận hành cống và liên kết trạm được xác minh.

Đầu ra phiên bản riêng dưới `didung-flood-ml/reports/flood-watch-v5/`. Quay lui bằng cách ngừng dùng thư mục mới. Rủi ro: nguồn báo chí thiên về đợt nặng, giờ suy từ ngữ cảnh, nhiều điểm cùng đoạn dài, thiếu nhãn âm và thay đổi công trình theo năm.
