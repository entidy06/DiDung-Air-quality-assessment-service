# V4.1 · Chạy lại và phát hành

[Kết quả](README.md) · [Thiết kế](../../specs/2026-12-13-flood-watch-v4.md) · [Hợp đồng API](../../specs/2026-12-13-flood-watch-v4/09-api.md)

## Web

Dùng Node 22 theo dự án. Trong cấu hình cục bộ, `NEXT_PUBLIC_FLOOD_MODE=demo` hiển thị dữ liệu minh họa sau khi đăng nhập tại /app#app-map → Nguy cơ ngập. Giữ AQI làm lớp đầu tiên. Nếu thiếu `NEXT_PUBLIC_MAPBOX_TOKEN`, tên đường, khung giờ, tọa độ và nguồn vẫn có trong danh sách. Dùng token công khai đúng domain để hiện nền Mapbox. Khởi động lại dev hoặc build lại khi đổi biến NEXT_PUBLIC. Giá trị off hoặc bỏ trống sẽ ẩn lớp, live chỉ đọc dữ liệu thật. Không có chuyển đổi tự động từ live sang demo.

## Tái lập từ gốc repo

Dùng môi trường Python của phần EDA, pdftotext và kho dữ liệu cục bộ đã chuẩn bị của V2, OSM và hcm_old_3h_v3. Các tệp lớn không nằm trong Git. Xem [hướng dẫn dữ liệu](../../../didung-flood-ml/README.md). Hai lệnh archive chỉ tải phiên chưa có trong bộ nhớ đệm.

```bash
cd didung-flood-ml
.venv/bin/python src/flood_inputs.py prepare
.venv/bin/python src/flood_inputs.py archive 2026-06-02 2026-08-31 --cycles 00
.venv/bin/python src/flood_inputs.py archive 2026-09-01 2026-12-13
cd ..
node --experimental-strip-types scripts/flood-replay.mjs
npx tsc --skipLibCheck --strict --esModuleInterop --resolveJsonModule --target es2020 --module commonjs --outDir didung-flood-ml/reports/flood-watch-v4/compiled src/lib/flood/illustration.ts
node --experimental-strip-types scripts/flood-export.mjs
```

Chi tiết ở `didung-flood-ml/reports/flood-watch-v4/slots.jsonl` và `daily.jsonl`. Hệ số V2 và dấu băm được khóa ở [Model](../../../src/lib/flood/model.ts). Đầu ra demo có giả định riêng, không dùng làm nhãn. Lệnh prepare tái tạo danh mục báo cáo. Thay đổi OSM hoặc liên hệ trạm sau phát hành cần phiên danh mục mới, giữ lại các phiên cũ.

## Phát hành Cloud · Chưa thực hiện

1. Rà dự án liên kết và lịch sử migration trên Supabase Cloud. Dùng luồng [migration chính thức](https://supabase.com/docs/guides/deployment/database-migrations) cho [schema và quyền](../../../supabase/migrations/20261213112000_create_flood_watch.sql), [dữ liệu khởi đầu](../../../supabase/migrations/20261213112100_seed_flood_sites.sql) và [lịch tắt mặc định](../../../supabase/migrations/20261213112200_schedule_flood_watch.sql). Không khởi tạo Supabase local. Chỉ áp dụng trên dự án đích đã kiểm tra. Đối chiếu domain ở migration với domain thực tế trước khi dùng Vault.
2. Cấu hình `SUPABASE_SECRET_KEY` và `CRON_SECRET` ở phía máy chủ. Khớp bí mật với Vault. Giữ lịch tắt. Có thể làm mới kho lịch sử bằng archive với 90 ngày đã kết thúc trước ngày triển khai và cả hai chu kỳ. Tải lịch sử không được làm thay đổi dự báo đã công bố.
3. Kiểm tra và nhập IFS. Lệnh mặc định chỉ xem, thêm `--reviewed` sau khi rà mới ghi. Các hàng này mang cờ historical và chỉ dùng tính phân vị.
4. Mỗi ngày đọc bản tin gốc, rà giờ phát, tên sông, trạm, giờ đỉnh, cao độ và các ô thiếu. Dưới đây là ví dụ trích xuất PDF đã lưu. Khi vận hành, thay đúng tệp, ngày và đường dẫn của phiên thực tế trước khi ghi. Ngày thiếu bản tin không được tự suy ra cấp thấp.

```bash
node --experimental-strip-types scripts/flood-import.mjs ifs
didung-flood-ml/.venv/bin/python didung-flood-ml/src/flood_inputs.py bulletin didung-flood-ml/data/raw/tide/v3/2026-12/HCMC_TVHN_20261213.pdf 2026-12-13 https://www.phongchonglutbaotphcm.gov.vn/phocadownload/2026/12-2026/HCMC_TVHN_20261213.pdf
node --experimental-strip-types scripts/flood-import.mjs bulletin
# Chỉ sau khi kiểm tra dữ liệu và đúng môi trường Cloud
node --env-file=.env.local --experimental-strip-types scripts/flood-import.mjs ifs --reviewed
node --env-file=.env.local --experimental-strip-types scripts/flood-import.mjs bulletin --reviewed
```

5. Bản tin cảnh báo riêng được nhập qua `scripts/flood-import.mjs advisory` theo cách tương tự. Đầu vào là mảng JSON cục bộ ở `didung-flood-ml/reports/flood-watch-v4/advisory.json`. Mỗi phần tử có source_key ổn định, issued_at, valid_from, valid_to mang múi giờ, source_url HTTPS, issuer, area, text, site_ids và withdrawn. Chỉ ghi ID đường nếu bản tin chỉ đích danh. Để mảng rỗng cho tin cấp vùng. Dùng cùng source_key và phiên phát mới khi thay thế hoặc thu hồi.
6. Triển khai server và bật `FLOOD_SYNC_ENABLED=true` khi cấu hình đủ. Kiểm tra POST /api/sync/flood với header x-cron-secret nội bộ. Phút 40 nạp IFS, phút 02 chốt hai khung và ngày mai từ trưa. Job dùng giờ hệ thống, không nhận thời điểm tùy ý từ client. Đối chiếu manifest, giá trị từng giờ, mã băm và GeoJSON của phiên đã công bố bằng tài khoản đăng nhập. Thiếu tín hiệu thì đối chiếu lý do, không bắt buộc có cảnh báo.
7. Chỉ mở live và bật job bằng migration phát hành sau khi xác nhận domain, nguồn, quyền và quyết định tại ít nhất một vị trí đủ điều kiện. Giữ bản tin triều ở cấp trạm khi chưa có liên hệ. Khi cần dừng, tắt lớp, biến đồng bộ và vô hiệu hóa riêng lịch qua migration. Không xóa lịch sử. Xem [phương án hoàn tác](../../specs/2026-12-13-flood-watch-v4/08-database.md).

## Xác minh kỹ thuật

Kiểm tra bằng Node 22.24.0, TypeScript, ESLint và Next build. ESLint bỏ qua thư viện Python trong môi trường ảo và JavaScript do TypeScript xuất tạm cho GeoJSON. Không thêm dependency ứng dụng hoặc bộ test mới. Trước phát hành cần rà cảnh báo bảo mật mà Next.js 16.4.2 in khi build.

Nguồn kỹ thuật đã đối chiếu gồm [Open-Meteo Single Runs](https://open-meteo.com/en/docs/single-runs-api), [GeoJSON](https://www.rfc-editor.org/rfc/rfc7946), [Mapbox](https://docs.mapbox.com/mapbox-gl-js/example/geojson-line/), [React](https://react.dev/reference/react/useEffect), [Next.js](https://nextjs.org/docs/app/getting-started/route-handlers), [Supabase RLS](https://supabase.com/docs/guides/database/postgres/row-level-security), [Supabase JS](https://supabase.com/docs/reference/javascript/upsert), [pg_cron](https://github.com/citusdata/pg_cron), [Node TypeScript](https://nodejs.org/docs/latest-v22.x/api/typescript.html), [pandas](https://pandas.pydata.org/docs/reference/api/pandas.read_parquet.html) và [Requests](https://requests.readthedocs.io/en/latest/user/quickstart/).

## Phát lại 13/12/2026 trên app local

Dùng bộ hệ số Ridge V2 đã khóa, bản tin 09:00 ngày 12/12 và IFS 00 UTC cùng ngày. Mốc chốt là 12:00 ngày 12/12 giờ Việt Nam. Đây là phép suy luận thử ngoài mùa, chỉ dùng để xem dự báo tại hai trạm. Không thay quy tắc vận hành hay gán cảnh báo đường từ số ngoại suy. Giờ phát được dùng làm đại diện cho thời điểm bản tin khả dụng. Dữ liệu được tải hồi cứu.

Từ gốc repo, chạy với Node 22. [Kết quả đã tính](local-2026-12-13.json) đủ cho app. Muốn tính lại, chạy lệnh đầu với kho IFS và PDF cục bộ đã nêu ở trên.

```bash
node --experimental-strip-types scripts/flood-dec13.mjs
NEXT_PUBLIC_FLOOD_MODE=replay-20261213 npm run dev -- --hostname 127.0.0.1 --port 3000
```

Sau khi đăng nhập, mở [bản đồ trong app](http://localhost:3000/app#app-map). Khung mặc định là cả ngày 13/12. Hai khung ngắn bên cạnh thuộc ngày chốt 12/12. Nếu máy chưa cấu hình Mapbox, số tại trạm vẫn hiển thị trong phần trạng thái. Không dùng cờ này cho production. Muốn trở về cấu hình cũ, khởi động lại dev không truyền biến trên.
