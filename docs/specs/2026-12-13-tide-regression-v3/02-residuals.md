# 02 · A · Sai số dự báo đã biết

[Tổng quan V3](../2026-12-13-tide-regression-v3.md) · Đã duyệt ngày 13/12/2026

**Giả thuyết** — Nếu bản tin liên tục dự báo cao hoặc thấp ở một trạm, sai số vừa công bố có thể giúp dự đoán phần dư của ngày kế tiếp. Sai số có thể đổi dấu khi triều đảo chiều nên cần so với V2 trên cùng mẫu.

## Định nghĩa

Với cùng trạm, e(t) là đỉnh thực đo ngày t trừ đỉnh dự báo ngày t được phát đúng t−1 trước hoặc bằng 12 giờ. Chỉ dùng cặp đạt quy tắc V2 có label_available_at không muộn hơn giờ chốt T của ngày đích. Giữ nguyên đơn vị mét.

| Cột | Cách tính | Khi nào thiếu |
|---|---|---|
| residual_lag2_m | e(D−2) | Không có cặp hoặc nhãn chưa công bố |
| residual_mean3_m | Trung bình e(D−2), e(D−3), e(D−4) | Thiếu bất kỳ ngày nào trong ba ngày lịch |

Không dùng e(D−1) vì chưa có số đo trọn ngày lúc trưa D−1. Không lùi sang ngày có dữ liệu gần nhất. Dùng [quy tắc cờ thiếu và điền trung vị](01-data.md). Kiểm tra cả ba nguồn của số trung bình. Chỉ tra bảng lịch sử tại thời điểm dự báo, không đọc nhãn ngày đích vào X.

**Ví dụ** — Với Phú An, D = 21/10/2024, giá trị D−2 bằng 1,64 − 1,74 = −0,10 m. Nếu ngày 18 bị thiếu thì vẫn có residual_lag2_m, còn residual_mean3_m nhận cờ thiếu.

**Nghiệm thu** — Truy ngược được từng ngày, dự báo gốc, quan trắc và giờ công bố. Báo độ phủ hai biến riêng theo trạm, MAE tại ngày có và thiếu lịch sử, số bỏ sót cấp III của cấu hình A so với V2.
