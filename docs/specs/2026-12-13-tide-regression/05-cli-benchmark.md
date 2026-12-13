# 05 · Script điều phối và benchmark

[Spec tổng](../2026-12-13-didung-canh-bao-mua-trieu-theo-diem.md) · V1 ngoại tuyến · Đã duyệt và triển khai · 13/12/2026 · [Kết quả](../../reports/tide-d1-v1/README.md)

## Một điểm chạy, hai nhu cầu

[Tệp điều phối](../../../didung-flood-ml/src/tide_benchmark.py) chạy các module 01–06 từ thư mục `didung-flood-ml/`. Dùng Python 3.12 hiện có, không thêm gói.

| Lệnh sau tiền tố `.venv/bin/python src/tide_benchmark.py` | Hành vi |
|---|---|
| `prepare --run-id pilot01` | Kiểm nguồn, làm sạch, lập khóa chia thời gian, EDA, tạo đặc trưng. Không fit |
| `fit --run-id pilot01 --strategy ridge --alpha 1` | Chạy riêng M3 trên train và báo validation |
| `fit --run-id pilot01 --strategy median` | Đổi sang M1 trên cùng dữ liệu |
| `benchmark --run-id pilot01` | So sánh raw, median, ols và năm α của ridge. Ghi lựa chọn validation đã khóa |
| `evaluate --run-id pilot01` | Đọc quyết định đã khóa, refit và chấm tháng 11 một lần. Xuất báo cáo cuối |
| `all --run-id pilot02` | Từ đầu đến hết benchmark validation trong thư mục mới. Vẫn cần evaluate riêng nếu muốn chấm tháng 11 |

**Lần chạy đã duyệt** — `didung_d1_v1` đã chạy prepare, fit đơn, benchmark đầy đủ rồi evaluate. Không ghi kết quả tháng 11 trong chế độ fit hay benchmark.

## Cấu hình và tái lập

- Tên chiến lược là raw, median, ols, ridge. Từ chối alpha cho phương pháp khác. Benchmark mặc định chạy tám cấu hình, trong đó năm cấu hình Ridge. Cho phép chọn tập con bằng `--strategies raw,median,ridge` hoặc lưới khác bằng `--alphas 0.1,1,10` để khảo sát. Chỉ lượt đầy đủ đúng lưới đã chốt mới đủ điều kiện evaluate chính thức.
- Dùng `reports/tide_regression/<run-id>/` cho đầu ra. Không sửa Parquet đầu vào và notebook cũ. Run ID chỉ gồm chữ, số, gạch ngang, gạch dưới. Từ chối tạo đè. Mỗi fit đơn hoặc khảo sát ghi thư mục con riêng. Không cho thay đổi bản ghi benchmark chính đã khóa.
- `manifest.json` ghi lệnh, giờ ICT, phiên bản Python/thư viện, CPU và số luồng nếu có, SHA Git và trạng thái sửa đổi, hash nguồn, mã module, schema và danh sách khóa. Các bước sau so hash và kiểm tra đủ đầu vào. Khi thiếu hoặc sai phiên bản, dừng với thông báo cụ thể. Ghi kết quả hoàn chỉnh sau khi bước chạy thành công.
- `reports/` bị Git bỏ qua. Đính kèm báo cáo tóm tắt Markdown dưới `docs/` khi bàn giao sau triển khai, ghi cách tái tạo và liên kết tương đối tới đầu ra cục bộ. Không tự đưa dữ liệu thô vào Git.

## Đo tốc độ và chọn cấu hình

1. Nạp dữ liệu một lần. Mọi cấu hình dùng cùng khóa train, validation và cùng thứ tự. Đối chiếu kết quả từng dòng với M0. Mỗi fit bắt đầu với trạng thái mới.
2. Làm nóng một lượt. Mặc định đo 100 lần độc lập cho mỗi cấu hình trên **train/validation**, cho phép thay đổi bằng `--repeats` nguyên dương. Đo fit gồm cả học chuẩn hóa khi cần, đo riêng predict theo cả lô validation. Tách đọc tệp, EDA và xuất báo cáo. Dùng đồng hồ đơn điệu độ phân giải cao. Báo trung vị và P95 bằng ms, số dòng mỗi lô và thời gian chạy tổng. M0 ghi fit là không áp dụng.
3. Lưu `benchmark/validation_metrics.csv`, `benchmark/validation_predictions.csv`, `benchmark/timing.csv`. Thời gian chỉ dùng để mô tả và hỗ trợ quyết định triển khai. 100 lần lặp đo thời gian không làm tăng cỡ mẫu.
4. Dùng quy tắc 06 để chọn alpha, phương pháp và ghi `benchmark/selection.json` trước khi chấm tháng 11. Chỉ một lần evaluate trên cùng lần chạy. Ghi dấu mốc mở holdout. Nếu phát hiện lỗi sau khi chấm, giữ kết quả cũ và công khai lần chấm mới là phân tích lại, không gọi tháng 11 là dữ liệu chưa xem.

**Nghiệm thu** — Có hướng dẫn lệnh, báo cáo lỗi khi thiếu tệp hoặc cấu hình sai, có thể thay mô hình mà không phải sửa mã xử lý dữ liệu. Không chạy ngầm toàn bộ khi người dùng chỉ yêu cầu một phương pháp.

**Nguồn** — [Python argparse](https://docs.python.org/3.12/library/argparse.html), [perf_counter_ns](https://docs.python.org/3.12/library/time.html#time.perf_counter_ns).

[← Các chiến lược dự đoán sai số](04-strategies.md) · [Tổng quan](../2026-12-13-didung-canh-bao-mua-trieu-theo-diem.md) · [Đánh giá, xuất mô hình và bàn giao →](06-evaluation-export.md)
