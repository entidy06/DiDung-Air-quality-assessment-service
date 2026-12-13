# Kế hoạch thực thi test case PA4

**Ngày** 03/12/2026 · **Nhánh** `test/ci` · **Trạng thái** Đã duyệt, đang triển khai  
**Đặc tả** [spec.md](spec.md) · **Danh mục** [test-cases.md](test-cases.md)

## Summary

Phạm vi chạy có **69 ca**, gồm **64 ca cho 12 use case Must** và **5 ca NFR liên quan**. Mỗi ca theo mẫu trang 13 của bài giảng *Software Testing*, gồm Test Case, Related Use Case, Context, Input Data, Expected Output, Test Steps. Các mức Unit, Integration, System và Acceptance áp dụng theo V-Model trong bài giảng, trang 15–19.

PA4 là giai đoạn làm và nghiệm thu kiểm thử. Codex chạy các ca có đủ điều kiện, ghi kết quả sơ bộ và đối chiếu với đặc tả. Hào cùng rà bằng chứng, xác nhận kết quả nghiệm thu và xử lý các mục cần quyết định. Kết quả đã nghiệm thu mới được đưa vào báo cáo PA4.

## Technical Context

| Cách chạy trong danh mục | Mục tiêu kiểm thử và công cụ đề xuất | Nơi chạy |
| --- | --- | --- |
| **CI Unit** | Tách logic định dạng, chọn mốc, phân loại và hướng đích. Vitest, đồng hồ giả lập. | GitHub Actions, Node 22 |
| **CI API** | Gọi handler thật, kiểm status/payload, bộ lọc và dữ liệu sau ghi qua fixture. Vitest, mock tại ranh giới Supabase/provider. | GitHub Actions, Node 22 |
| **CI Web** | Luồng màn hình qua Chromium với Playwright, fixture API cho View/ViewModel và Auth mock ở ranh giới dịch vụ cho trang SSR. | GitHub Actions, app và fake service ở loopback |
| **Tích hợp Cloud** | Xác nhận DB/RLS qua tài khoản thường, dữ liệu thật của staging, và ràng buộc chống trùng khi chạy đồng thời. HTTP client hoặc Playwright API. | Supabase Cloud môi trường thử nghiệm |
| **Tay staging** | Luồng Google OAuth/consent, email verification theo cấu hình, Mapbox thật và cron thực tế. | Trình duyệt và staging có cấu hình tương ứng |
| **Tay trình duyệt/UAT** | Tương phản, bàn phím và responsive qua devtools/Chromium. k6 đề xuất cho tải. Kịch bản có điều phối cho usability. | Build staging và người dùng thử |

Nguồn xác nhận công cụ đề xuất. [Vitest module mocking](https://vitest.dev/guide/mocking/modules) · [Playwright API mocking](https://playwright.dev/docs/mock) · [Playwright CI](https://playwright.dev/docs/ci) · [k6 metrics](https://grafana.com/docs/k6/latest/using-k6/metrics/)

### Dữ liệu và thứ tự chạy

1. Dùng fixture A/B/C/ADM, L1–L4 và thời điểm T0 theo danh mục. Reset phiên, thời gian và DB giả lập giữa các lượt độc lập. Với phân tách tài khoản, kiểm bằng phiên A/B riêng, kể cả lượt đọc lại. Với ca chống trùng, giữ dữ liệu xuyên các bước trong cùng một ca.
2. Trên PR, giữ các bước typecheck, lint, build. Workflow hiện chạy Unit/API có fixture, build, rồi Web smoke trên Chromium. Nhóm smoke ưu tiên TC-15-01/03/04, TC-04-01/06, TC-01-01/02 và TC-06-01. Chuyển dần các ca CI còn lại vào gate sau khi chạy ổn định và đáp ứng tiền đề tương ứng.
3. Với trang SSR, Playwright route mocking chỉ mô phỏng lời gọi xuất phát từ browser. Chuẩn bị fixture Auth ở ranh giới HTTP phía server để chạy đúng route guard. Các kiểm tra API dùng phiên giả lập chỉ chứng minh hành vi handler. Bằng chứng RLS đến từ bản Cloud với quyền người dùng.
4. Chạy nhóm Cloud và tay trước nghiệm thu khi có staging, tài khoản thử, dữ liệu seed tách biệt và phụ thuộc đã cấu hình. Gắn mã lượt chạy cho bản ghi thử và dọn đúng dữ liệu của lượt. Tránh tranh chấp fixture giữa các run. Bài test tích hợp thật dùng môi trường thử nghiệm Supabase Cloud. Với cron, quan sát lịch staging thay vì đổi lịch hệ thống đang phục vụ người dùng.
5. Dùng chính ID trên mỗi case và hậu tố biến thể khi báo cáo. Ghi commit, môi trường, thời điểm, kết quả thực tế và link bằng chứng. Với ca ghi DB, giữ ít nhất một trạng thái trước/sau. Lọc cookie, token, mật khẩu và secret khỏi log/screenshot.
6. Rà độ bao phủ theo FR/AC và trạng thái sau mỗi lượt. Ca nhạy với thời gian, quyền, dữ liệu và thay đổi trạng thái có ưu tiên chạy sớm. Với NFR-04 dùng phép đo tương phản và kiểm bàn phím trên màn hình thật. Với NFR-07 dùng cả số đo tràn ngang và kiểm tra trực quan. [WCAG 2.2 1.4.3](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html) · [WCAG 2.2 1.4.11](https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html)

### Cách ghi nhận kết quả

| Trạng thái | Cách dùng |
| --- | --- |
| **Not run** | Ca còn trong kế hoạch và chưa có kết quả thực thi. |
| **Pass / Fail** | Đã thực thi và so sánh với Expected Output. Ghi Actual Output cho mọi Fail cùng bằng chứng tái lập. |
| **Blocked** | Ca không có đường chạy hoặc chưa thể kết luận vì thiếu chức năng, môi trường, dữ liệu hoặc quyết định. Ghi lý do cụ thể. Nếu đã chạy và kết quả trái với kỳ vọng đã duyệt, ghi Fail. |
| **Deferred** | Ca được hoãn ngoài điều kiện đạt Must. |

Mẫu biên bản cho mỗi biến thể gồm TC ID, commit và môi trường, ngày giờ, dữ liệu, Actual Output, trạng thái, bằng chứng và mã lỗi nếu có. Với ca chạy ở nhiều tầng, ghi kết quả tách theo tầng và giữ cùng TC ID.

## Constitution Check

- [AGENTS.md §7](../../../AGENTS.md) yêu cầu duyệt kịch bản trước khi viết và chạy test theo đề xuất. Người dùng đã duyệt kế hoạch và kịch bản. Bộ test được tổ chức theo hành trình và tầng MVVM.
- Thay đổi stack, auth, schema hoặc thiết kế UI nếu cần cho tính năng đang thiếu đi theo quy trình duyệt riêng trong AGENTS.md §4–5. Nếu chọn thêm dependency sau khi duyệt, xác nhận chính thức và lấy version từ npm registry theo §1–2.
- CI dùng fixture và clock kiểm soát được, staging kiểm chứng các phụ thuộc thật. Kết quả source review là căn cứ chọn ca và ghi khoảng trống, còn trạng thái kết quả do lần chạy thực tế xác định.

## Project Structure

| Tệp | Nội dung |
| --- | --- |
| [spec.md](spec.md) | Phạm vi PA4, ma trận use case/FR/AC và tiêu chí hoàn thành. |
| [plan.md](plan.md) | Cấp kiểm thử, quy trình, môi trường và điểm cần duyệt. |
| [test-cases.md](test-cases.md) | Kịch bản chi tiết theo mẫu bài giảng. |
| [tasks.md](tasks.md) | Việc cần làm sau duyệt, nhóm theo giai đoạn và use-case IDs. |

Khi triển khai, CI hiện có nằm ở [ci.yml](../../../.github/workflows/ci.yml). Các điểm truy xuất ở [API routes](../../../src/app/api), [ViewModel hooks](../../../src/hooks), [Model utilities](../../../src/lib) và [SQL migrations](../../../supabase/migrations).

## Điểm cần chốt khi duyệt

| Mục | Tình trạng và cách xử lý trong kế hoạch |
| --- | --- |
| **UC-07, AC-F06-07, TC-07-04** | E1 chốt `401` khi thiếu phiên hợp lệ. E2 hiện trả `404` cả khi ID không tồn tại lẫn khi tài khoản B gửi yêu cầu với thông báo A sở hữu. Đây là kỳ vọng đề xuất cho E2 vì PA2 AC-F06-07 vẫn ghi `401/403`. Xác nhận mã E2 trước khi đưa assertion đó vào gate. Yêu cầu không tiết lộ và không ghi thay dữ liệu được kiểm độc lập. [Route đánh dấu đã đọc](../../../src/app/api/me/notifications/%5Bid%5D/read/route.ts) · [RFC 9110 §15.5](https://www.rfc-editor.org/rfc/rfc9110.html#section-15.5) |
| **UC-09/10, TC-09-04 và TC-10-05** | Thẻ AQI hiện tại giữ nhãn Open-Meteo/CAMS vì đây là nguồn của luồng dữ liệu. Khi thiếu thời điểm hiệu lực, UI phải báo thiếu và không dùng thời điểm lấy dữ liệu thay thế. Chốt theo từng view việc giữ số với cảnh báo hay ẩn khi thiếu metadata. Với dự báo PM2.5 của UC-02 áp dụng ngay D-07 cho issue time. |
| **NFR-01/03, TC-NFR-03/04** | Mốc P95 ≤2 giây với 50 người dùng mô phỏng và 4/5 người hoàn thành trong 60 giây là đề xuất PA2. Xác nhận mốc khi dùng làm tiêu chí nghiệm thu. |

## Khoảng trống cần ghi nhận trong PA4

| Hành vi | Cách kiểm và ghi nhận trong PA4 |
| --- | --- |
| Dự báo PM2.5 của Open-Meteo và thời điểm chạy mô hình | TC-02-01 kiểm API phủ đủ +1h đến +6h và chấp nhận giờ dự báo bổ sung. TC-02-02 kiểm lựa chọn PM2.5 trên web. TC-08-07 và TC-09-03 kiểm xác minh và hiển thị thời điểm mô hình của Open-Meteo theo D-07. |
| Khu vực đã lưu theo tài khoản | Kiểm tra đường xem/thêm/sửa/xóa theo TC-05-01…05. Nếu bản build chỉ có bộ chọn vùng dùng lựa chọn local, ghi Blocked cho các thao tác không thể thực hiện. |
| Lịch sử 24 giờ, UI thông báo và retry từng thẻ | TC-03-03 nghiệm thu lịch sử 24 giờ của vùng đã chọn. TC-07-05 kiểm SCR-07. TC-10-04 phân biệt việc nút có xuất hiện trên màn hình thử với việc bấm nút phục hồi dữ liệu sau lỗi. TC-07-01…04 kiểm phần API thông báo riêng. |
| Xác thực/từ chối dữ liệu và độ mới ở ingestion | Chạy fixture đầu vào lỗi và mốc stale theo TC-08-03/04. Đối chiếu bản ghi và log để xác định Fail khi sai với kỳ vọng. Biến thể rejected của TC-11-02 cần fixture có trạng thái rejected. |
| Chống trùng theo UTC+7 | Chạy TC-11-04 qua nửa đêm Việt Nam rồi qua mốc đổi ngày UTC. Ghi số thông báo và khóa dedup thực tế để xác định sai lệch. |
| Cloud và NFR-04 | Cron, OAuth và RLS cần staging xác nhận. Rà lại tương phản theo D-11 trên build được bàn giao. |
