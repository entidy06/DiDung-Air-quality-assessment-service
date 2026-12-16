# 02 · EDA và kiểm tra độ đại diện

[Spec tổng](../2026-12-13-didung-canh-bao-mua-trieu-theo-diem.md) · V1 ngoại tuyến · Đã duyệt và triển khai · 13/12/2026 · [Kết quả](../../reports/tide-d1-v1/README.md)

## Mục đích

Trả lời ba câu trước khi chọn mô hình. Dữ liệu mất ở đâu? Dự báo gốc thường lệch về phía nào? Sai số có thay đổi theo trạm hoặc độ cao dự báo đến mức cần một mô hình phức tạp hơn trung vị không?

## Giới hạn dữ liệu và cách đọc

Dùng bảng sạch và nhật ký từ 01, lấy danh sách khóa theo quy tắc thời gian của 03. Danh sách khóa phải được tạo trước khi vẽ. Toàn kỳ chỉ xem số khóa, lý do loại, thời gian công bố và độ phủ. Phân tích giá trị và nhãn chỉ dùng tập train trước mốc phát validation. Không dùng validation hoặc tháng 11 để phát hiện ngoại lệ, chọn đặc trưng hay xác định bậc hồi quy.

| Phần EDA | Bảng hoặc hình cần có | Câu hỏi cần trả lời |
|---|---|---|
| 1. Độ phủ | Lịch các ngày giữ và loại theo trạm, số ngày chung hai trạm | Mất dữ liệu tập trung vào thời điểm nào? Có bao nhiêu ngày chỉ một trạm? |
| 2. Đỉnh dự báo và quan trắc | Hai đường theo ngày cho từng trạm trên train, để trống khoảng thiếu | Có chênh lệch đơn vị, mốc thời gian hay đỉnh bất thường cần tra nguồn? |
| 3. Sai số có dấu | Trung vị, trung bình, MAE, RMSE, tứ phân vị và phân bố cm theo trạm | Dấu dương là bản tin dự báo thấp. Hai trạm có xu hướng khác nhau không? |
| 4. Quan hệ đầu vào | Scatter sai số với đỉnh dự báo và độ chênh hai đỉnh, tô theo trạm | Có phương sai bằng 0, quan hệ gần tuyến tính hoặc điểm ảnh hưởng lớn không? |
| 5. Gần cấp báo động | Đếm số mẫu thực đo theo khoảng mực nước và đối chiếu bản tin trên train | Có đủ quan sát mức cao để diễn giải kết quả không? Nêu mẫu số từng nhóm |

## Bàn giao và nghiệm thu

Module `src/tide_eda.py`. Xuất `eda/eda.md`, `eda/coverage.csv`, `eda/train_summary.csv` và hình PNG trong `eda/figures/`. Báo cáo có liên kết hình tương đối, đơn vị, số trạm–ngày, số ngày riêng biệt và phần diễn giải bằng tiếng Việt. Mỗi phần ghi quan sát dựa trên kết quả thật, một hạn chế và quyết định liên quan.

- Đối chiếu tổng n với audit và split. Mọi hình giá trị phải ghi thời gian train, trục, đơn vị và tên trạm.
- Khi phát hiện điểm nghi ngờ, tra nguồn và ghi lý do. Không loại đỉnh thật chỉ vì sai số lớn. Nếu nguồn phải sửa, dựng lần chạy mới từ 01.
- Nếu ít mẫu hoặc không có ngày vượt cấp, ghi chưa đủ dữ liệu. Không suy diễn xu hướng theo mùa từ một tháng train. V1 cố định ba feature. Ý tưởng mới ghi thành đề xuất, không lén thêm vào benchmark.
- Báo cáo Markdown và hình là đầu ra chính để xem ngay trong repo. Không bắt buộc chạy Jupyter, không sửa các notebook nghiên cứu ngập cũ.

**Nguồn** — [Matplotlib lưu hình](https://matplotlib.org/stable/api/_as_gen/matplotlib.pyplot.savefig.html), [hướng dẫn tránh rò rỉ dữ liệu](https://scikit-learn.org/stable/common_pitfalls.html).

[← Làm sạch và ghép dự báo với thực đo](01-clean-data.md) · [Tổng quan](../2026-12-13-didung-canh-bao-mua-trieu-theo-diem.md) · [Feature engineering và chia theo thời gian →](03-features-split.md)
