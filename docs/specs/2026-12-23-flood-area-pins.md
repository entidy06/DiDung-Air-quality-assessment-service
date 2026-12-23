# Bản đồ ngập theo khu vực · 23/12/2026

## Mục tiêu và giới hạn

Thay cụm đoạn đường của lớp V7 bằng ghim theo danh mục khu vực AQI. Bấm một ghim để xem một ước tính trong 3 giờ, kể cả dưới 30%. Dùng **mức cao nhất trong bán kính 1 km** quanh tọa độ đại diện. Đây là giá trị lớn nhất của các đoạn đường có dự báo, chưa hiệu chỉnh. Không suy ra xác suất cả phường ngập, xác suất ít nhất một điểm ngập hay tình trạng ngập thực tế.

Chỉ sửa ứng dụng Next.js và các ca kiểm tra được duyệt. Không thay đổi Supabase, bảng, quyền, bucket, tệp dự báo, lịch chạy, mô hình, trọng số hoặc quy trình xuất V7. Không thêm thư viện. Lớp AQI, API cũ, chế độ phát lại V4 và trang Tổng quan giữ hành vi hiện tại.

## Thiết kế

- Model: `GET /api/map/flood?areas=1&window=current` hoặc `next`, chỉ sau đăng nhập, Live hoặc Local. Từ chối tham số lặp, thừa hoặc sai. Đọc `locations` đang hoạt động như bản đồ AQI, chỉ dùng tâm hợp lệ. Tải một phiên Trend theo [hợp đồng V7](2026-12-22-flood-v7-storage.md), giữ kiểm tra thời gian, hash, 25.681 đoạn, 14 vùng và công thức V7. Trước khi lọc 30% của luồng cũ, tính Max cho từng tâm. Loại nhanh các đoạn có hộp bao ở xa rồi tính khoảng cách tới điểm gần nhất trên từng cạnh bằng phép chiếu hiện có; tính cả cạnh cắt vòng tròn dù hai đầu ở ngoài. Hai tâm gần nhau có thể cùng nhận một đoạn.
- Trả `{start, decision, items: [{id, name, latitude, longitude, rawEstimate}]}`; `rawEstimate` từ 0 đến 1 hoặc `null` khi không có đoạn trong vòng 1 km. Không gửi hình học, tên đường, nguyên nhân hoặc dữ liệu lịch sử. Thiếu phiên trả `null`; lỗi tải báo riêng. Không công khai dữ liệu, không ghi vào Supabase. API `nearby=1` giữ ngưỡng cũ cho client cũ.
- ViewModel: tự tải khi mở lớp ngập, không cần chọn trước. Giữ hai khung, cập nhật khi chuyển phiên, không dùng dữ liệu khung trước. Demo dùng số minh họa riêng, có nhãn. Tìm khu vực hoặc bấm ghim mở cùng popup, không chuyển trang. GPS tìm tâm danh mục gần nhất trong 10 km ở trình duyệt, báo nếu không có tâm gần, không gửi GPS tới API. Đây là khoảng tìm tâm; bán kính tính Max luôn là 1 km.
- View: giữ chiều cao đã duyệt, Mapbox, hai khung giờ, ô tìm kiếm và nút định vị. Ghim có số liệu màu olive, thiếu số liệu màu nâu, phân biệt bằng nhãn đọc được. Màu biểu thị có dữ liệu, không phân loại an toàn. Popup gồm tên khu vực, “Ước tính ngập cao nhất trong 1 km”, phần trăm tối đa 2 chữ số thập phân, “Trong 3 giờ · Chưa hiệu chỉnh”. Dương dưới 0,01% ghi `<0,01%`, dưới 100% tránh làm tròn thành 100%. Thiếu số liệu ghi “Chưa có dữ liệu trong bán kính 1 km”. Không còn thanh ngưỡng, thang màu, bảng đoạn đường, ghim riêng theo GPS. Khi Mapbox không khả dụng, chọn bằng ô tìm kiếm để đọc cùng thông tin dạng văn bản.

## Tác động, rủi ro và quay lui

Thêm chi phí tính theo số tâm ở máy chủ, giảm dữ liệu về trình duyệt. Không cố định số khu vực. Max nhạy với điểm đơn lẻ, nhiều ghim có thể chồng nhau; giữ tìm kiếm bằng bàn phím, thu phóng và cảnh báo chưa hiệu chỉnh. Không thay `null` bằng 0%. Quay lui bằng khôi phục phiên bản ứng dụng trước thay đổi; không cần khôi phục dữ liệu.

## Điểm cần duyệt

Duyệt bố cục popup, cách xử lý GPS và khu vực thiếu dữ liệu cùng bản vẽ. Đối chiếu mẫu Sài Gòn, Bến Thành, Thủ Đức ngày 23/12 18–21h với kết quả trực tiếp 1,17%, 0,73%, 0,09%.
