# 06 · Đánh giá, xuất mô hình và bàn giao

[Spec tổng](../2026-12-13-didung-canh-bao-mua-trieu-theo-diem.md) · V1 ngoại tuyến · Đã duyệt và triển khai · 13/12/2026 · [Kết quả](../../reports/tide-d1-v1/README.md)

## Mục tiêu và cách chấm

Module `src/tide_evaluate.py`. Đo khả năng hiệu chỉnh **độ cao đỉnh lớn nhất trong ngày** trên dữ liệu ngoài thời gian. Không chấm giờ đỉnh, độ sâu ngập, độ chính xác cảnh báo đường hoặc xác suất ngập trong V1.

Với mỗi khóa hợp lệ, tính dự báo hiệu chỉnh bằng đỉnh bản tin cộng phần dư ước lượng. Đặt e = 100 × (đỉnh thực đo − đỉnh sau hiệu chỉnh), đơn vị cm. Số dương nghĩa là dự báo thấp. Chấm trên cùng khóa, không cắt bỏ mẫu lỗi theo từng mô hình.

| Chỉ số | Quy ước |
|---|---|
| MAE, tiêu chí chính | Trung bình trị tuyệt đối của e |
| RMSE | Căn trung bình bình phương e, chú ý các sai lệch lớn |
| Bias | Trung bình e có dấu, báo riêng từng trạm |
| Cải thiện MAE | 100 × (MAE gốc − MAE ứng viên) / MAE gốc. Nếu mẫu số bằng 0 thì ghi không áp dụng |
| Cấp mực nước | So mức dự báo và quan trắc tại các mốc 1,40 / 1,50 / 1,60 m, bằng ngưỡng thuộc cấp cao hơn. Báo số dự báo đúng, thấp hơn và cao hơn, đặc biệt số bỏ sót cấp III |
| Độ phủ | Số khóa cùng chấm, số ngày riêng, mẫu từng trạm, số quan trắc mỗi cấp, số bị loại |

Xác minh các mốc áp dụng cho hai trạm trong [bản tin cùng kỳ](https://phongchonglutbaotphcm.gov.vn/phocadownload/2025/10-2025/HCMC_TVHN_20251023%20%281%29.pdf). Cấp tại trạm không xác nhận tình trạng giao thông. Báo số gộp theo dòng và số riêng từng trạm. Không diễn giải tỷ lệ khi mẫu số bằng 0.

## Quy tắc chọn trước khi chấm tháng 11

1. Chọn α của Ridge có MAE validation gộp nhỏ nhất. Nếu bằng nhau dùng RMSE nhỏ hơn, sau đó α lớn hơn. So sánh theo số chưa làm tròn. Lưu toàn bộ lưới ở validation.
2. So sánh M1, M2 và M3 đã chọn với M0. Chỉ xét phương pháp có MAE gộp thấp hơn M0, MAE từng trạm không tăng và số bỏ sót cấp III không tăng trên cùng tập. Khi không có mẫu cấp III, đánh dấu chưa đánh giá được điều kiện này. Cả hai trạm phải có mẫu để kết luận chung.
3. Trong số phương pháp đủ điều kiện, lấy MAE thấp nhất, rồi RMSE thấp nhất, sau đó ưu tiên lần lượt median, ols, ridge nếu hòa. Không có ứng viên phù hợp thì giữ raw. Lưu danh sách khóa, cấu hình, α, metric và lý do lựa chọn.
4. Refit các phương pháp đã định trước trên cùng phần lịch sử được phép. Chấm một lần M0, M1, M2, M3 với đúng α đã chọn để lập bảng so sánh cuối. Quyết định chỉ đối chiếu phương pháp đã khóa với M0. Không chọn lại phương pháp khác theo tháng 11.
5. Nếu phương pháp đã khóa không giữ được lợi ích theo điều kiện ở bước 2 trên tháng 11, giữ bản tin gốc. Thiếu mẫu cấp III ở validation hoặc holdout thì ghi kết luận nghiên cứu có giới hạn, giữ bản tin gốc làm mặc định cho ứng dụng. Dù đủ tiêu chí, V1 chỉ đề xuất ứng viên ngoại tuyến. Tích hợp cần duyệt riêng.

## Đầu ra trong thư mục final của lần chạy

- `predictions.csv` — trạm, ngày đích, giờ phát, phương pháp, α nếu có, giá trị gốc, hiệu chỉnh, dự báo cuối, số đo, sai số cm và cấp tương ứng.
- `metrics.csv` — MAE, RMSE, bias, mức cải thiện, số khóa, số ngày và đối chiếu cấp theo trạm và gộp.
- `model.json` — chiến lược hiệu lực theo kết luận, thời điểm chốt, đơn vị, hash và phiên bản, quy tắc feature, tham số đã refit theo 04. Nếu raw được giữ thì ghi rõ hiệu chỉnh 0 và lý do. Giữ riêng thông tin ứng viên nghiên cứu nếu bị loại.
- `report.md` — tóm tắt kết quả thật, bảng validation và holdout riêng, thời gian benchmark validation, hạn chế, kết luận và cách chạy lại. Cung cấp bản tóm tắt ở docs theo 05.

**Kiểm tra tính nhất quán đầu ra** — Đối chiếu khóa và số dòng, tính lại dự đoán từ JSON trên dữ liệu refit, ghi sai lệch tuyệt đối lớn nhất, yêu cầu ≤ 10⁻⁸ m. Không dùng holdout để sửa hệ số. Nếu sai lệch vượt ngưỡng, dừng bàn giao tệp mô hình và ghi nguyên nhân. Đây là kiểm tra dữ liệu đầu ra, không tạo file test phần mềm.

**Rủi ro và hướng sau V1** — Hai trạm tương quan, số đợt triều cao ít và điều kiện giữ đủ hai đỉnh có thể làm lệch mẫu. Cần thêm thời kỳ độc lập trước khi tuyên bố cải thiện tổng quát. Có thể trở về raw mà không thay đổi bản tin nguồn.

[← Script điều phối và benchmark](05-cli-benchmark.md) · [Tổng quan](../2026-12-13-didung-canh-bao-mua-trieu-theo-diem.md)
