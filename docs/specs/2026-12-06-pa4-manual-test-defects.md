# Spec: Khắc phục các lỗi phát hiện từ mô phỏng kiểm thử tay PA4

**Ngày tạo:** 06/12/2026  
**Nhánh làm việc:** `fix/pa4-saved-location-blockers` (dựa trên HEAD `887c718` + các thay đổi PA4 đang mở)  
**Trạng thái:** Đã triển khai & kiểm chứng (06/12/2026) — cập nhật cận trên ngưỡng `3000` và ghi nhận kết quả kiểm thử toàn bộ.

---

## 1. Bối cảnh & Mục tiêu

Trong lượt mô phỏng kiểm thử tay ngày 06/12/2026 trên bản build production local (`http://localhost:3000`) kết nối Supabase Cloud dùng chung, các ca sau **chưa đạt `PASS`**:

| Mã TC | Trạng thái | Vấn đề quan sát được |
|---|---|---|
| **TC-NFR-01** | **FAIL** | 1. **4 cặp màu chữ/nền dưới chuẩn WCAG 2.1 AA (≥ 4.5:1 cho chữ thường):**<br>   - `.exp-primary`, `.exp-sidebar nav a.current`, `.exp-segmented button[aria-pressed="true"]`: `#FCECD8` trên `#597928` = **4.33:1**.<br>   - `.exp-aqi-pill` mặc định/`good` (`"tốt"`): `#6E3511` trên `#91AC67` = **3.81:1**.<br>   - `.exp-orange` (`"Thêm ngưỡng"`) & `.exp-aqi-pill[data-level="sensitive"]` (`"nhạy cảm"`): `#6E3511` trên `#EF6905` = **3.07:1**.<br>   - `input::placeholder` (mặc định trình duyệt ~50% opacity `#6E3511` trên `#FCECD8`): **2.50:1**.<br>2. **Tràn ngang trên `/app` của tài khoản A** tại cả `390×844` và `1440×900` (`834.14px` bề ngang) do một giá trị ngưỡng rất dài có sẵn (`129.384.712.398.472.130.000.000.000.000.000.000.000.000.000.000.000.000`) trong `#app-thresholds` không xuống dòng; đồng thời form & API `/api/me/thresholds` chưa chặn cận trên và bước thập phân ở tầng Model (liên quan ghi chú `TC-06-04` trong `remaining-cases.md`).<br>3. **Lỗi nhỏ bàn phím trên `/auth`:** khi đang ở chế độ `"Tạo tài khoản"`, nhấn `Enter`/`Space` trên nút chuyển về `"Đăng nhập"` chưa chuyển chế độ ổn định như click chuột. |
| **TC-08-08** | **PARTIAL** | Dữ liệu thật trên Cloud cho `An Đông` có `fetched_at` từ `2026-12-05T00:05:07Z` (AQ) / `00:00:10Z` (Weather), và thẻ `Lời gợi ý` hiển thị dữ liệu cũ `01:00 17/11/2026 · UTC+7` nhưng chưa gắn nhãn `"· Dữ liệu cũ"` khi quá 3 giờ (khác với `AirCard` & `WeatherCard` theo PA3 D-07). Ngoài ra, chưa đọc được trực tiếp `data_sync_log` và `cron.job_run_details` do không có quyền dashboard Supabase. |
| **TC-09-02** | **BLOCKED (Mapbox thật)** | `NEXT_PUBLIC_MAPBOX_TOKEN` trong `.env.local` đang rỗng (`length = 0`), nên `#app-map` hiển thị thông báo dự phòng `"Chưa cấu hình token Mapbox..."` thay vì tile bản đồ và popup marker thật. |
| **TC-NFR-04** | **Mô phỏng UX** | Đã đo thời gian chuyển khu vực trên trình duyệt (lần đầu `An Đông`: `6,251ms`, lần sau `Bình Thạnh`: `729ms` AQI/Weather, `1,227ms` biểu đồ), nhưng nghiệm thu UAT chính thức theo PA2 vẫn cần 5 người dùng thật bấm giờ độc lập. |

**Mục tiêu:** Khắc phục toàn bộ lỗi thuộc phạm vi code (`TC-NFR-01`, cận ngưỡng `TC-06-04`/`TC-NFR-01`, nhãn cũ của `AdviceCard` cho `TC-08-08`/D-07, ổn định chuyển chế độ `/auth`) tuân thủ `design.md` và kiến trúc MVVM (`AGENTS.md §3`), đồng thời làm rõ các hạng mục phụ thuộc cấu hình/vận hành bên ngoài.

---

## 2. Phạm vi & Ngoài phạm vi

### Trong phạm vi (sẽ triển khai sau khi được duyệt)
1. Sửa 4 cặp màu không đạt tương phản WCAG 2.1 AA trong `src/app/experience.css` và `src/app/_components/experience/dashboard-experience.tsx` **chỉ dùng các token có sẵn trong [design.md](../../design.md)** (không thêm hex màu mới).
2. Sửa tràn ngang trên thẻ `#app-thresholds` bằng CSS bọc dòng và bổ sung kiểm tra biên (`0 < value <= 3000`, số nguyên cho `aqi`, bước `0.1` cho `pm25`) ở cả 3 lớp View, ViewModel (`useThresholds`), và Model (`POST`/`PATCH /api/me/thresholds`).
3. Ổn định thao tác bàn phím `Enter`/`Space` cho nút chuyển chế độ `"Đăng nhập"` / `"Tạo tài khoản"` trên `src/app/_components/live/login-form.tsx`.
4. Bổ sung `adviceStale: isOld(advice.data?.valid_at)` trong `useWeather()` (`src/hooks/use-environment.ts`) và hiển thị `"· Dữ liệu cũ"` trong `AdviceCard` khi quá 3 giờ (đồng bộ với `AirCard` và `WeatherCard`).
5. *(Tùy chọn vận hành nếu người dùng đồng ý)*: Kích hoạt thủ công 1 lượt `POST /api/sync/weather`, `POST /api/sync/air-quality-model`, `POST /api/sync/advisories` bằng `CRON_SECRET` trong `.env.local` để làm mới dữ liệu Cloud và điền `forecasts.generated_at` (`issue_time` cho `TC-09-03`).

### Ngoài phạm vi
- **Không** thay đổi schema DB (bảng, cột, index, RLS, `pg_cron` migration).
- **Không** tự tạo hoặc giả lập `NEXT_PUBLIC_MAPBOX_TOKEN`; `TC-09-02` bản đồ thật chỉ mở khóa khi có token Mapbox hợp lệ (`pk.eyJ...`).
- **Không** tự bịa kết quả UAT 5 người thật cho `TC-NFR-04` hay giả lập quyền dashboard Supabase để đọc `cron.job_run_details` (`TC-08-08`).
- **Không** thêm file test mới nếu chưa được duyệt riêng (`AGENTS.md §7`).

---

## 3. Thiết kế chi tiết

### 3.1. Sửa tương phản màu WCAG 2.1 AA (`TC-NFR-01`, tuân thủ `design.md`)

Toàn bộ token giữ nguyên theo `design.md`: `--cream: #FCECD8`, `--brown: #6E3511`, `--olive: #597928`, `--forest: #486C2F`, `--sage: #91AC67`, `--butter: #F1E5A1`, `--orange: #EF6905`, `--crimson: #8B2626`, `--neu-light: #FFF9F0`.

| Thành phần UI | Trước sửa | Sau sửa (dùng token `design.md`) | Tỷ lệ tương phản mới |
|---|---|---|---|
| `.exp-primary`, `.exp-sidebar nav a.current`, `.exp-segmented button[aria-pressed="true"]` | `#FCECD8` (`--cream`) trên `#597928` (`--olive`) → **4.33:1** | `#FFF9F0` (`--neu-light`) trên `#597928` (`--olive`), hover `--forest` (khớp `.button.primary` ở `globals.css`) | **4.79:1** (hover **5.80:1**) |
| `.exp-aqi-pill` mặc định (`"tốt"`) | `#6E3511` trên `#91AC67` (`--sage`) → **3.81:1** | `#FFF9F0` (`--neu-light`) trên `#597928` (`--olive`, đúng quy định `"tốt olive"` ở `design.md §3`) | **4.79:1** |
| `.exp-aqi-pill[data-level="moderate"]` (`"trung bình"`) | `#6E3511` trên `#F1E5A1` (`--butter`) → **7.55:1** | Giữ nguyên | **7.55:1** |
| `.exp-aqi-pill[data-level="sensitive"]` (`"nhạy cảm"`) | `#6E3511` trên `#EF6905` (`--orange`) → **3.07:1** | Nền `color-mix(in srgb, var(--orange) 22%, var(--cream))`, chữ `var(--brown)` + chấm chỉ dấu `::before { content: "● "; color: var(--orange); }` | **6.68:1** (≥ 4.5:1, không phụ thuộc mỗi màu) |
| `.exp-aqi-pill[data-level="unhealthy"]` (`"xấu"`) | `#FCECD8` trên `#8B2626` (`--crimson`) → **7.54:1** | Giữ nguyên | **7.54:1** |
| Nút `"Thêm ngưỡng"` trong `ThresholdCard` | Dùng `.exp-orange` (`#6E3511` trên `#EF6905`) → **3.07:1** | Đổi sang `.exp-primary` (`#FFF9F0` trên `#597928`, thống nhất với `SavedLocationsCard`) | **4.79:1** |
| `input::placeholder` (`.exp-field`, `.exp-threshold-form`) | Mặc định trình duyệt (~0.5 opacity) → **2.50:1** | `color: var(--brown); opacity: 0.8;` | **5.03:1** |

File thay đổi: `src/app/experience.css`, `src/app/_components/experience/dashboard-experience.tsx`.

### 3.2. Sửa tràn ngang & kiểm tra biên ngưỡng (`TC-NFR-01`, `TC-06-04`)

Theo kiến trúc MVVM (`AGENTS.md §3`):
- **View (`src/app/experience.css`, `src/app/_components/experience/dashboard-experience.tsx`)**:
  - `.exp-threshold-list li > b { min-width: 0; max-width: 100%; overflow-wrap: anywhere; }` để giá trị số dài (bao gồm dữ liệu cũ có sẵn trên DB) tự xuống dòng trong thẻ ở cả `390px` và `1440px`.
  - Ô nhập ngưỡng `<input type="number" ... max={3000} />`.
- **ViewModel (`src/hooks/use-account.ts`)**:
  - Trong `useThresholds.save`: kiểm tra thêm `parsed > 3000`, báo lỗi `"Nhập số dương hợp lệ (tối đa 3.000): AQI là số nguyên, PM2.5 theo bước 0,1."` nếu vượt quá.
- **Model (`src/app/api/me/thresholds/route.ts`, `src/app/api/me/thresholds/[id]/route.ts`)**:
  - Hàm kiểm tra `isValidThreshold(metric, value)`: `typeof value === "number" && Number.isFinite(value) && value > 0 && value <= 3000`, `metric === "aqi"` bắt buộc `Number.isInteger(value)`, `metric === "pm25"` bắt buộc `Math.abs(value * 10 - Math.round(value * 10)) <= 1e-7`.
  - Trả HTTP `400` khi dữ liệu sai biên. Với `PATCH`: nếu `threshold_value` là số không nguyên (có phần thập phân), đọc `metric` hiện tại của bản ghi `(id, user_id)` để chặn số thập phân nếu `metric === "aqi"` mà vẫn giữ nguyên hành vi 1 query khi cập nhật số nguyên hoặc `is_active`.

### 3.3. Ổn định nút chuyển chế độ `/auth` bằng bàn phím (`TC-NFR-01`)

- **View (`src/app/_components/live/login-form.tsx`)**:
  - Giữ ổn định `key="auth-mode-switch"` cho nút `<button type="button">` ở `.exp-auth-switch` và đảm bảo handler chuyển chế độ không làm mất khả năng kích hoạt lại bằng `Enter`/`Space` khi chuyển qua lại giữa `"Đăng nhập"` và `"Tạo tài khoản"`.

### 3.4. Nhãn dữ liệu cũ cho `AdviceCard` (`TC-08-08` / PA3 D-07)

- **ViewModel (`src/hooks/use-environment.ts`)**:
  - `useWeather()` trả thêm `adviceStale: isOld(advice.data?.valid_at)`.
- **View (`src/app/_components/experience/dashboard-experience.tsx`)**:
  - `AdviceCard` hiển thị `Hiệu lực {vm.adviceTime}{vm.adviceStale && " · Dữ liệu cũ"} · AI: {vm.advice.data.model}. Gợi ý tổng quát, không thay thế tư vấn y tế.` (khớp quy ước `AirCard` & `WeatherCard`).

### 3.5. Tương thích DB & Rollback

- **DDL / Migration:** Không có thay đổi schema DB hay migration.
- **Rollback:** `git checkout -- <các file TS/CSS đã sửa>`.

---

## 4. Tác động & Rủi ro

- **Tác động lên test tự động hiện có:**
  - `TC-06-03` trong `tests/service-flows.test.ts` chỉ kiểm thiếu field / sai `metric` / sai kiểu string; `TC-06-04` trong `tests/requirements.pa4-web.ts` kiểm `0`, `-1`, `10.5`, `1`, `-0.1`, `0.15`, `0.1` — tất cả đều tương thích với cận `0 < value <= 3000`.
  - `TC-13-01` / `TC-13-02` / `TC-NFR-02` không bị ảnh hưởng bởi màu sắc mới hay nhãn `· Dữ liệu cũ` trên `AdviceCard`.
- **Rủi ro:**
  - Nếu có người dùng thật đã lưu ngưỡng `> 3000` (như bản ghi `1.29e53` trên tài khoản A), bản ghi đó vẫn hiển thị và xuống dòng an toàn nhờ CSS, nhưng không tạo/sửa sang giá trị `> 3000` được nữa.
  - Dùng `color-mix(in srgb, var(--orange) 22%, var(--cream))` được hỗ trợ rộng rãi trên Chromium/Firefox/Safari hiện đại (có thể kiểm trực tiếp trên Chromium qua Playwright).

---

## 5. Quyết định đã chốt (06/12/2026)

1. **Duyệt spec và bản vẽ UI:** Người dùng đã duyệt spec này cùng bản vẽ [2026-12-06-nfr01-contrast-overflow-preview.html](../design/2026-12-06-nfr01-contrast-overflow-preview.html).
2. **Ngưỡng cảnh báo:** Chốt cận trên **`3000`** (cho cả US AQI và PM2.5) và đã xóa bản ghi ngưỡng thử `id=9` (`1.2938471239847213e+53`) trên tài khoản QA A.
3. **Bản đồ `TC-09-02`:** Giữ nguyên stack `mapbox-gl` hiện tại (vì production đang dùng và tạo token Mapbox miễn phí yêu cầu thẻ thanh toán); chỉ giả lập style Mapbox cục bộ để kiểm chứng marker/popup và giữ nguyên `TC-03-04`.
4. **Đồng bộ dữ liệu Cloud:** Đồng ý chạy 1 lượt gọi thủ công `/api/sync/weather`, `/api/sync/air-quality-model`, `/api/sync/advisories` bằng `CRON_SECRET`.

---

## 6. Kết quả triển khai và kiểm chứng (06/12/2026)

### Các file đã chỉnh sửa
- **View & CSS:** `src/app/experience.css`, `src/app/_components/experience/dashboard-experience.tsx`, `src/app/_components/live/login-form.tsx`
- **ViewModel:** `src/hooks/use-account.ts`, `src/hooks/use-environment.ts`
- **Model (API):** `src/app/api/me/thresholds/route.ts`, `src/app/api/me/thresholds/[id]/route.ts`

### Kiểm thử tự động (sau chỉnh sửa cuối)
- `npx tsc --noEmit` & `npm run lint`: **PASS** (0 lỗi).
- `npm run build`: **PASS** (Next.js `16.4.2`, tiếp tục sau cảnh báo bảo mật).
- `npm test` (Unit & API hồi quy): **73/73 PASS** (`presentation.test.ts` 22, `service-flows.test.ts` 51).
- `npm run test:pa4:api`: **13/13 PASS** (`requirements.pa4-api.ts`); chạy riêng `TC-NFR-05` trên Supabase Cloud dùng chung: **1/1 PASS** (`account-isolation.pa4-api.ts`, 3.66s).
- `npm run test:e2e`: **31/31 PASS** (17.8s, gồm `TC-03-04` và `TC-NFR-02`).
- `npm run test:pa4:web`: **12/12 PASS** (9.9s, toàn bộ 12 ca web Must; 3 ca `@optional` tách riêng theo `grepInvert`).

### Kiểm thử tay & mô phỏng (production local + Supabase Cloud)
- **`TC-NFR-01` (PASS sau khi sửa):**
  - Tương phản WCAG 2.1 AA đạt ≥ **4.79:1** cho các cặp đã sửa (nút chính / nav đang chọn / segmented đang bật / pill `"tốt"` `4.79:1`, pill `"nhạy cảm"` `6.68:1`, placeholder `5.03:1`).
  - Tràn ngang ở `1440×900` và `390×844`: **0 tràn ngang** trên `/`, `/auth` và `/app` (tài khoản A và B).
  - Bàn phím `/auth`: `Tab` + `Enter` + `Space` chuyển qua lại giữa `"Đăng nhập"` và `"Tạo tài khoản"` ổn định.
  - Biên ngưỡng: nhập `3001` bị chặn phía client (0 request gửi đi), API cũng từ chối `> 3000`.
- **`TC-11-07` (PASS):** `/notifications` redirect `/app#app-notifications`; tài khoản A đánh dấu đã đọc (`8 → 7 chưa đọc`), tải lại trang vẫn giữ `Đã đọc`; tài khoản B chỉ thấy thông báo QA của B (`QA TC-NFR-05`).
- **`TC-09-03` (PASS end-to-end):** Sau khi đồng bộ dữ liệu thật vào bảng `forecasts`, biểu đồ `Dự báo` hiển thị riêng **`Phát hành lúc 19:00 05/12/2026 · UTC+7`** tách khỏi `Tải lúc 07:05 06/12/2026 · UTC+7`.
- **`TC-NFR-03` (PASS mô phỏng):** 3 đợt × 50 request đồng thời từ server local tới Supabase Cloud, lỗi **0.0%**: `/api/air-quality/current` có P95 `1212.5 / 936.3 / 1437.9 ms`; `/api/map/snapshot` có P95 `1710.3 / 1645.8 / 1186.5 ms` (đều ≤ 2000ms).
- **`TC-09-02` (PASS giả lập style Mapbox):** Dev server tạm dùng token `pk.` giả lập inline + Playwright intercept `*.mapbox.com` (style JSON `version: 8`) với dữ liệu `/api/map/snapshot` thật: render đủ **168 marker**, `NavigationControl`, popup hiển thị tên khu vực / `US AQI 76` / `PM2.5 21,7 µg/m³` / `17:00 06/12/2026 · UTC+7`, bấm `"Chọn khu vực"` đổi sang `Đức Nhuận` thành công, 0 console error.
- **`TC-08-08` (PARTIAL):** `/api/sync/weather` → **HTTP 200** (`8064` bản ghi), `/api/sync/air-quality-model` → **HTTP 200** (`8064` bản ghi + `forecasts`). Riêng `/api/sync/advisories` → **HTTP 500** (`"9Router lỗi 401: API key required for remote API access"`); `AdviceCard` hiển thị đúng nhãn `· Dữ liệu cũ` cho mốc `17/11/2026`. Chưa đọc được `cron.job_run_details` do không có quyền dashboard Supabase.
- **`TC-NFR-04` (Chờ UAT người thật):** Đã mô phỏng thao tác trên trình duyệt (`729ms` AQI/Weather, `1,227ms` biểu đồ ở lần đổi warm; `6,251ms` ở lần đổi đầu); nghiệm thu chính thức vẫn cần 5 người dùng thật bấm giờ.
