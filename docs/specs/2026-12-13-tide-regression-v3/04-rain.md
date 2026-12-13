# 04 · C · Mưa tích lũy đã công bố

[Tổng quan V3](../2026-12-13-tide-regression-v3.md) · Đã duyệt ngày 13/12/2026

**Giả thuyết** — Mưa trước thời điểm dự báo có thể giải thích một phần chênh lệch giữa đỉnh trạm và dự báo. Dữ liệu này không đủ để quy nguyên nhân ngập tại một tuyến đường.

## Chọn chuỗi mưa

Đề xuất dùng cùng chuỗi mưa Nhà Bè cho hai trạm, ghi rõ đây là mưa tại Nhà Bè. Không gắn nhãn mưa đo tại Phú An cho biến này. Bảng mưa trong [mẫu 2024](https://phongchonglutbaotphcm.gov.vn/phocadownload/2024/10-2024/HCMC_TVHN_20241020.pdf) và [mẫu 2025](https://www.phongchonglutbaotphcm.gov.vn/phocadownload/2025/09-2025/HCMC_TVHN_20250910.pdf) có Mạc Đĩnh Chi. [Mẫu 2026](https://www.phongchonglutbaotphcm.gov.vn/phocadownload/2026/11-2026/HCMC_TVHN_20261110.pdf) có Phú An. Cả ba mẫu có Nhà Bè. Đây là căn cứ để khảo sát, chưa xác nhận độ phủ mưa của cả 279 tệp.

Đối chiếu cách đọc trong [rain_rows](../../../didung-flood-ml/src/hcm_old_pilot_gauges.py). Chỉ đọc hàng Nhà Bè trong bảng lượng mưa, tách khỏi ô hồ chứa và bảng triều. Xác nhận đơn vị mm, ngày đầu và cuối, giờ phát và tên trạm. Không bắt buộc sự hiện diện của trạm khác. Không ghép mưa vùng lưới hoặc thay đổi trạm thay thế tùy năm.

## Cửa sổ theo giờ Việt Nam

| Cột | Bắt đầu | Kết thúc | Điều kiện |
|---|---|---|---|
| rain_nha_be_24h_mm | 07:00 D−2 | 07:00 D−1 | Một khoảng 24 giờ đã công bố |
| rain_nha_be_72h_mm | 07:00 D−4 | 07:00 D−1 | Tổng ba khoảng 24 giờ liên tiếp, không trùng |

Các khoảng kết thúc trước giờ chốt năm tiếng. Chỉ dùng bản tin phát trước hoặc đúng T. Không ghép mưa xảy ra sau 07:00 D−1. Dấu gạch ngang được đổi thành 0 chỉ khi chú thích trong chính PDF xác nhận không mưa. Số âm, trống, dấu sao, khoảng không rõ hoặc nguồn mâu thuẫn đều ghi thiếu. Thiếu một khoảng thì tổng 72 giờ cũng thiếu. Áp dụng [quy tắc chung](01-data.md).

**Nghiệm thu** — Lưu mã nguồn, chuỗi gốc và thời gian của từng khoảng. Báo số 0, số thiếu và tổng hợp lệ theo mùa. So MAE riêng Phú An và Nhà Bè. Nếu mưa gây giảm chất lượng ở một trạm thì áp dụng điều kiện loại tại [06](06-benchmark.md).
