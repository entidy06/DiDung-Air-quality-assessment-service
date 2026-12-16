# DiDung · Bàn giao kiểm thử PA4 → PA5

**Cập nhật 06/12/2026, giờ Việt Nam.** Tài liệu này đủ để người tiếp nhận bắt đầu lại từ repo, đối chiếu tiến độ kiểm thử và biết bước tiếp theo. DiDung là đồ án HCMUS Team 10 về chất lượng không khí và thời tiết tại TP.HCM. PA4 nộp kế hoạch và thiết kế kiểm thử. PA5 bàn giao sản phẩm hoạt động, kết quả kiểm thử và minh chứng triển khai. [README dự án](../../README.md) · [Epic PA4](https://ntdat2428.atlassian.net/browse/DID-23) · [Epic PA5](https://ntdat2428.atlassian.net/browse/DID-24)

## 1. Bắt đầu phiên mới

1. Mở repo `DiDung-Air-quality-assessment-service`, đọc [AGENTS.md](../../AGENTS.md), rồi chạy `git status --short --branch`, `git log -5 --oneline` và `git diff --stat`. Đọc diff liên quan trước khi sửa. Tại mốc 06/12, nhánh `fix/pa4-saved-location-blockers` đã gộp phần sửa của đồng đội tại `e4c3a85` cùng các commit hoàn thiện D-07, 4 hạng mục UI, sửa lỗi kiểm thử tay (`TC-NFR-01`/`TC-06-04`/`AdviceCard`) và bộ tài liệu kiểm thử PA4, còn `origin/main` là `a255879`. Working tree chỉ giữ lại một số file tạm không đưa vào git (`tmp/visualizations/`, `pa/PA4/PA4-Bang-loi-va-ca-bi-chan.docx`).
2. Nếu mục tiêu là **viết PA4**, có thể bắt đầu ngay từ [bảng nội dung PA4](#4-viết-bản-nộp-pa4) và làm song song với sửa code. Nếu mục tiêu là **tiếp tục sửa và kiểm thử**, bắt đầu từ [thứ tự xử lý](#6-thứ-tự-xử-lý-và-chuyển-sang-pa5).
3. Với ca đã có trong kế hoạch, dùng mã `TC-…` để tìm đặc tả, tên test và bằng chứng. Giữ cùng mã từ PA4 sang PA5. Khi chạy lại, ghi mã TC, commit hoặc trạng thái working tree, môi trường, kết quả và đường dẫn bằng chứng.
4. Tuân thủ các điểm duyệt của repo. Thay đổi UI cần xác nhận bản vẽ trước. Thay đổi lớn liên quan schema, kiến trúc, auth, nguồn dữ liệu hoặc stack cần spec được duyệt. Khi cần thêm hoặc thay kịch bản tự động, áp dụng quy tắc về test trong AGENTS.md. Giữ View, ViewModel và Model đúng ranh giới MVVM. [Quy tắc repo](../../AGENTS.md)

## 2. Nguồn và phạm vi kiểm thử

| Nguồn | Dùng cho |
|---|---|
| [PA2 SRS](../../pa/PA2/10-PA2.pdf) | Nguồn FR, NFR, UC, business rule và acceptance criteria. Đọc §5–7 và RTM §9. |
| [PA3 Software Design](../../pa/PA3/10-PA3.pdf) · [Đặc tả màn hình](../design/pa3/screen-specifications.md) | Bố cục, luồng và các quyết định cập nhật SRS. Đọc PA3 §4.3, §6 và §8 trước khi lấy kỳ vọng cho đồng bộ, dự báo, cảnh báo và UI. |
| [Đặc tả kiểm thử](../specs/2026-12-03-pa4-use-case-testing/spec.md) · [Danh mục test case](../specs/2026-12-03-pa4-use-case-testing/test-cases.md) | Phạm vi, ma trận `UC → FR/AC → TC` và 69 đặc tả, gồm 64 ca theo use case Must và 5 ca NFR. |
| [Kế hoạch chạy](../specs/2026-12-03-pa4-use-case-testing/plan.md) · [Đầu việc kiểm thử](../specs/2026-12-03-pa4-use-case-testing/tasks.md) | Các tầng test, fixture và tiền đề cho CI, Supabase Cloud, kiểm tay và UAT. Các mục đánh dấu trong tài liệu được đối chiếu theo lần chạy và phiên bản code tương ứng. |
| [Biên bản kiểm ban đầu](../specs/2026-12-03-pa4-use-case-testing/remaining-cases.md) · [Sổ lỗi](../specs/2026-12-03-pa4-use-case-testing/defects.md) · [Báo cáo login](login/login-test-report.md) | Bằng chứng nội bộ. Dùng SHA và môi trường của từng lần chạy khi trích kết quả vì các tài liệu này ghi nhận nhiều baseline khác nhau. |
| [Spec sửa lỗi kiểm thử tay 06/12](../specs/2026-12-06-pa4-manual-test-defects.md) · [Bản vẽ sửa lỗi TC-NFR-01](../design/2026-12-06-nfr01-contrast-overflow-preview.html) | Spec đã duyệt, quyết định cận ngưỡng `3000`, giữ `mapbox-gl` và kết quả kiểm chứng ngày 06/12/2026. |
| [Epic và backlog PA4](https://ntdat2428.atlassian.net/browse/DID-23) | Phân công, tiêu chí bàn giao và hạn nội bộ. Bỏ qua các task weekly report khi soạn PA4. |

- **Must** gồm 11 FR (`FR-01–FR-10`, `FR-14`) và 12 UC (`UC-01–UC-11`, `UC-15`). `FR-14 → UC-15 → SCR-01` là luồng trang giới thiệu công khai. PA3 bổ sung liên kết này cho RTM. Truy vết các NFR liên quan từ `NFR-01` đến `NFR-08`.
- **D-06** dùng bốn nhóm hiển thị US AQI `0–50 / 51–100 / 101–150 / 151+`, giữ giá trị AQI gốc. **D-07** dùng mốc quá 3 giờ để đánh dấu dữ liệu cũ, dự báo PM2.5 trong 1–6 giờ và chỉ ghi thời điểm phát hành sau khi xác minh lượt chạy CAMS. Giờ dự báo bổ sung có thể hiện diện. **D-08** kích hoạt khi dữ liệu hợp lệ, còn hạn và giá trị **≥** ngưỡng. Giới hạn một thông báo mỗi ngưỡng mỗi ngày lịch Việt Nam (UTC+7). Dùng các kỳ vọng này khi PA2 và PA3 có cách diễn đạt khác nhau. [PA3, §8](../../pa/PA3/10-PA3.pdf)
- Dữ liệu CI chuẩn gồm đồng hồ cố định T0, tài khoản A/B/C/ADM và khu vực L1–L4. Một mã TC có thể có nhiều biến thể và chạy ở nhiều lớp. **69** là số đặc tả trong danh mục, còn số lượt của Vitest/Playwright là số test đã thực thi trong từng suite. [Fixture và danh mục](../specs/2026-12-03-pa4-use-case-testing/test-cases.md#dữ-liệu-dùng-chung)

## 3. Đã làm và đã xác minh

| Hạng mục | Trạng thái tại mốc bàn giao |
|---|---|
| Thiết kế kiểm thử | Đã có phạm vi, kế hoạch, 69 đặc tả, fixture và ma trận nháp. Bản nộp PA4 và ma trận đã review chưa có trong `origin/main`. |
| Quản lý khu vực đã lưu | Hai commit `14c79b3` và `887c718` trên nhánh tính năng có CRUD, xem thời tiết theo khu vực đã lưu và test dùng fixture chung. Các biến thể web của UC-05 trong lần chạy gần nhất đã đạt. Kiểm cách ly bằng fixture và kiểm RLS thật bằng tài khoản Cloud là hai phép kiểm riêng. |
| Hồi quy local | Lần chạy lại 06/12 trên working tree tại HEAD `887c718`: `tsc`, `lint` và `npm run build` đạt, **73/73 lượt Unit/API** đạt, **31/31 lượt Chromium smoke** (`npm run test:e2e`) đạt. [Ghi nhận smoke](../specs/2026-12-03-pa4-use-case-testing/tasks.md#phạm-vi-đã-nối-vào-ci) |
| Suite PA4 | Ngày 06/12: **13/13 API** đạt + **`TC-NFR-05` 1/1 PASS** trên Supabase Cloud dùng chung (2 tài khoản QA A/B); **12/12 Web Must** đạt (gồm `TC-02-02`, `TC-07-05`, `TC-09-03`, `TC-10-04`; 3 ca `@optional` tách riêng bằng `grepInvert`). |
| D-07 & Sửa lỗi API | `TC-08-03`, `TC-08-09`, `TC-11-04` đạt. `TC-08-07` & `TC-09-03` đã nối `fetchAirQualitySnapshot` + lưu `forecasts.generated_at` + trả `issue_time` tách biệt `fetched_at`; đã xác minh end-to-end trên dữ liệu Cloud thật (`Phát hành lúc 19:00 05/12/2026 · UTC+7`). |
| Kiểm thử tay & mô phỏng 06/12 | • `TC-NFR-01` (PASS sau sửa): tương phản các cặp đã sửa ≥ `4.79:1`, **0 tràn ngang** ở `390×844` & `1440×900`, bàn phím `/auth` ổn định, siết biên ngưỡng `0 < value <= 3000` (View/ViewModel/Model).<br>• `TC-11-07` (PASS): `/notifications` → `/app#app-notifications`, đánh dấu đã đọc (`8 → 7`) bền vững sau reload, tài khoản B chỉ thấy notice của B.<br>• `TC-NFR-03` (PASS mô phỏng local→Cloud, 3×50, lỗi 0%): `current` P95 ≤ `1437.9ms`, `map/snapshot` P95 ≤ `1710.3ms`.<br>• `TC-09-02` (PASS giả lập style Mapbox): giữ nguyên `mapbox-gl` & `TC-03-04`; giả lập token `pk.` + style JSON `version: 8` render đủ 168 marker, popup `US AQI`/`PM2.5`/`UTC+7` & `"Chọn khu vực"`.<br>• `TC-08-08` (PARTIAL): chạy tay `weather` & `air-quality-model` đạt HTTP 200 (`8064` dòng), `advisories` lỗi 500 (`9Router 401` remote key), `AdviceCard` hiển thị nhãn `· Dữ liệu cũ`; chưa đọc được `cron.job_run_details` (không có quyền dashboard). |
| Cấu hình CI | Working tree có workflow typecheck, lint, Unit/API, build và Chromium smoke với fixture. Chưa xác nhận lượt GitHub Actions của diff này. Lượt build qua Playwright đã tiếp tục và hoàn tất khi chạy lại sau cảnh báo Next.js. Phiên bản trong repo lúc bàn giao là `16.4.2`. [Workflow CI](../../.github/workflows/ci.yml) · [Phiên bản và lệnh](../../package.json) |

## 4. Viết bản nộp PA4

Rubric môn học §4.4 chấm **Test Plan 35%**, **Test Design 25%**, **Test Cases 25%** và **Traceability 15%**. Đối chiếu số mục với mẫu `PA4-TestPlan-TestCases` trên Moodle khi nhóm lấy được bản chỉnh sửa. Mốc nội bộ theo epic là **06/12 18:00** chốt catalog, **06/12 23:59** chốt RTM, **07/12** chốt review, **08/12 18:00** khóa bản nộp. Epic ghi **09/12** là ngày nộp, giờ đóng Moodle còn cần Hiếu xác nhận. Trường due date **14/12** của DID-102 được mô tả là ngày dự phòng. [Epic PA4](https://ntdat2428.atlassian.net/browse/DID-23) · [Task nộp](https://ntdat2428.atlassian.net/browse/DID-102)

| Phần | Điền trước | Điều kiện chốt |
|---|---|---|
| §2.1 Phạm vi · Tiến | Lấy danh sách FR/UC Must, NFR, dữ liệu, màn hình và phạm vi ngoài MVP từ đặc tả. | Đối chiếu PA2/PA3 và xác nhận baseline cùng reviewer. [DID-88](https://ntdat2428.atlassian.net/browse/DID-88) |
| §2.2–2.9 Test Plan · Hào | Điền Unit, Integration, System, Acceptance theo V-Model, loại test, fixture, Cloud/UAT, entry/exit, quy trình quản lý lỗi, rủi ro, lịch và công cụ. | Gắn ID NFR và phân biệt CI fixture với tích hợp thật. [DID-89](https://ntdat2428.atlassian.net/browse/DID-89) |
| §3 Test Design · Hào và Tiến | Lập EP/BVA cho biên AQI 50/51, 100/101, 150/151, dữ liệu đúng/quá 3 giờ và dự báo giờ 1/6/7. Lập bảng quyết định D-08 theo ngưỡng bật, đọc số hợp lệ/còn hạn, giá trị ≥ ngưỡng và đã gửi trong ngày UTC+7. | Gắn ID FR/BR và mã TC cho từng quy tắc khả thi. [DID-90](https://ntdat2428.atlassian.net/browse/DID-90) · [DID-91](https://ntdat2428.atlassian.net/browse/DID-91) |
| §4 Danh mục và đặc tả | Hợp nhất nhóm UI (Đạt), nghiệp vụ (Tiến), kỹ thuật (Hiếu). Hào chọn **15–20** ca ưu tiên từ danh mục. Mỗi đặc tả có mã/tên, UC, bối cảnh, dữ liệu, kết quả mong đợi và bước chạy. | Kiểm ID duy nhất, ưu tiên, kỹ thuật, khả năng lặp lại và dự kiến tự động hóa. [DID-92](https://ntdat2428.atlassian.net/browse/DID-92) · [DID-93](https://ntdat2428.atlassian.net/browse/DID-93) · [DID-94](https://ntdat2428.atlassian.net/browse/DID-94) · [DID-95](https://ntdat2428.atlassian.net/browse/DID-95) |
| §5 Traceability · Tiến | Chuyển ma trận nháp sang `Req ID → TC ID → Covered`. Ví dụ `FR-14 → UC-15 → TC-15-01…04`. | Đối chiếu từng FR/NFR Must với ID thật trong catalog trước khi ghi tỷ lệ. “Covered” chỉ xác nhận có ca thiết kế kiểm tra yêu cầu. [DID-96](https://ntdat2428.atlassian.net/browse/DID-96) |
| Review và bản nộp | Hào điều phối review chéo. Hiếu ghép báo cáo, phần đóng góp, nhật ký AI, mục lục, bản chỉnh sửa và PDF. | Dùng bằng chứng Jira/Git cho phần đóng góp, ghi review thực tế và lưu minh chứng nộp. EDA của Đạt là đầu việc hỗ trợ. [DID-97](https://ntdat2428.atlassian.net/browse/DID-97) · [DID-98](https://ntdat2428.atlassian.net/browse/DID-98) · [DID-99](https://ntdat2428.atlassian.net/browse/DID-99) |

Trong bản nộp PA4, trình bày kịch bản và **Expected Result**. Nếu cần minh họa giới hạn của bản build, chọn ít ví dụ cụ thể đã kiểm và ghi đúng phạm vi. Giữ chi tiết lần chạy, lỗi và kết quả kiểm tra lại cho hồ sơ QA và báo cáo thực thi PA5. Nếu một ca đạt sau thay đổi, gắn kết quả với bản đã chạy lại.

## 5. Chạy lại và chuẩn bị Supabase Cloud

Dùng Node 22 với lockfile của repo. Fixture của CI chạy trên loopback. Suite PA4 web tự chuẩn bị môi trường fake Supabase và bản build khi được gọi. Các lệnh sau dùng bộ test hiện có. [Scripts](../../package.json) · [Cấu hình Playwright](../../playwright.config.ts) · [Fixture](../../tests/fixtures/supabase.ts)

```sh
npm ci
npx playwright install chromium
npx tsc --noEmit
npm run lint
npm test
npm run build
npm run test:e2e
npm run test:pa4:api -- -t 'TC-08-03|TC-08-07|TC-08-09|TC-11-04'
npm run test:pa4:web
```

**`TC-NFR-05` kiểm RLS thật** và truy vết `NFR-02`, `NFR-08`. Project trong `.env.local` hiện trùng project cloud của app ghi trong README. Nhóm chưa có project staging riêng. Nếu nhóm xác nhận dùng chung project làm môi trường QA, có thể lấy hai giá trị hiện có theo bảng dưới đây và ghi môi trường thực tế là **Supabase Cloud dùng chung**. Chỉ dùng tài khoản QA và dữ liệu QA. Ca test tạo rồi dọn một ngưỡng thử của A. [Suite RLS](../../tests/account-isolation.pa4-api.ts) · [Project cloud](../../README.md#3-dữ-liệu-và-công-nghệ-dự-kiến)

| Biến suite đọc | Giá trị |
|---|---|
| `PA4_STAGING_SUPABASE_URL` | URL project được chọn cho QA. Nếu kiểm project dùng chung, lấy giá trị từ `NEXT_PUBLIC_SUPABASE_URL`. |
| `PA4_STAGING_SUPABASE_PUBLISHABLE_KEY` | Publishable key `sb_publishable_…` của cùng project. Nếu kiểm project dùng chung, lấy giá trị từ `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY`. |
| `PA4_STAGING_USER_A_EMAIL` và `PA4_STAGING_USER_A_PASSWORD` | Tài khoản QA thường A. |
| `PA4_STAGING_USER_B_EMAIL` và `PA4_STAGING_USER_B_PASSWORD` | Tài khoản QA thường B. |

Mỗi tài khoản cần ít nhất một dòng thuộc sở hữu của mình trong `profiles`, `user_locations`, `alert_thresholds` và `notifications`. Suite xác nhận A/B đọc được dữ liệu của mình, không đọc được dữ liệu của nhau và B không sửa/xóa được ngưỡng thử của A. Publishable key và hai phiên người dùng là đủ. Lưu mật khẩu trong kênh bí mật hoặc file local đã được Git bỏ qua. Vitest không tự nạp tiền tố `PA4_STAGING_` từ `.env.local`. Nếu đã đặt cả sáu biến trong file này, nạp rõ ràng khi chạy. [Vitest Environment Variables](https://vitest.dev/guide/features.html#environment-variables) · [Node.js env file](https://nodejs.org/api/cli.html#--env-filefile) · [Supabase API Keys](https://supabase.com/docs/guides/getting-started/api-keys)

```sh
node --env-file=.env.local ./node_modules/vitest/vitest.mjs run --config vitest.pa4.config.mts -t TC-NFR-05
```

## 6. Thứ tự xử lý và chuyển sang PA5

1. **Soạn PA4 song song với hoàn thiện bàn giao.** Lấy bảng ở §4, ghép bản nháp và giao reviewer. Chốt lại số mục theo mẫu chính thức khi có. Chỉ dùng kết quả bao phủ sau khi đối chiếu FR/NFR Must với danh mục cuối. Gắn link tài liệu hoặc PR vào các ticket liên quan khi có bản bàn giao thực tế.
2. **Đã hoàn thành ở local (06/12):** D-07 (`TC-08-07`, `forecasts.generated_at`, `issue_time`), 4 hạng mục UI (`TC-02-02`, `TC-07-05`, `TC-09-03`, `TC-10-04`), sửa lỗi `TC-NFR-01` / `TC-06-04` / `AdviceCard` theo [spec 06/12](../specs/2026-12-06-pa4-manual-test-defects.md), `TC-NFR-05` trên Supabase Cloud, và mô phỏng `TC-11-07`, `TC-NFR-03`, `TC-09-02`. Chi tiết đối chiếu có trong §6 của spec đó.
3. **Chốt CI trên PR.** Nhánh `fix/pa4-saved-location-blockers` đã gộp các thay đổi local trên nền `e4c3a85` và commit đầy đủ. Chạy lại hồi quy và xác nhận GitHub Actions trên PR trước khi dùng làm minh chứng. Next.js `16.4.2` có cảnh báo bảo mật khi build; nếu nâng cấp phiên bản, tra nguồn chính thức và làm theo quy trình repo.
4. **Hoàn thiện môi trường deploy & tích hợp PA5.** Deploy bản code mới lên Vercel (hiện Vercel vẫn chạy bản cũ dùng `/login`, `/auth` đang 404). Kiểm tra `NINEROUTER_API_KEY` cho `/api/sync/advisories`, đối chiếu `cron.job_run_details` (`TC-08-08`, cần người có quyền dashboard Supabase), kiểm OAuth thật, bổ sung Mapbox token thật nếu muốn bật tile nền ở production (không bắt buộc nếu giữ fallback `TC-03-04`), và đổi mật khẩu 2 tài khoản QA sau khi xong kiểm thử. [Kế hoạch tích hợp](../specs/2026-12-03-pa4-use-case-testing/plan.md) · [Đầu việc T014–T018](../specs/2026-12-03-pa4-use-case-testing/tasks.md#giai-đoạn-4--tích-hợp-nghiệm-thu-và-báo-cáo)
5. **UAT người thật & đóng gói bằng chứng PA5.** Thực hiện `TC-NFR-04` với 5 người dùng thật bấm giờ độc lập (các mốc tải và usability trong SRS cần xác nhận làm điều kiện nghiệm thu). Dùng lại TC ID từ PA4 và ghi `TC ID | commit/build | môi trường | expected | actual | trạng thái | bằng chứng`, kèm kết quả kiểm thử lại, coverage report, luồng tự động hóa, kết quả CI, review PR, URL triển khai và video theo rubric PA5. [Epic PA5](https://ntdat2428.atlassian.net/browse/DID-24)
