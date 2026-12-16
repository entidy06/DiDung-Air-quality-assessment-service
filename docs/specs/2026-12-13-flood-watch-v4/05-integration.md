# 05 · Từ dữ liệu dự báo đến bản đồ web

[Tổng quan](../2026-12-13-flood-watch-v4.md) · V4.1 đã duyệt · [Database](08-database.md) · [API](09-api.md)

## Kiến trúc đề xuất

| Nơi thực hiện | Trách nhiệm |
|---|---|
| Python ngoại tuyến | Rà hình học và liên hệ trạm. Tải trước lịch sử IFS cùng phiên, nhập bản tin PDF đã kiểm tra. Tái lập và so sánh V2 bằng tệp đã khóa |
| Model trong [src/lib](../../../src/lib) và API routes | Chuẩn hóa dữ liệu, tính P90, suy luận Ridge bằng hệ số cố định, áp quy tắc. Dùng cùng một bộ quyết định TypeScript cho chạy web và phát lại từ dữ liệu chuẩn hóa |
| Supabase Cloud | Danh mục có phiên bản, nguồn mưa và triều, từng lượt tính và kết quả. Cron chỉ gọi dịch vụ theo mẫu [job hiện hành](../../../supabase/migrations/20261024045615_set_production_domain_for_cron_jobs.sql) |
| ViewModel trong [src/hooks](../../../src/hooks) | Lấy dữ liệu khi người dùng mở lớp, giữ khung và điểm đang chọn, quản lý trạng thái, ánh xạ nội dung. Mở rộng [useMapCanvas](../../../src/hooks/use-map-canvas.ts) để quản lý lớp GeoJSON và sự kiện Mapbox |
| View trong [MapCard](../../../src/app/_components/experience/dashboard-experience.tsx) | Hiển thị tab, khung giờ, chú giải, bản đồ, mục được chọn và danh sách. Không gọi Supabase, Open-Meteo hay tự suy luận |

## Chu kỳ dữ liệu trực tiếp

1. **Khởi tạo** — Nạp danh mục đã rà và lịch sử theo [02](02-rain.md) qua công cụ nội bộ. Lưu các phiên cũ với nhãn lịch sử để tính ngưỡng. Không dùng làm đầu vào trực tiếp ở lần chốt trước ngày hệ thống có dữ liệu.
2. **Thu thập** — Mỗi giờ phút 40, job POST `/api/sync/flood` chuẩn bị phiên IFS cần cho lần chốt tiếp theo, gom theo vùng, tái sử dụng phiên đã đủ. Rà và nhập PDF ngay khi có bản tin. Lưu giờ nhận do máy chủ ghi, không giả định bằng giờ phát khi chạy web. Tính ngưỡng ngày một lần theo [02](02-rain.md).
3. **Chốt** — Mỗi giờ phút 02 gọi lại route. T là mốc 00, 03, 06, 09, 12, 15, 18, 21 giờ Việt Nam gần nhất đã qua. Từ các nguồn đủ điều kiện tại T tạo hai khung, lưu cả kết quả thiếu. Sau 12 giờ xử lý thêm ngày mai tại mốc 12 giờ. Trước trưa, mục ngày mai báo đang chờ. Lần gọi sau chỉ hoàn tất phiên bỏ dở, không dùng dữ liệu đến sau T để viết lại quá khứ.
4. **Công bố** — Kiểm đếm một kết quả mỗi điểm đang xét cho mỗi khung của từng phiên. Chỉ chuyển từ building sang published sau khi đủ khóa, thời hạn và nguồn. Dùng khóa duy nhất để chống hai job tạo trùng. Lỗi ghi thì giữ phiên ẩn. Phiên hoàn tất bất biến. Trước lúc có phiên mới, chỉ dùng khung kế tiếp của lần trước nếu khớp chính xác thời hạn đang xem và còn hiệu lực, hiện giờ chốt thật.
5. **Đọc** — API [09](09-api.md) trả một thời hạn theo yêu cầu, ghép kết quả với đúng phiên địa điểm. Khi đổi tab hoặc khung, hủy hoặc bỏ phản hồi cũ. Tải lại khi qua ranh khung hoặc trở lại trang. Không hiển thị dữ liệu đã hết hạn như hiện tại.

## Hạn chế tác động

- Dùng lại [quy ước xác thực job](../../../src/app/api/sync/weather/route.ts) và [xác thực người dùng](../../../src/lib/api/require-user.ts). Tách `/api/map/flood` khỏi [snapshot AQI](../../../src/app/api/map/snapshot/route.ts). Giữ nguyên bảng thời tiết vì upsert hiện tại không giữ mọi phiên. Không dùng tâm của 168 khu vực làm tọa độ đường.
- Thư viện Python vẫn ở môi trường ngoại tuyến. Không chạy tải PDF nặng trong request bản đồ. Batch cũ và dữ liệu giả lập nằm ngoài luồng trực tiếp. Cấu hình bật giao diện và job riêng, mặc định tắt đến khi phát hành.
- **Nghiệm thu** — Có thể theo từ một hình trên bản đồ về phiên địa điểm, kết quả, nguồn từng giờ, bản tin và tệp model. Không có dữ liệu triều thì mưa đủ căn cứ vẫn dùng được. Thiếu Mapbox vẫn đọc danh sách. Khi dịch vụ ngập lỗi, AQI tiếp tục dùng được.
