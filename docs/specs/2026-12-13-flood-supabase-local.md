# Supabase Local cho inference ngập V5.0

**Đã duyệt ngoại lệ mục 2 AGENTS.md**: cho phép chạy Supabase Local riêng cho pipeline ngập trên máy này. Ứng dụng chính vẫn dùng dự án Cloud cho tài khoản. Mục tiêu: tải IFS, lưu và đọc lại từ DB local để chạy dự đoán tái lập, không cần khóa quản trị Cloud.

## Phạm vi và thiết kế

- Dùng [Supabase CLI](https://supabase.com/docs/guides/local-development/cli/getting-started) qua npm, [native runtime](https://supabase.com/docs/guides/local-development/docker-and-native-runtimes) thử nghiệm trên Linux vì Docker socket từ chối truy cập. Chạy trong thư mục tách biệt, chỉ loopback, không link Cloud. Chỉ cần Postgres và REST; tắt dịch vụ thừa. Nếu không chạy được thì báo lỗi, không nâng quyền hay chuyển sang DB Cloud.
- Tái sử dụng nguyên migration `20261022160533_create_provinces_and_locations.sql` (khóa ngoại `location_id`) và `20261213112000_create_flood_watch.sql` (5 bảng ngập, RLS, quyền service role). Không chạy các migration cron trỏ tên miền production. Không thay DDL dự án, không nhập tài khoản hoặc sao chép DB Cloud. Khóa local chỉ dùng phía script, không ghi vào Git hay trình duyệt.
- Lệnh local nạp danh mục V5, bản tin đã rà và [Open-Meteo Single Runs](https://open-meteo.com/en/docs/single-runs-api) từ kho máy vào `flood_sites`, `flood_inputs`. Kiểm tra vùng, đơn vị, giờ, mã băm, tránh trùng, giữ thời điểm nhận đầu tiên. Dùng Supabase Local đọc lại dữ liệu, đối chiếu trước khi tính P90, `assess` và xếp hạng từ trọng số V5. Bao phủ 14 vùng có đoạn ứng viên, chỉ dùng lịch sử P90 cho vùng có điểm V4 đã rà. Lưu kết quả dưới `didung-flood-ml/reports/flood-watch-v5/`, tái dùng API file `local` hiện có. Không thay UI, auth hay loại cảnh báo.
- Dữ liệu nhận sau chốt tách khỏi bản đồ, chỉ dùng xem trước/nghiên cứu. Chưa có nhãn khô, thứ hạng không phải xác suất ngập. Không tự chạy lịch nền.

## Tác động, kiểm tra, hoàn tác

Tải binary và dữ liệu vào máy, dùng cổng loopback riêng. Rủi ro: CLI thử nghiệm, thiếu quyền hoặc cổng, dữ liệu cũ, trùng nhiều lần tải. Đối chiếu số dòng, khóa và thời gian trước/sau nạp; kiểm tra cửa sổ, số đoạn đủ điều kiện và số liệu so với phiên chỉ đọc file. Thiếu DB thì lệnh DB dừng rõ lỗi. Hoàn tác bằng dừng stack riêng và dùng lại lệnh đọc file; giữ dữ liệu đã tải. Không xóa volume hay dữ liệu cũ.

**Quyết định:** Đã duyệt và chạy trên máy phát triển. [Lệnh và kết quả](../reports/flood-watch-v5/README.md).
