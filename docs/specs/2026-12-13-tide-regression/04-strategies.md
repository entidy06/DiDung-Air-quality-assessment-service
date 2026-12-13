# 04 · Các chiến lược dự đoán sai số

[Spec tổng](../2026-12-13-didung-canh-bao-mua-trieu-theo-diem.md) · V1 ngoại tuyến · Đã duyệt và triển khai · 13/12/2026 · [Kết quả](../../reports/tide-d1-v1/README.md)

## Trách nhiệm

Module `src/tide_strategies.py`. Đổi phương pháp bằng tên trong script 05, không sửa phần làm sạch, chia tập hoặc tổng hợp metric. Tất cả phương pháp trả về **sai số hiệu chỉnh có dấu theo mét** cho mỗi dòng. Phần đánh giá cộng vào dự báo gốc đúng một lần.

| Mã / tên CLI | Fit trên lịch sử hợp lệ | Suy luận và mục đích |
|---|---|---|
| M0 / raw | Không có tham số | Trả 0. Đo mức sai số gốc của bản tin |
| M1 / median | Trung vị residual_m riêng từng trạm | Trả trung vị tương ứng. Đo lợi ích của hiệu chỉnh sai lệch đơn giản |
| M2 / ols | Một mô hình hai trạm, bình phương tối thiểu trên ba biến đã chuẩn hóa | Đo lợi ích của feature khi chưa điều chuẩn |
| M3 / ridge | Giống M2, thêm phạt L2 lên hệ số, không phạt intercept | Mô hình đề xuất để kiểm soát hệ số khi dữ liệu ít |

## Hợp đồng dùng chung

- Bảng đăng ký tên chiến lược, tham số hợp lệ và hàm khởi tạo. Mỗi lần fit tạo trạng thái mới. Không dùng lại hệ số từ validation khi refit.
- **fit** nhận ba cột theo schema, mã trạm và nhãn lịch sử hợp lệ. Không truy cập file, holdout hay biến toàn cục chứa tương lai.
- **predict_residual** chỉ nhận đầu vào có thể biết tại thời điểm chốt và trạng thái đã fit. Trả một số hữu hạn mỗi khóa theo đúng thứ tự. Thiếu trạm hay đầu vào phải ghi lỗi, không âm thầm bù 0.
- **export** trả trạng thái JSON đủ để tính lại dự báo trên cùng đầu vào. M0 ghi hiệu chỉnh 0, M1 ghi từng trung vị, M2/M3 ghi thứ tự biến, mean, scale, intercept và hệ số.
- Nếu thêm chiến lược sau này, chỉ cần đăng ký tên, định nghĩa ba thao tác và cấu hình. Dữ liệu, thời gian chốt và cách chấm vẫn thống nhất.

## Thuật toán

Trên mỗi tập fit, đặt Z là X đã chuẩn hóa và yc là residual_m trừ trung bình của residual_m. Intercept trên không gian Z là trung bình nhãn. M2 dùng nghiệm bình phương tối thiểu của Z và yc, ghi rank nếu thiếu hạng. M3 tối thiểu hóa tổng bình phương phần dư cộng α nhân tổng bình phương hệ số. Giải hệ (ZᵀZ + αI)β = Zᵀyc bằng phân rã Cholesky và hai phép giải hệ, không tính ma trận nghịch đảo.

α mặc định cho một lần chạy đơn là 1. Lưới benchmark là 0.01, 0.1, 1, 10, 100. Chỉ nhận α dương hữu hạn. Nếu không giải được hoặc đầu ra không hữu hạn, ghi thất bại và dừng xếp hạng đầy đủ. Không tự thay thuật toán giữa lần chạy.

**Tốc độ và giới hạn** — Ba biến, một mô hình tuyến tính dùng chung cho hai trạm, không GPU, không epoch. Mã trạm cho phép dịch mức cơ sở. V1 chưa mô hình hóa tương tác riêng giữa trạm và độ cao. Không bảo đảm Ridge thắng trung vị. Thời gian phải đo ở 05 trên dữ liệu thật.

**Nguồn chính thức** — [Ridge và Cholesky](https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.Ridge.html), [NumPy lstsq](https://numpy.org/doc/stable/reference/generated/numpy.linalg.lstsq.html), [cholesky](https://numpy.org/doc/stable/reference/generated/numpy.linalg.cholesky.html), [solve](https://numpy.org/doc/stable/reference/generated/numpy.linalg.solve.html).

[← Feature engineering và chia theo thời gian](03-features-split.md) · [Tổng quan](../2026-12-13-didung-canh-bao-mua-trieu-theo-diem.md) · [Script điều phối và benchmark →](05-cli-benchmark.md)
