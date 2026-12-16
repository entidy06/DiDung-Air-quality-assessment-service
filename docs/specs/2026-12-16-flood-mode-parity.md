# Đồng bộ bản đồ ngập demo và live với local V7

## Mục tiêu và phạm vi

Trên `/app`, ba chế độ dùng chung [tìm kiếm](2026-12-16-location-search.html), [cụm và chi tiết](2026-12-16-flood-areas.html) đã duyệt: mở lớp ngập, chọn địa danh hoặc GPS, hai khung 3 giờ, lọc ≤10 km và ≥30% trước làm tròn. Giữ nhãn “Minh họa · Nguy cơ giả lập” cùng mốc minh họa của demo. Không chỉnh trang giới thiệu, `off`, phát lại, luồng AQI, trọng số, phiên đã khóa, DB hay lịch.

## Thiết kế

- `local` vẫn chỉ development. `live` cho phép duy nhất truy vấn V7 `ranking=1&model=trend&nearby=1&window=current|next` và `locationId` tùy chọn, sau đăng nhập. Không mở API xếp hạng nghiên cứu khác. Giữ API V4.1 không có `ranking` cho client cũ. Máy chủ live cần đọc cùng các tệp V7 và khóa V6.2 như local, kiểm hash, ngày, giờ chốt và đủ 25.681 đoạn. Chưa có phiên hợp lệ thì báo thiếu dự báo; không thay bằng dữ liệu giả hay điểm V4.1.
- `demo` dùng mẫu cố định riêng trên thiết bị, tọa độ lấy từ đoạn V7, mức minh họa khác nhau giữa hai khung, không hiển thị nguyên nhân giả làm ghi nhận lịch sử. Dùng danh mục khu vực chung; không gọi API ngập hoặc yêu cầu tệp nghiên cứu. Không có điểm mẫu gần tâm thì báo thiếu dữ liệu minh họa. Không gửi tọa độ GPS tới API ngập.
- Chọn chế độ qua `NEXT_PUBLIC_FLOOD_MODE` trước khi build. Không tự chuyển `.env.local`, sao chép tệp nghiên cứu vào Git hay triển khai Cloud. Không mở dịch vụ mới.

## Tác động, rủi ro và hoàn tác

Máy chủ thiếu kho phiên hoặc không được cập nhật hằng ngày không có dự báo live mới. Phân biệt thiếu dữ liệu, không có đoạn đạt ngưỡng và giả lập. Chỉ số Trend chưa hiệu chỉnh. Hoàn tác bằng cấu hình `off` và build lại; API V4.1 và phiên cũ còn nguyên.

## Kiểm tra và câu hỏi mở

Kiểm TypeScript, lint, build; kiểm chế độ với Chromium và Supabase giả lập khi được duyệt. Máy chủ triển khai có gắn kho phiên tự cập nhật hay không? Việc cấp kho cho máy khác nằm ngoài thay đổi này.
