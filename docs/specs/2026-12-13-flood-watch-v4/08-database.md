# 08 · Supabase Cloud và migration đề xuất

[Tổng quan](../2026-12-13-flood-watch-v4.md) · V4.1 đã duyệt · **Đã tạo migration trong repo, chưa áp dụng Cloud.**

## Mô hình quan hệ

Mỗi mã đường có nhiều phiên địa điểm. Mỗi lượt chạy đại diện một khoảng hiệu lực với nhiều kết quả, mỗi kết quả tham chiếu phiên địa điểm và các nguồn mưa, triều hoặc cảnh báo được sử dụng. `locations` chỉ liên kết hành chính tùy chọn. Đợt đầu tối đa sáu ứng viên, đọc toàn bộ phạm vi nên chọn GeoJSON trong jsonb. Không cần thêm PostGIS hoặc thay đổi bảng đang dùng.

## DDL dự kiến cho migration có phiên bản

```sql
create table public.flood_sites (
  site_id text not null,
  revision integer not null check (revision > 0),
  location_id uuid references public.locations(id),
  street_name text not null check (btrim(street_name) <> ''),
  display_name text not null,
  from_name text, to_name text,
  geometry jsonb,
  anchor_lon numeric(10,7) check (anchor_lon between -180 and 180),
  anchor_lat numeric(9,7) check (anchor_lat between -90 and 90),
  zone_id text, rain_sensitive boolean, tide_sensitive boolean,
  station_links jsonb not null default '[]'::jsonb,
  evidence jsonb not null,
  reviewed_at timestamptz,
  active boolean not null default false,
  primary key (site_id, revision),
  check (jsonb_typeof(station_links) = 'array'),
  check (not active or (reviewed_at is not null
    and anchor_lon is not null and anchor_lat is not null
    and geometry is not null and coalesce(geometry->>'type','') in ('Point','LineString')
    and coalesce(jsonb_typeof(geometry->'coordinates'),'') = 'array'))
);
create unique index flood_sites_active on public.flood_sites(site_id) where active;

create table public.flood_inputs (
  id uuid primary key default gen_random_uuid(),
  kind text not null check (kind in ('ifs','bulletin','advisory','threshold')),
  source_key text not null,
  issued_at timestamptz not null,
  received_at timestamptz not null default now(),
  valid_from timestamptz not null,
  valid_to timestamptz not null,
  source_url text, sha256 text not null,
  payload jsonb not null,
  unique (kind, source_key, issued_at, sha256),
  check (valid_from < valid_to)
);
create index flood_inputs_lookup on public.flood_inputs(kind, source_key, issued_at desc);

create table public.flood_runs (
  id uuid primary key default gen_random_uuid(),
  horizon text not null check (horizon in ('3h','day')),
  decision_at timestamptz not null,
  valid_from timestamptz not null, valid_to timestamptz not null,
  rules_version text not null, model_sha256 text,
  site_manifest jsonb not null,
  state text not null default 'building'
    check (state in ('building','published','failed','withdrawn')),
  published_at timestamptz,
  unique (decision_at, horizon, valid_from, rules_version),
  check (decision_at <= valid_from),
  check (valid_to - valid_from =
    case when horizon='3h' then interval '3 hours' else interval '24 hours' end),
  check (state <> 'published' or published_at is not null)
);
create index flood_runs_lookup on public.flood_runs(horizon, valid_from, decision_at desc)
  where state = 'published';

create table public.flood_assessments (
  run_id uuid not null references public.flood_runs(id),
  site_id text not null, revision integer not null,
  rain_flag boolean, tide_flag boolean,
  result text not null check (result in ('rain','tide','both','below','unknown','advisory')),
  tide_basis text not null check (tide_basis in ('none','official_peak','ridge_only')),
  detail jsonb not null,
  primary key (run_id, site_id),
  foreign key (site_id, revision) references public.flood_sites(site_id, revision)
);

create table public.flood_assessment_inputs (
  run_id uuid not null, site_id text not null,
  input_id uuid not null references public.flood_inputs(id),
  primary key (run_id, site_id, input_id),
  foreign key (run_id, site_id) references public.flood_assessments(run_id, site_id)
);
```

- Trường boolean cho phép null biểu thị chưa biết. Model kiểm tra cấu trúc GeoJSON, phạm vi TP.HCM cũ, tọa độ neo, đường liên tục và điều kiện ở [01](01-sites.md) trước khi kích hoạt. Khi điều chỉnh địa điểm, đóng phiên cũ và thêm phiên mới trong cùng giao dịch. Không đổi hình học của phiên cũ. Khóa danh mục trong site_manifest gồm mã, revision và số lượng.
- station_links lưu mã trạm, trạng thái xác minh, nguồn và thời hạn. evidence lưu bằng chứng theo tác nhân, nguồn hình học và ngày biết. payload lưu từng giờ IFS, phiên bản tin và các đỉnh hoặc ngưỡng cùng danh sách nguồn lịch sử tùy kind. detail lưu số mm, P90, số giờ, đỉnh gốc, dự đoán V2, chênh, lý do thiếu và căn cứ. Giữ PDF ngoài DB. Không cho phép dữ liệu mô phỏng trong bảng vận hành.
- Trước khi công bố, kiểm tra tập khóa đúng bằng manifest, các tham chiếu và thời điểm khả dụng. Chỉ một tiến trình được quyền hoàn tất phiên bằng cập nhật có điều kiện từ building. Lỗi trước đó có thể tiếp tục theo cùng khóa, phiên published chỉ được thu hồi. Đợt thử chưa tự động xóa lịch sử.

## RLS, quyền truy cập và lịch chạy

```sql
alter table public.flood_sites enable row level security;
alter table public.flood_inputs enable row level security;
alter table public.flood_runs enable row level security;
alter table public.flood_assessments enable row level security;
alter table public.flood_assessment_inputs enable row level security;
revoke all on public.flood_sites, public.flood_inputs, public.flood_runs,
  public.flood_assessments, public.flood_assessment_inputs from public, anon, authenticated, service_role;
grant select, insert on public.flood_sites, public.flood_inputs, public.flood_runs,
  public.flood_assessments, public.flood_assessment_inputs to service_role;
grant update (active) on public.flood_sites to service_role;
grant update (state, published_at) on public.flood_runs to service_role;
```

Không tạo policy đọc trực tiếp phía client. GET xác thực người dùng bằng client phiên trước, sau đó Model dùng admin phía server chỉ đọc danh sách trường đã duyệt theo [09](09-api.md). Chỉ job đã xác thực hoặc công cụ nhập nội bộ được ghi. DDL thu hồi quyền mặc định rộng trước khi cấp quyền giới hạn. Không trả khóa, payload thô hoặc thông tin người rà cho browser.

**Migration lịch riêng, bật sau khi route đã phát hành.** Kế thừa pg_cron, pg_net và Vault có sẵn. Kiểm tra domain triển khai và múi giờ cron trước khi bật. Cả hai mốc phút có cùng giá trị trong UTC và UTC+7. Tên job phải duy nhất, kiểm tra lỗi HTTP và lần công bố gần nhất.

```sql
select cron.schedule('sync-flood-hourly', '2,40 * * * *', $job$
  select net.http_post(
    url := 'https://didung-air-quality.vercel.app/api/sync/flood',
    headers := jsonb_build_object('x-cron-secret',
      (select decrypted_secret from vault.decrypted_secrets where name='cron_secret')),
    body := '{}'::jsonb
  );
$job$);
```

## Triển khai và rollback

1. Duyệt spec rồi mới tạo migration theo thứ tự bảng và quyền → seed danh mục đã rà → route và kiểm tra dữ liệu → lịch riêng → mở lớp bản đồ thử nghiệm. Không thay đổi trực tiếp trên Dashboard.
2. Nếu lỗi, tắt lớp UI và ghi, gỡ riêng job bằng `cron.unschedule('sync-flood-hourly')` nếu tồn tại, thu hồi phiên sai. Giữ dữ liệu để đối chiếu. AQI và thời tiết không phụ thuộc các bảng này.
3. Nếu cần gỡ schema, sao lưu và xác nhận phạm vi xóa rồi dùng migration đảo theo thứ tự flood_assessment_inputs, flood_assessments, flood_runs, flood_inputs, flood_sites. Không xóa locations, Vault, extension hay job khác.

Tham khảo [PostgreSQL CREATE TABLE](https://www.postgresql.org/docs/current/sql-createtable.html), [khóa và ràng buộc](https://www.postgresql.org/docs/current/ddl-constraints.html), [Supabase RLS](https://supabase.com/docs/guides/database/postgres/row-level-security), [quyền Data API](https://supabase.com/docs/guides/database/hardening-data-api), [Cron](https://supabase.com/docs/guides/cron/quickstart) và [pg_net với Vault](https://supabase.com/docs/guides/functions/schedule-functions).
