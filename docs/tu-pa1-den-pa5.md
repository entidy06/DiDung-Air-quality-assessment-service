# Hiểu DiDung qua 5 PA

**Tình huống xuyên suốt:** 07:00, bạn chuẩn bị đi học ở Thủ Đức. Bạn muốn biết chất lượng không khí hiện tại, xem vài giờ tới và nhận thông báo nếu US AQI đạt 100. Vì sao có lúc màn hình hiện 100 nhưng không có thông báo mới?

Đọc theo hai hướng: theo **5 PA** để biết nhóm đã quyết định gì, rồi theo **một lần sử dụng** để biết đoạn code nào thực hiện quyết định ấy. Các số trang bên dưới tính từ trang bìa PDF. Mốc đối chiếu: [main `a2c2be4`](https://github.com/entidy06/DiDung-Air-quality-assessment-service/tree/a2c2be400be5b7006dfbf18779c1d2314611eb6e), 18/12/2026. Nhánh `feat/flood-ml` tại `ad32a2d` chưa có bản sửa mưa của PR 20 và báo cáo W10 của PR 21.

## 1. Mỗi PA trả lời một câu hỏi

| Đọc | Câu hỏi | Áp dụng cho ngưỡng AQI 100 |
|---|---|---|
| [PA1 – Proposal & Plan](../pa/PA1/10-PA1.pdf), tr. 6–7, 11–15 | Vì sao làm, làm phần nào, ước lượng bao nhiêu? | F01 có nguồn dữ liệu, F05 có tài khoản và cài đặt, F06 có cảnh báo, F07 có nơi xem. WBS 5.3.1 dành 26 giờ cho tài khoản và cảnh báo trong tổng 260 giờ công dự kiến. |
| [PA2 – SRS](../pa/PA2/10-PA2.pdf), tr. 8–13 | Ai làm gì, kết quả nào được chấp nhận? | UC-06 đặt ngưỡng (FR-07), UC-11 đánh giá (FR-08), UC-07 xem và đánh dấu đã đọc (FR-09). AC-F06-01…07 mô tả lúc tạo, chống trùng, đọc và bảo vệ thông báo. |
| [PA3 – Design](../pa/PA3/10-PA3.pdf), tr. 16–19, 40, 97–102 | Lớp nào chịu trách nhiệm? Trường hợp biên xử lý thế nào? | ADR-003 giao lịch gọi cho DB. D-07 quy định độ mới; D-08 thay cách hiểu “mỗi lần cắt ngưỡng” trong PA2 bằng `giá trị ≥ ngưỡng`, tối đa một lần/ngưỡng/ngày Việt Nam. |
| [PA4 – Test Plan](../pa/PA4/10-PA4.pdf), tr. 8, 12–24 | Dùng dữ liệu nào để phát hiện sai? | TC-B-03 thử bằng và vượt ngưỡng; B-04 chạy lại qua nửa đêm; B-05 thử dữ liệu cũ, thiếu, tương lai; B-06 kiểm tra người nhận. PA4 có 34 mã, 18 ca mô tả chi tiết, 19 yêu cầu Must được ánh xạ. |
| [PA5 – Implementation, Testing & Deployment](../pa/PA5/10-PA5.pdf), tr. 6–13 | Trên bản nào hành vi đã được chứng minh? Còn thiếu gì để phát hành? | B-03/04/05 đạt trên dữ liệu kiểm soát. B-06 còn thiếu thao tác hợp lệ giữa hai tài khoản. T-03 thiếu log cron tự chạy. Từng kết luận có phạm vi riêng. |

**Cách đọc mã:** `F` là nhóm tính năng PA1; `FR` là yêu cầu chức năng; `NFR` là tiêu chí chất lượng; `UC` là tình huống sử dụng; `AC` là điều kiện chấp nhận; `ADR` giải thích lựa chọn kiến trúc; `D` là quyết định thiết kế; `TC` là ca kiểm thử. Số không đồng nhất giữa các loại mã. Ví dụ `F06` liên quan `FR-08/09`; `FR-06` lại là xác thực.

Khi tài liệu khác nhau, tìm quyết định được duyệt sau cùng, sau đó so với code và hành vi. Ví dụ [PA4 trên Drive](https://docs.google.com/document/d/1CMeGU2wBpRw5DwQc1rka08P59ONGcgq4y1z0GUK0pM8/edit) chốt `401` cho thao tác trên ID của người khác. PDF PA4 tr. 17 vẫn ghi `401/403`, chờ BA xử lý `404`. PA5 dùng bản Drive và ghi rõ sai khác. [Đặc tả truy vết](specs/2026-12-18-pa1-pa5-traceability.md) nối đủ yêu cầu với kết quả.

## 2. Theo một lần sử dụng từ trình duyệt đến DB

### Đăng nhập và chọn khu vực

1. Mở `/` khi chưa đăng nhập. Các số trên trang giới thiệu do [các hook minh họa](../src/hooks/use-landing-demo.ts) tạo. Muốn kiểm chứng dữ liệu phải vào `/app`.
2. Tại `/auth`, [hook đăng nhập](../src/hooks/use-auth-form.ts) xử lý biểu mẫu. Với OAuth, [callback](../src/app/auth/callback/route.ts) đổi code lấy phiên. [Proxy](../src/proxy.ts) hỗ trợ làm mới phiên. [Trang `/app`](../src/app/app/page.tsx) gọi [getViewer](../src/lib/auth/authorization.ts); khách được chuyển tới `/auth?next=/app`. Chỉ `app_metadata.app_role` bằng `admin` mới cấp quyền quản trị. [Điều hướng](../src/lib/auth-navigation.ts) loại đích ngoài ứng dụng hoặc trái quyền.
3. [DashboardExperience](../src/app/_components/experience/dashboard-experience.tsx) hiển thị các thẻ. [Location store](../src/stores/location-store.ts) tải [danh mục đang hoạt động](../src/app/api/locations/route.ts). Store ưu tiên ID đang chọn hoặc ID đã nhớ, rồi `sai-gon`, rồi mục đầu. Chọn khu vực thay `selectedId` và cố ghi `didung-location` trong trình duyệt.
4. **Chọn** Thủ Đức chỉ thay nơi đang xem. **Lưu** Thủ Đức dùng [useSavedLocations](../src/hooks/use-saved-locations.ts), [API cá nhân](../src/app/api/me/locations/route.ts) và bảng `user_locations`. Danh sách này đi theo tài khoản. Mở thời tiết của khu vực đã lưu có thể giữ nguyên nơi đang xem.

### Vì sao đổi khu vực không cần gọi Open-Meteo từ trình duyệt?

DiDung có hai luồng chạy độc lập. **Luồng ghi** nạp dữ liệu trước. **Luồng đọc** tra lại theo khu vực và thời gian. Khi một thẻ cũ, thao tác “Thử lại” chỉ đọc lại API; độ mới còn phụ thuộc lần đồng bộ gần nhất.

| Phút mỗi giờ theo [migration lịch](../supabase/migrations/20261024045615_set_production_domain_for_cron_jobs.sql) | Handler | Tác dụng |
|---|---|---|
| `:00` | [sync/weather](../src/app/api/sync/weather/route.ts) | Lấy dữ liệu thời tiết, ghi `weather_data`. |
| `:05` | [sync/air-quality-model](../src/app/api/sync/air-quality-model/route.ts) | [Open-Meteo](../src/lib/open-meteo.ts) lấy CAMS theo lô. Kiểm đơn vị, độ dài mảng, thời gian, giá trị. Ghi `air_quality_model` theo cặp khu vực và giờ hiệu lực; khi xác minh được lượt chạy, ghi thêm các mốc tương lai vào `forecasts`. |
| `:10` | [jobs/evaluate-alerts](../src/app/api/jobs/evaluate-alerts/route.ts) | Đọc ngưỡng bật, tìm số liệu đủ điều kiện, ghi `notifications`. |
| `:20` | [sync/advisories](../src/app/api/sync/advisories/route.ts) | Sinh gợi ý qua [9Router](../src/lib/ninerouter.ts), lưu `advisories`. AQI vẫn có thể hiện khi thẻ gợi ý trống. |

PostgreSQL `pg_cron` lên lịch, `pg_net` gửi HTTP. Handler kiểm tra `x-cron-secret` trước khi dùng client quản trị. Bản migration cho biết **lịch dự kiến**. Muốn biết job đã chạy cần đối chiếu log lịch, phản hồi HTTP, `data_sync_log` và các dòng được ghi. Bốn mốc độc lập nên đồng bộ chậm có thể khiến lần đánh giá kế tiếp dùng dữ liệu trước đó.

**Lần theo luồng đọc bằng ba lớp MVVM:**

| Lớp | Mở file nào | Tìm gì khi AQI hiển thị sai? |
|---|---|---|
| View | [AirCard, TrendCard, MapCard](../src/app/_components/experience/dashboard-experience.tsx) | Thẻ nào đang hiện? Nhãn, đơn vị, thời điểm, nút thử lại lấy từ biến nào? |
| ViewModel | [useAirQuality, useAirTrend, useMapSnapshot](../src/hooks/use-environment.ts), [useApiResource](../src/hooks/use-api-resource.ts) | ID có đúng không? URL có đổi theo ID không? Hook hủy yêu cầu cũ, chỉ hiển thị kết quả khớp định danh hiện tại. `404` thành trạng thái trống; `401` yêu cầu đăng nhập lại. |
| Model | [current](../src/app/api/air-quality/current/route.ts), [kiểm phiên](../src/lib/api/require-user.ts), [trình bày số và thời gian](../src/lib/api/presentation.ts) | API xác thực, kiểm UUID, lọc `location_id`, chọn `valid_at ≤ now` mới nhất. Không có dòng thì `404`. Dòng cũ vẫn có thể trả `200` với nhãn cũ ở UI. |

Ví dụ trong [Chromium smoke](../tests/use-case-flows.e2e.ts): Bến Nghé có AQI 62, PM2.5 18,4 µg/m³. Trong ca đổi vùng, phản hồi Bến Nghé đến sau Thủ Đức. Màn hình phải giữ 122 của Thủ Đức. Đây là **fixture** (dữ liệu kiểm soát để lặp lại ca), không dùng để suy ra AQI thực tế hôm nay.

### Ba mốc giờ dễ nhầm

- `valid_at` là giờ giá trị có hiệu lực. Với dự báo, `target_time` là giờ đích. Lịch sử dùng mốc đã qua; [forecast](../src/app/api/air-quality/forecast/route.ts) lấy mốc tương lai.
- `generated_at` trong `forecasts` là lúc khởi tạo lượt CAMS đã xác minh. API gọi mốc này là `issue_time`. Khi chỉ có dữ liệu mô hình tương lai, `issue_time` có thể là `null`.
- `fetched_at` là mốc tải. Dù tải lúc 08:45, nếu mô hình phát hành 08:00, sáu giờ cần xem theo D-07 vẫn là 09:00–14:00. Hiện `useAirTrend` mặc định `aqi`; API mặc định 24 giờ tính từ hiện tại. Đổi sang PM2.5 bằng tay vẫn chưa chứng minh đúng cửa sổ mặc định.

Tương tự, [history](../src/app/api/air-quality/history/route.ts) hỗ trợ `from` và `to`, nhưng hook chỉ truyền `locationId`. Vì vậy API hỗ trợ khoảng tùy chọn trong khi màn hình mới hiển thị 24 giờ. Đây là lý do PA5 ghi hai lỗi riêng D2 và D3.

### Vì sao AQI 100 mà chưa nhận cảnh báo?

Mở [useThresholds và useNotifications](../src/hooks/use-account.ts), [API ngưỡng](../src/app/api/me/thresholds/route.ts), [job đánh giá](../src/app/api/jobs/evaluate-alerts/route.ts), [hộp thư](../src/app/api/me/notifications/route.ts) theo thứ tự. Giả sử ngưỡng đang bật, chỉ số US AQI, đúng khu vực, ngày mới chưa có thông báo:

| Khi job chạy | Kết quả mong đợi | Lý do |
|---|---|---|
| AQI 99 | 0 thông báo | Chưa đạt ngưỡng. |
| AQI 100, vừa đủ 3 giờ | 1 thông báo | Hai biên đều tính cả dấu bằng. |
| Sau đó xuống 80 rồi lên 120 cùng ngày | Không thêm | `dedup_key` ghép ID ngưỡng và ngày UTC+7; ghi trùng được bỏ qua. |
| Sang 00:00 ICT, vẫn 120 và còn mới | Có thể thêm 1 | Đổi ngày lúc 17:00 UTC. Cần một lượt job thực sự chạy. |
| Chỉ có dữ liệu tương lai, thiếu chỉ số hoặc cũ 3 giờ 1 giây | 0 thông báo mới | Không có giá trị hợp lệ trong cửa sổ. |

Đặt ngưỡng không lập tức chạy job. Đánh dấu đã đọc chỉ đổi `is_read`; khóa chống trùng vẫn giữ nguyên. Khi điều tra, kiểm tra đúng tài khoản, khu vực, metric, tuổi dữ liệu, lần job gần nhất và thông báo cùng ngày. Không gửi secret vào trình duyệt để thử job.

## 3. Phần ngập và triều nằm ở đâu?

[W10](https://github.com/entidy06/DiDung-Air-quality-assessment-service/blob/a2c2be4/docs/management/weekly/W10-status.docx) ghi quyết định ngày 15/12 giới hạn ML cho dự báo triều. [PR 19](https://github.com/entidy06/DiDung-Air-quality-assessment-service/pull/19) ngày 16/12 đưa thêm mã xếp hạng đường Trend V7. Phân biệt phạm vi được nhóm chốt, mã đã merge và tính năng đã hoạt động trên máy chủ.

- Dự báo mực nước tại Phú An hoặc Nhà Bè không xác định một đoạn đường cụ thể có ngập. V7 là nghiên cứu xếp hạng, chưa có xác suất ngập đã hiệu chỉnh. Không lấy chỉ số triều để báo cáo chất lượng dự báo PM2.5.
- [useFloodMap](../src/hooks/use-flood-map.ts) phân biệt `off`, `demo`, `local`, `live`. `demo` có dữ liệu minh họa. `local` dùng khi phát triển. `live` cần máy chủ đọc được kho phiên do [chương trình xuất V7](../didung-flood-ml/src/flood_map_v70.py) tạo. [API ngập](../src/app/api/map/flood/route.ts) còn giữ đường đọc dữ liệu V4.1. Đổi biến môi trường không tạo kho phiên.
- Theo [báo cáo V7](reports/flood-watch-v5/release-v70.md), truy vấn Trend lọc từ 30% trước làm tròn, giao diện giới hạn 10 km. `items: []` có thể là phiên hợp lệ không có đoạn qua ngưỡng; `null` có thể do thiếu phiên hoặc kiểm tra tệp thất bại. Cả hai đều không chứng minh đường khô. [PR 20](https://github.com/entidy06/DiDung-Air-quality-assessment-service/pull/20) sửa trường hợp thiếu dữ liệu mưa bị hiện thành `0 mm`.

## 4. Tự chạy và kiểm chứng

1. Dùng Node `^22.13.0` theo [package.json](../package.json), chạy `npm ci`. Nếu cần lặp lại số PA5, dùng bản mã `a2c2be4` trong thư mục sạch. Trên `ad32a2d`, bộ unit thiếu bảy trường hợp hồi quy của PR 20.
2. Để mở app thật, tạo `.env.local` từ [mẫu](../.env.example) nếu chưa có. Dùng Supabase Cloud được cấp quyền; điền URL và publishable key, token công khai Mapbox nếu cần bản đồ. Giữ `NEXT_PUBLIC_FLOOD_MODE=off` cho luồng chính. Khóa quản trị, cron và 9Router chỉ ở máy chủ. Không đưa `.env.local` vào Git. OAuth cần đăng ký callback cho đúng môi trường.
3. Chạy `npm run dev`, mở `http://localhost:3000`. Kiểm khách vào `/app` được chuyển tới `/auth`, đăng nhập, chọn khu vực, xem giờ hiệu lực, lưu khu vực rồi tải lại. Dùng tài khoản QA nếu cần thay đổi dữ liệu. Chạy bản build bằng `npm run build` rồi `npm start` sau khi dừng dev.
4. Muốn kiểm fixture, dùng thư mục sạch tách khỏi môi trường Cloud. Chạy `npx tsc --noEmit`, `npm run lint`, `npm test`, `npm run test:pa4:api`. Cài Chromium bằng `npx playwright install chromium`. Chạy lần lượt `npm run test:e2e` và `npm run test:pa4:web` vì dùng chung cổng 4331/4332. Không dùng lại build trỏ dịch vụ thật. [Cấu hình Playwright](../playwright.config.ts) thiết lập server mô phỏng. Thiếu phiên staging A/B thì ca Cloud bị bỏ qua.
5. So kết quả với [PA5 §3](../pa/PA5/10-PA5.pdf) và [workflow](../.github/workflows/ci.yml). CI chạy typecheck, lint, Vitest, build và Chromium smoke. Hai bộ PA4 riêng, coverage, thử tải, UAT và kiểm tra deployment cần minh chứng riêng.

**Cách làm một thay đổi trong repo:** tìm yêu cầu và AC, lần theo quyết định PA3, xác định TC bị ảnh hưởng rồi đối chiếu code ở cả ba lớp. Theo [quy ước repo](../AGENTS.md), đổi lớn cần spec duyệt trước, UI cần bản vẽ duyệt trước, test mới cần kịch bản được duyệt. Sau khi sửa, ghi SHA, môi trường, kết quả thực tế và PR; chạy lại ca liên quan trên bản tích hợp. Chỉ chốt release khi đủ điều kiện PA4 và có xác nhận của nhóm.

**Nguồn kỹ thuật:** [Next.js: Route Handlers](https://nextjs.org/docs/app/getting-started/route-handlers), [Proxy](https://nextjs.org/docs/app/api-reference/file-conventions/proxy), [biến môi trường](https://nextjs.org/docs/app/guides/environment-variables), [Supabase RLS](https://supabase.com/docs/guides/database/postgres/row-level-security), [Cron](https://supabase.com/docs/guides/cron), [npm ci](https://docs.npmjs.com/cli/v11/commands/npm-ci/), [TypeScript noEmit](https://www.typescriptlang.org/tsconfig/noEmit.html), [Playwright](https://playwright.dev/docs/browsers), [Vitest coverage](https://vitest.dev/guide/coverage).
