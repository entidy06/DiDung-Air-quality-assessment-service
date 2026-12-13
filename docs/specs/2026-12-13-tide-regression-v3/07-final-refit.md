# 07 · C · Huấn luyện lại trên 477 mẫu và khóa model cuối

[Tổng quan V3](../2026-12-13-tide-regression-v3.md) · [Chọn bộ biến](06-benchmark.md) · Đã duyệt ngày 13/12/2026

## Dữ liệu và thời điểm

Dùng toàn bộ 158 + 158 + 161 = 477 trạm–ngày hợp lệ trong tháng 9–11 của 2024, 2025 và 2026. Dựng từng dòng X theo đúng thời điểm dự báo lịch sử. Giờ chốt nhãn cho lần học cuối mô phỏng là 12:00 ngày 01/12/2026, giờ Việt Nam. Hai nhãn cuối 30/11 có lúc 09:01 ngày 01/12. Ghi riêng giờ thực thi và giờ mô phỏng, không gán lùi ngày tạo model.

## Trình tự dự kiến cho lệnh refit

1. Xác minh khóa, đủ 477 nhãn đúng hạn, không có ngày đích tháng 12. Kiểm tra quyết định chọn cấu hình, mã băm dữ liệu, mã nguồn và điểm sáu fold. Không dùng điểm tháng 12 để chọn lại.
2. Học lại trung vị, chuẩn hóa và Ridge α = 100 từ đầu trên 477 dòng với đúng bộ biến đã chọn. Đồng thời fit mốc Ridge ba biến trên cùng 477 dòng. Nếu bộ biến được giữ là V2, dùng chung một tệp và ghi rõ hai vai trò. Raw là bản tin gốc, hiệu chỉnh bằng 0.
3. Xuất model.json cùng tệp đối chiếu. Ghi phiên bản, đơn vị, thứ tự biến, mã trạm, quy tắc cửa sổ và ngày thiếu, cờ thiếu, trung vị, chuẩn hóa, trạm mưa, mốc chu kỳ, α, hệ số, hệ số tự do, số mẫu và ngày chốt. Dùng bộ nạp theo schema được chọn vì [bộ nạp V2](../../../didung-flood-ml/src/v2_tide_models.py) phụ thuộc ba biến gốc.
4. Nạp lại từng tệp từ đĩa, đi từ đặc trưng chưa điền thiếu và chưa chuẩn hóa, so với kết quả trước xuất trên 477 mẫu. Sai lệch tuyệt đối lớn nhất phải ≤ 10⁻⁸ m, không có giá trị không hữu hạn. Đây là kiểm tra tính toàn vẹn khi xuất, không dùng làm điểm dự báo.
5. Ghi manifest khóa bao gồm thời gian thực, mã SHA-256 của JSON, dữ liệu, mã, quyết định, quy tắc chấm, khoảng ngày 02–12/12/2026 và các mốc đối chiếu. Từ đây cấm đổi bộ biến, hệ số, quy tắc thiếu, ngưỡng và kỳ chấm của lượt này. Kiểm tra hash trước mỗi lần nạp. Chỉ cho [bước 08](08-december-holdout.md) truy cập các bản tin bổ sung sau khi khóa thành công.

## Nghiệm thu và quay lại phiên bản cũ

Đề xuất thư mục riêng `didung-flood-ml/reports/tide_regression_v3/<run-id>/`. Mỗi bước lưu đầu ra có phiên bản và từ chối ghi đè. Giữ nguyên mã, PDF và kết quả V2. Mốc ba biến học lại trên 477 mẫu khác với [JSON V2 đã học trên 316 mẫu](../../reports/tide-d1-v2/final/model.json). Nếu kiểm tra thất bại, không mở tập đánh giá. Ứng dụng hiện tại không thay đổi.
