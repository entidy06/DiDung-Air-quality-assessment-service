# 06 · Chọn bộ biến bằng sáu fold theo thời gian

[Tổng quan V3](../2026-12-13-tide-regression-v3.md) · Đã duyệt ngày 13/12/2026

## Cấu hình cố định

Dùng Ridge α = 100 của V2 với chuẩn hóa trên tập đang fit, không phạt hệ số tự do. Không dò lại α, không chỉnh trọng số theo cấp trong V3. Báo Balanced MAE như V2. Mục đích là tách hiệu quả của đặc trưng khỏi hiệu quả của việc đổi mô hình. Các ký hiệu A–D lần lượt là sai số quá khứ, xu hướng, mưa và chu kỳ. Mỗi cấu hình có biến bổ sung đều giữ ba biến gốc.

| Cấu hình | Số cột tối đa, tính cả cờ | Đối chiếu chính |
|---|---:|---|
| Raw | Không fit | Bản tin gốc |
| V2 | 3 | Ridge gốc học lại theo từng tập |
| A | 7 | Sai số lịch sử so với V2 |
| B | 7 | Thay đổi dự báo so với V2 |
| C | 7 | Mưa so với V2 |
| D | 5 | Chu kỳ so với V2 |
| A+B | 11 | Kết hợp hai nhóm trực tiếp so với A và B |
| A+B+D | 13 | Chu kỳ bổ sung cho A+B |
| A+B+C+D | 17 | Mưa bổ sung cho A+B+D |

## C · Sáu lần huấn luyện và đánh giá theo tháng

Tách theo tháng lịch, không xáo trộn và không chia theo số dòng. Một ngày của cả hai trạm luôn ở cùng phía. Mỗi fold học lại từ đầu trên mọi mẫu lịch sử đã có nhãn trước hoặc đúng 12 giờ ngày liền trước ngày đầu tháng validation, giờ Việt Nam. Giữ mốc đầu tháng ngay cả khi ngày đầu bị thiếu. Không lấy mẫu có ngày đích thuộc tháng validation vào tập fit.

| Fold | Chốt nhãn để fit | Mẫu lịch sử | Nhãn chưa có | Mẫu thực sự fit | Tháng validation | Mẫu chấm |
|---|---|---:|---:|---:|---|---:|
| 1 | 31/08/2025 | 158 | 0 | 158 | 09/2025 | 52 |
| 2 | 30/09/2025 | 210 | 2 | 208 | 10/2025 | 52 |
| 3 | 31/10/2025 | 262 | 1 | 261 | 11/2025 | 54 |
| 4 | 31/08/2026 | 316 | 0 | 316 | 09/2026 | 54 |
| 5 | 30/09/2026 | 370 | 2 | 368 | 10/2026 | 52 |
| 6 | 31/10/2026 | 422 | 2 | 420 | 11/2026 | 55 |

Số mẫu trên đối chiếu theo label_available_at trong các bảng phân tập [2024](../../../didung-flood-ml/reports/tide_regression_v2/three_seasons_v2/train/splits.csv), [2025](../../../didung-flood-ml/reports/tide_regression_v2/three_seasons_v2/validation/splits.csv) và [2026](../../../didung-flood-ml/reports/tide_regression_v2/three_seasons_v2/test/splits.csv). Ví dụ, nhãn 30/09 chỉ có trên bản tin 01/10 nên không đưa vào fit cho tháng 10. Những mẫu như vậy được dùng lại khi đủ điều kiện ở fold sau và khi [refit](07-final-refit.md).

1. **Prepare** — Đối chiếu mã băm nguồn và 477 khóa V2. Dựng X theo từng giờ chốt và xuất bảng phân tập theo fold, gồm cả nhãn phải tạm loại. Giữ tách biệt nhãn chấm. Dừng nếu không giải trình được sai khác so với bảng trên.
2. **Fit** — Cho phép khảo sát một cấu hình trên một fold, lưu riêng. Trong mỗi fold, học trung vị, scaler, hệ số từ đúng các dòng được fit. Không tiền xử lý bằng thống kê toàn bộ 477 dòng. Từng ngày validation có thể cập nhật đầu vào trễ từ quan trắc vừa được công bố theo [01](01-data.md), không cập nhật tham số giữa tháng.
3. **Benchmark** — Chạy 9 cấu hình × 6 fold, gồm 48 lượt fit Ridge và 6 lượt đối chiếu bản tin. Mỗi lượt xuất số dòng, khóa, sai số, cấp và nguồn của từng dự báo. Đo riêng thời gian fit và dự đoán theo lô với 100 lần sau làm nóng, báo trung vị và P95. Không tính lặp đo thời gian vào cỡ mẫu.
4. **Đối chiếu V2** — Ridge ba biến được học lại theo từng fold. Không đưa JSON V2 đã học trên cả 2025 vào chấm năm 2025. Chỉ fold 1 và 4 có tập fit khớp V2 đầu mùa. Đối chiếu Raw và Ridge α = 100 trên đúng các khóa tháng 9 hai năm đó với dự báo V2, sai lệch tối đa 10⁻⁸ m. Không yêu cầu kết quả cả mùa trùng V2 vì tập fit được mở rộng mỗi tháng.

## Tổng hợp và chọn cấu hình

- Mỗi cấu hình đủ điều kiện phải có đúng 319 dự báo ngoài mẫu (OOF), mỗi khóa trạm–ngày xuất hiện một lần. Năm 2024 chỉ cung cấp lịch sử ban đầu. Không bỏ bớt dòng khi thiếu biến. Nếu một cấu hình không thể fit ở một fold, báo lý do và loại khỏi xếp hạng chung.
- Báo theo fold, theo trạm và gộp. Tính MAE, RMSE, sai lệch có dấu (thực đo trừ dự báo), MAE theo bốn cấp thực đo, số bỏ sót và báo dư cấp III. Báo tử số, mẫu số và số ngày riêng. Dùng cm cho sai số, so mốc 1,60 m trước làm tròn.
- Báo thêm trung bình và độ lệch chuẩn mô tả của sáu MAE tháng, cho mỗi tháng trọng số bằng nhau. Không diễn giải độ lệch chuẩn này như khoảng tin cậy vì các tập train chồng lấn.
- Xếp hạng theo kết quả tính lại từ 319 dòng OOF. MAE gộp cho mỗi dòng trọng số bằng nhau. Balanced MAE gộp lấy trung bình cộng MAE của bốn cấp sau khi ghép các dòng. Tháng thiếu cấp ghi trống chỉ số tháng và nêu cấp thiếu. Không thay bằng 0 hoặc chỉ lấy trung bình các tháng có đủ cấp.
- Cấu hình mới phải giảm cả MAE và Balanced MAE gộp so với từng mốc Raw và Ridge ba biến. MAE từng trạm và tổng số bỏ sót III không tăng so với từng mốc. Ghi riêng số báo dư. Xếp theo Balanced MAE, MAE, RMSE, số cột rồi thứ tự trong bảng, từ thấp tới cao, không làm tròn khi so.
- Nếu không có ứng viên đạt hoặc thiếu căn cứ để xếp hạng, giữ cấu hình ba biến V2. Nếu đối chiếu nguồn hoặc thời gian thất bại, dừng thay vì chọn dựa trên kết quả sai. Lưu điểm, lý do loại và bộ biến vào selection.json trước [bước 07](07-final-refit.md).

**Giới hạn** — Điểm OOF dùng để chọn cấu hình nên có thể lạc quan. [Đánh giá theo thứ tự thời gian](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html) và [thiên lệch khi chọn mô hình](https://scikit-learn.org/stable/auto_examples/model_selection/plot_nested_cross_validation_iris.html) là căn cứ cho việc dành riêng [tháng 12](08-december-holdout.md).
