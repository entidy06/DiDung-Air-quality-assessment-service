# 05 · D · Chu kỳ triều gần nửa tháng âm lịch

[Tổng quan V3](../2026-12-13-tide-regression-v3.md) · Đã duyệt ngày 13/12/2026

**Giả thuyết** — Sai số của bản tin có thể còn biến thiên tuần hoàn sau khi đã biết độ cao đỉnh dự báo. [NOAA](https://oceanservice.noaa.gov/facts/springtide.html) mô tả hai kỳ triều cường trong một tháng giao hội. [NASA](https://ntrs.nasa.gov/api/citations/19940014011/downloads/19940014011.pdf#page=150) nêu độ dài trung bình khoảng 29,53 ngày. Dùng một chu kỳ gần đúng P = 29,53 / 2 = 14,765 ngày. Không suy diễn ngày triều cường chính xác tại từng trạm từ công thức này.

## Định nghĩa

Gọi t là số ngày lịch giữa ngày đích D và 01/01/2000 theo giờ Việt Nam. Tính góc θ = 2π × t / 14,765 bằng radian.

| Cột | Giá trị |
|---|---|
| fortnight_sin | sin(θ) |
| fortnight_cos | cos(θ) |

Mốc 01/01/2000 là gốc tọa độ tùy chọn. Khi dùng cả sin và cos, mô hình có thể học độ lệch pha tuyến tính qua hai hệ số. Không gắn ngày gốc với một pha Trăng cụ thể. Giữ mốc liên tục qua năm và qua ngày thiếu. Không tính lại từ đầu tháng 9. Không quét chu kỳ để chọn giá trị khớp nhất với nhãn.

**Giới hạn** — Cặp biến này biểu diễn nhịp triều cường và triều kém gần đúng, không mô hình hóa thủy động lực địa phương. Nếu bản tin gốc đã phản ánh đủ chu kỳ, phần dư có thể không còn tín hiệu hữu ích.

**Nghiệm thu** — Cùng ngày hai trạm có cùng cặp giá trị hữu hạn thuộc đoạn [−1, 1]. Lưu mốc ngày, đơn vị và chu kỳ vào JSON. So D với V2 và A+B+D với A+B.
