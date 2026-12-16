# DiDung V3 · Đặc trưng mới cho dự báo đỉnh triều ngày mai

**Phương án C + D · Đã duyệt và triển khai ngày 13/12/2026.** Duy nhất một kỳ đánh giá độc lập từ ngày 02 đến hết ngày 12/12/2026. [Báo cáo V3](../reports/tide-d1-v3/README.md) · [Hướng dẫn chạy](../../didung-flood-ml/README.md)

## Quy trình đã duyệt

1. **C · Chọn bộ biến bằng sáu fold theo thời gian.** Dùng tháng 9–11/2024 làm lịch sử ban đầu. Mỗi tháng 9, 10, 11 của 2025 và 2026 lần lượt là một tập validation. Chín cấu hình × sáu fold cho 54 lượt đối chiếu. Mỗi cấu hình có 319 dự báo ngoài mẫu nếu đủ điều kiện.
2. **C · Huấn luyện lại và khóa model.** Chốt bộ biến từ kết quả gộp, sau đó học lại cả tiền xử lý và hệ số trên 477 mẫu hợp lệ của chín tháng. Xuất JSON, đọc lại, đối chiếu dự báo rồi khóa SHA-256. Khóa cả hai mốc đối chiếu và lịch kiểm tra trước khi truy cập dữ liệu mới.
3. **D · Đánh giá đúng model đã khóa.** Giữ riêng 11 ngày đích 02–12/12/2026, tối đa 22 trạm–ngày. Bản tin 13/12 chỉ cung cấp thực đo 12/12. Không mở rộng cửa sổ khi thiếu mẫu hoặc thiếu cấp.

**Vì sao bắt đầu ngày 02/12?** Hai nhãn ngày 30/11 được công bố lúc 09:01 ngày 01/12 theo [danh mục nguồn 2026](../reports/tide-d1-v2/test/sources.csv). Khi dự báo cho ngày 01/12 lúc trưa 30/11, hai nhãn đó chưa có. Lúc trưa 01/12, có đủ 477 nhãn để mô phỏng dự báo cho 02/12. Bản tin ngày 01/12 vẫn được dùng làm đầu vào.

## Mục tiêu và phạm vi

Trong [V2](../reports/tide-d1-v2/README.md), Ridge α = 100 giảm MAE trên mùa 2026 khoảng 0,58 mm so với bản tin, vẫn bỏ sót 6/28 trạm–ngày cấp III. V3 kiểm tra liệu thông tin có sẵn lúc dự báo giúp giảm thêm sai số và tránh bỏ sót triều cao. Giữ nguyên Ridge α = 100 để đo riêng đóng góp của từng nhóm biến. Mốc cần vượt là Ridge V2 và bản tin gốc.

Một mẫu là một trạm (Phú An hoặc Nhà Bè) và một ngày đích D. Chốt đầu vào lúc 12 giờ trưa ngày D−1 theo giờ Việt Nam. Dự đoán phần dư bằng đỉnh thực đo trừ đỉnh dự báo, đơn vị mét. Cộng phần dư dự đoán vào đỉnh gốc một lần. Tiếp tục báo MAE, Balanced MAE và đối chiếu cấp theo [đặc tả V2](2026-12-13-tide-regression-v2.md).

## Các phần đã duyệt

| Spec riêng | Câu hỏi cần trả lời | Đầu ra dự kiến |
|---|---|---|
| [01 · Dữ liệu, giờ chốt và EDA](2026-12-13-tide-regression-v3/01-data.md) | Tại thời điểm ra dự báo đã biết những gì? | Khóa mẫu V2, lịch công bố, báo cáo thiếu dữ liệu |
| [02 · A · Sai số các ngày trước](2026-12-13-tide-regression-v3/02-residuals.md) | Bản tin gần đây có liên tục dự báo cao hay thấp tại cùng trạm? | Sai số D−2 và trung bình ba ngày |
| [03 · B · Xu hướng và thay đổi bản tin](2026-12-13-tide-regression-v3/03-trend.md) | Mực nước dự báo đang lên hay xuống? Dự báo cùng ngày đã thay đổi bao nhiêu? | Chênh đỉnh theo ngày và mức chỉnh giữa hai bản tin |
| [04 · C · Mưa tích lũy](2026-12-13-tide-regression-v3/04-rain.md) | Lượng mưa đã đo có giải thích thêm phần dư? | Mưa Nhà Bè 24 và 72 giờ |
| [05 · D · Chu kỳ triều](2026-12-13-tide-regression-v3/05-cycle.md) | Sau khi biết đỉnh dự báo, sai số còn biến thiên theo chu kỳ gần nửa tháng âm lịch? | Một cặp sin, cos theo ngày |
| [06 · Walk-forward validation](2026-12-13-tide-regression-v3/06-benchmark.md) | Nhóm biến nào cải thiện qua các tháng? | Điểm từng fold, dự báo ngoài mẫu và quyết định chọn bộ biến |
| [07 · Final refit](2026-12-13-tide-regression-v3/07-final-refit.md) | Làm sao tận dụng cả 477 mẫu và kiểm tra đúng model cuối? | Bộ tiền xử lý, hệ số, JSON và mã băm |
| [08 · Kiểm tra tháng 12](2026-12-13-tide-regression-v3/08-december-holdout.md) | Model đã khóa có cải thiện trên ngày chưa dùng để chọn mô hình? | Lịch nguồn, dự báo, số liệu theo trạm và giới hạn kết luận |

Ba biến gốc cộng tám biến mới và tối đa sáu cờ thiếu, tối đa 17 cột. Ưu tiên làm A và B trước vì hai nhóm này trực tiếp mô tả sai số và thay đổi dự báo. Thử riêng C và D để kiểm tra ích lợi của hai tín hiệu gián tiếp. Không giả định thêm biến sẽ luôn tốt hơn.

## Ví dụ ghép dữ liệu

Dự báo đỉnh Phú An ngày **21/10/2024**. Lúc chốt 12 giờ ngày 20/10, [bản tin phát 08:59 ngày 20/10](https://phongchonglutbaotphcm.gov.vn/phocadownload/2024/10-2024/HCMC_TVHN_20241020.pdf) đã cho biết đỉnh dự báo ngày 21 là 1,55 m và ngày 20 là 1,60 m. Xu hướng trong cùng bản tin là −5 cm. Đỉnh thực đo ngày 19 là 1,64 m, so với dự báo 1,74 m trong [bản tin ngày 18](https://www.phongchonglutbaotphcm.gov.vn/phocadownload/2024/10-2024/HCMC_TVHN_20241018.pdf), nên sai số D−2 là −10 cm. Mưa Nhà Bè 24 giờ kết thúc lúc 07:00 ngày 20 là 1,0 mm.

Đỉnh thực đo ngày 21 là 1,51 m, được công bố trong [bản tin ngày 22](https://phongchonglutbaotphcm.gov.vn/phocadownload/2024/10-2024/HCMC_TVHN_20241022.pdf). Chỉ dùng giá trị này để tạo nhãn −4 cm sau thời điểm dự báo. Đây là ví dụ ghép dữ liệu, chưa phải kết quả của V3.

## Đánh giá và giới hạn

- Dùng lại 279 PDF của V2. Cả ba mùa tháng 9–11 đã được xem, nên các fold phục vụ phát triển và chọn cấu hình. Tách riêng điểm tháng 12 của model đã khóa. Tháng 12 có thể có phân bố khác. Cần thêm mùa cùng kỳ để kiểm tra tính ổn định qua năm.
- Phạm vi gồm đặc trưng, EDA, huấn luyện, benchmark, tải bản tin bổ sung từ cùng kho chính thức sau khi khóa và xuất báo cáo ngoại tuyến. Không thêm nhà cung cấp, gói phụ thuộc, thuật toán, UI, API, cơ sở dữ liệu, lịch chạy tự động hoặc bộ test phần mềm. Không chuyển cấp tại trạm thành độ sâu, xác suất ngập đường hay lời khuyên đi lại.
- Ghi riêng mỗi lượt V3. Có thể bỏ qua kết quả V3 và dùng lại nguyên trạng V2. Nếu phải đổi nguồn, mốc chốt, nhóm biến hoặc tiêu chí chọn, cập nhật spec và xin duyệt trước khi thay đổi.

**Quyết định** — Triển khai tám phần, giữ mưa Nhà Bè dùng chung và Ridge α = 100, khóa model học đủ 477 mẫu rồi chấm một lần trên các ngày đích 02–12/12/2026. Phạm vi ngoại tuyến.
