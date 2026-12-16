# Nguy cơ ngập · Kế hoạch mở `live` trên Supabase Cloud

**Chỉ thêm mới. Chưa ghi Cloud do thiếu quyền quản lý.** Ngày 14/12/2026, Next.js đọc `NEXT_PUBLIC_FLOOD_MODE=live`. Cùng máy chủ và khóa quản trị đọc được 168 địa điểm, AQI và thời tiết; cả 5 bảng ngập trả HTTP 404 `PGRST205`. Chưa xác nhận lịch sử migration hoặc cấu hình Vercel. Mục tiêu: API đã đăng nhập đọc được phiên V4.1 đúng giờ chốt từ Cloud.

## Kiểm tra chỉ đọc trước khi thêm

Sau khi xác minh dự án liên kết, dùng CLI 3.6.0: đối chiếu `npx supabase@3.6.0 migration list --remote` và `npx supabase@3.6.0 db push --remote --skip-vault --dry-run` với ba migration bên dưới. Giữ `--skip-vault` để tránh cập nhật secret hiện có. Dừng nếu không đọc được danh mục, có migration khác đang chờ hoặc truy vấn sau trả về bất kỳ dòng nào. Đặc biệt, không gọi `cron.schedule` với tên lịch đã có.

```sql
select relname::text as existing_object from pg_class
where relnamespace = 'public'::regnamespace and relname like 'flood\_%' escape '\'
union all
select jobname from cron.job where jobname = 'sync-flood-hourly';
```

Chỉ áp dụng RLS và quyền cho bảng mới. Chỉ chèn bản ghi mới, bỏ qua khóa trùng; không sửa hoặc xóa dữ liệu cũ. Việc bật lịch và chuyển trạng thái phiên dự báo là bước phát hành riêng.

## Dữ liệu đã rà tại máy ngày 14/12

`didung-flood-ml/reports/flood-watch-v4/cloud-inputs-20261214.json` (ngoài Git): 180 bản ghi IFS lịch sử từ 15/09 đến 13/12, đủ 8 khung/ngày cho mỗi chu kỳ 00 và 06 UTC, cùng 2 bản ghi từ [bản tin 08:59 ngày 14/12](https://www.phongchonglutbaotphcm.gov.vn/phocadownload/2026/12-2026/HCMC_TVHN_20261214.pdf). Phú An thiếu một đỉnh ngày 18/12, giữ `incomplete`. Không gán trước `received_at`. SHA-256 của `JSON.stringify` trên mảng đã đọc: `2370b8937433afa788028f287a0c029288ddb9b4bc9cedbe7d330f3009b8ac49`.

Gói này dành cho ngày 14/12, không phải phiên dự báo live. Nếu ngày triển khai thay đổi, rà lại cửa sổ 90 ngày và bản tin mới. Lệnh `flood-import.mjs bulletin` đọc `bulletin.json` riêng, không tự đọc gói này.

## Các bước và điều kiện dừng

1. Đối chiếu project ref với URL ứng dụng, lịch sử migration, bảng trong `public`, quyền và schema cache REST. Không chạy migration nếu không xác nhận được dự án đích. Nếu bảng đã tồn tại, kiểm tra cache và quyền trước; không tạo lại. Rà danh sách thay đổi bằng dry run, dừng nếu còn migration ngoài phạm vi.
2. Nếu thiếu, dùng đúng [DDL, khóa ngoại, chỉ mục và RLS](../../supabase/migrations/20261213112000_create_flood_watch.sql), [seed 6 hồ sơ, 3 active](../../supabase/migrations/20261213112100_seed_flood_sites.sql) và [lịch tắt mặc định](../../supabase/migrations/20261213112200_schedule_flood_watch.sql) theo [spec DB đã duyệt](2026-12-13-flood-watch-v4/08-database.md). Kiểm lại 5 bảng qua kết nối quản trị, chặn truy cập trực tiếp từ client. Không chuyển 19 hồ sơ local, các revision nghiên cứu, trọng số V5.3 hay sửa UI trong đợt này.
3. Làm theo [quy trình phát hành](../reports/flood-watch-v4/operations.md): rà và nạp lịch sử IFS 90 ngày cho hai chu kỳ cùng bản tin trạm còn hiệu lực. Đối chiếu domain thực tế, Vault và biến server trên môi trường chạy job. Bật `FLOOD_SYNC_ENABLED=true` ở đó khi nguồn và quyền đã đạt. Không đưa khóa vào client hoặc Git.
4. Chạy đồng bộ có xác thực trước giờ chốt để nhận IFS, rồi sau chốt để xuất bản. Không lùi giờ nhận. Đối chiếu `flood_runs.state=published`, cửa sổ, `rules_version=4.1`, số đánh giá, nguồn và `GET /api/map/flood` qua tài khoản đăng nhập. Phân biệt `partial` với lỗi đọc và không suy đường khô. Khi đạt điều kiện phát hành, bật riêng lịch `sync-flood-hourly` phút 40 và 02 qua migration mới được duyệt.

## Tác động và hoàn tác

Phát sinh ghi dữ liệu Cloud và gọi Open-Meteo. Thiếu lịch sử, bản tin hoặc liên hệ trạm có thể khiến điểm chưa xác định dù API hoạt động. Dừng bằng cách tắt biến đồng bộ, vô hiệu riêng lịch qua migration, ẩn lớp nếu cần; giữ lịch sử và các bảng khác. Câu hỏi mở: dự án Cloud đã áp dụng tới migration nào, domain nào nhận cron, ai rà bản tin mỗi ngày?

Nguồn: [PostgREST PGRST205](https://docs.postgrest.org/en/stable/references/errors.html#pgrst205), [Supabase migrations](https://supabase.com/docs/guides/deployment/database-migrations), [Next.js env](https://nextjs.org/docs/app/guides/environment-variables).
