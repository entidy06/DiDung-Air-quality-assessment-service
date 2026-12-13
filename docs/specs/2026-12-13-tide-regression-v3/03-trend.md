# 03 · B · Xu hướng và mức chỉnh giữa hai bản tin

[Tổng quan V3](../2026-12-13-tide-regression-v3.md) · Đã duyệt ngày 13/12/2026

**Giả thuyết** — Sai số có thể khác khi đỉnh dự báo đang tăng nhanh, giảm nhanh hoặc khi dự báo cho cùng ngày vừa được cập nhật mạnh. Tách hai hiệu ứng để đọc được ý nghĩa từng hệ số.

Gọi F(t | s) là đỉnh cao nhất dự báo cho ngày t tại cùng trạm trong bản tin phát ngày s trước hoặc đúng 12 giờ địa phương của s. Lấy phiên hợp lệ mới nhất trong ngày phát, dùng đúng hai đỉnh riêng biệt, cùng một bản tin. Chuẩn hóa 24 giờ sang ngày kế tiếp theo V2. Khi đổi ngày phải đối chiếu lại toàn bộ đỉnh của ngày đích trong bản tin.

| Cột | Công thức theo mét | Ý nghĩa của giá trị dương |
|---|---|---|
| forecast_change_m | F(D \| D−1) − F(D−1 \| D−1) | Cùng bản tin dự báo đỉnh ngày mai cao hơn hôm nay |
| forecast_revision_m | F(D \| D−1) − F(D \| D−2) | Bản tin mới nâng dự báo cho cùng ngày D |

Đọc lại bảng năm ngày bằng [bộ đọc bản tin](../../../didung-flood-ml/src/hcm_old_tide.py). F(D−1 | D−1) là dự báo, kể cả khi một đỉnh đã đi qua. Không thay bằng thực đo cuối ngày D−1 hoặc bản tin khác. F(D | D−1) phải khớp giá trị V2. Nếu một số hạng bổ sung thiếu, chỉ đánh dấu thiếu biến tương ứng theo [01](01-data.md).

**Ví dụ** — Trong [bản tin 20/10/2024](https://phongchonglutbaotphcm.gov.vn/phocadownload/2024/10-2024/HCMC_TVHN_20241020.pdf), Phú An có forecast_change_m ngày 21 bằng 1,55 − 1,60 = −0,05 m. Muốn tính forecast_revision_m cần đọc thêm bản tin phát ngày 19 cho ngày 21.

**Nghiệm thu** — Nhật ký ghi cả ngày phát và ngày đích của từng số hạng. Báo số dòng tăng, giảm, bằng nhau và thiếu theo trạm. So riêng nhóm B và nhóm A+B với V2.
