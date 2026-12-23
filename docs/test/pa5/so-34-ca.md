# Sổ thực thi 34 ca PA4 · PA5 DiDung

**Q1 · DID-105, DID-116 · cập nhật 23/12/2026.** Sổ điền theo [mẫu 17](../../specs/2026-12-13-pa5/17-so-34-ca.md) và [quy tắc 05](../../specs/2026-12-13-pa5/05-thuc-thi-kiem-thu.md). Kỳ vọng chi tiết lấy từ [PA4 §4.2](https://docs.google.com/document/d/1CMeGU2wBpRw5DwQc1rka08P59ONGcgq4y1z0GUK0pM8/edit) và [test-cases.md](../../specs/2026-12-03-pa4-use-case-testing/test-cases.md). TC-C-01 tách riêng, không tính vào 33 ca Must.

**Cây mã cuối** — `dfd643a`, `50b7732` và `main@ccc1446` cùng tree `ac01849`. Kết quả trên ba SHA này được xem là kết quả trên bản cuối.

**Ứng viên phát hành mới** — `main@6b7d006` (tree `e3c6d21`), 22 commit sau `ccc1446` qua PR #24–#28. R7 chạy lại bộ kiểm thử tự động trên bản này ngày 23/12 và đạt hết. Production khớp route `/app/[[...section]]` của PR #26, nên chạy ít nhất từ `2a53414`; SHA chính xác chưa xác định.

**Người chạy** — Claude chạy các lần R1–R4 theo yêu cầu của Hào. Hào tự kiểm VoiceOver ở R2, đọc lịch sử cron trên Cloud ở R5 và báo kết quả buổi thử TC-Q-02 ở R6. Chủ ca (Hiếu 9 TC-T, Đạt 14 TC-UI và TC-C-01, Tiến 7 TC-B) chưa gửi kết quả riêng. BA (Tiến), QA (Hào) và PM (Hiếu) đã xác nhận ngày 23/12, theo Hào báo.

## Các lần chạy

| Lần | SHA | Thời điểm ICT | Môi trường | Phạm vi |
|---|---|---|---|---|
| R0 | `a2c2be4` | trước 18/12 | Theo báo cáo cũ | 14 Pass, 3 Fail, 13 Blocked, 3 Not Run. Chỉ còn số tổng, không còn chi tiết từng ca |
| R1 | `5eea3ca` (PR #22) | 18/12 10:50–11:26 | Máy Hào: Apple M2 8 GB, macOS, Node 22.22.3, Chromium của Playwright. Supabase và Open-Meteo giả lập. Thêm Supabase Cloud dùng chung với tài khoản QA A/B | 33 Must + TC-C-01. Kết quả 27 Pass, 5 Fail, 1 Not Run |
| R2 | `4dba6a0` (PR #23 trước review) | 18/12 11:05–11:51 | Như R1. Cloud cho T-04, T-07, T-09, Q-01, Q-03. T-09 và Q-01 tự host tại `127.0.0.1:3000 → 3100` nối Cloud. VoiceOver do Hào tự thử | Chạy lại 5 ca Fail và các ca Cloud. Dữ liệu thử đã xóa, trạng thái A/B trước và sau giống hệt |
| R3 | `dfd643a` (PR #23 đã duyệt) | 18/12 khoảng 20:50 | Fixture, worktree tạm | Vitest 134, PA4 API 17 + 1 bỏ qua, PA4 Web 13, smoke 32 + 1 bỏ qua, probe API 27, axe 20 lượt, bàn phím, mục cũ ở tab khác. Không chạy Cloud, VoiceOver |
| R4 | `ccc1446` (main) | 21/12 19:23–19:31 | Máy Hào: Apple M2 8 GB, macOS 27.0, Node 22.22.3, Chromium headless shell 1255 của Playwright 1.65.2. Fixture, worktree tạm. Build lần đầu dừng vì cảnh báo bảo mật Next.js 16.4.2 (DID-125), lần hai đạt | tsc, ESLint, Vitest 134/134, PA4 API 17 + 1 bỏ qua, smoke 32 + 1 bỏ qua, PA4 Web 13/13, probe API 27/27, probe web 24/24, TC-UI-06 với style Mapbox giả lập, 3 script `@optional`, coverage. Không chạy Cloud, VoiceOver, tải |
| R5 | Production, chưa xác định SHA | 21/12 khoảng 22:05 | Supabase Cloud dùng chung, SQL Editor trên Dashboard. Kết quả do Hào gửi | Lịch chạy của TC-T-03: `cron.job` và `cron.job_run_details` từ 11:00 ngày 11/12 |
| R6 | `[chưa ghi]` | Hào báo ngày 23/12; ngày thử `[chưa ghi]` | Buổi thử với 5 người được mời. Thiết bị, môi trường và khu vực giao `[chưa ghi]` | TC-Q-02: 5/5 đạt, thời gian trung bình 48 giây |
| R7 | `6b7d006` (main, PR #28) | 23/12 20:54–20:58 | Máy Hào: Apple M2 8 GB, macOS 27.0, Node 22.22.3, Chromium headless shell của Playwright 1.65.2. Fixture, worktree tạm. Thêm kiểm route trên `didung-air-quality.vercel.app` lúc 20:58 | tsc, ESLint, Vitest 137/137, PA4 API 17 + 1 bỏ qua, build, smoke 36 + 1 bỏ qua, PA4 Web 13/13. Production: `/` 200, `/auth` 200, `/app` 307 về `/auth?next=/app`, `/api/locations` 401. Không chạy lại probe tạm, axe, Cloud, VoiceOver |

Log R4 ở [evidence/ccc1446](evidence/ccc1446/). Log Cloud và VoiceOver ở [evidence/4dba6a0](evidence/4dba6a0/), lỗi gốc ở [evidence/5eea3ca](evidence/5eea3ca/), lần sau review ở [evidence/dfd643a](evidence/dfd643a/), lịch sử cron R5 ở [evidence/cloud-2026-12-21](evidence/cloud-2026-12-21/), lần chạy R7 và kiểm route production ở [evidence/6b7d006](evidence/6b7d006/). Script probe tạm nằm ngoài git ở `tmp/pa5-qa-5eea3ca/34-ca/script/`, không thuộc bộ test của repo.

## Kết quả 33 ca Must

Cột **Cây cuối** cho biết phần nào đã chạy trên `ac01849`. “Đủ” là mọi phần bắt buộc đã chạy lại trên cây cuối.

### Kỹ thuật · chủ ca Hiếu

| Mã | Kỳ vọng | Thực tế lần hợp lệ gần nhất | Trạng thái | Cây cuối | Lỗi | Bằng chứng |
|---|---|---|---|---|---|---|
| TC-T-01 | Lưu dữ liệu mô hình theo lịch, có nguồn, giờ, nhãn mô hình, không trùng | R4: PM2.5 0 lưu là 0. Chạy hai lần vẫn 2 dòng không khí, 2 dòng thời tiết, có nguồn, giờ, `modeled` | Pass | Đủ (fixture) | — | [probe API](evidence/ccc1446/08-probe-api.jsonl) |
| TC-T-02 | Đầu vào lỗi không ghi đè dữ liệu tốt, lỗi tạm thời được thử lại | R4: 8 biến thể. Thiếu giờ, PM2.5 `null`, −1, không hữu hạn, sai đơn vị đều bị loại, 18,4 giữ nguyên. 429, 503, timeout thử lại tối đa 2 lần, tổng 3 lượt gọi, rồi vẫn giữ 18,4. R1: `null` ghi đè 18,4 | Pass | Đủ (fixture) | D7 | [probe API](evidence/ccc1446/08-probe-api.jsonl), [R1](evidence/5eea3ca/probe-api.jsonl) |
| TC-T-03 | Chỉ job có secret đúng được ghi. Lịch chạy có bằng chứng | Handler, R4: thiếu hoặc sai secret trả 401, không ghi; đúng secret 200 và có log cho thời tiết, không khí, cảnh báo. Lịch chạy, R5: 4 job chạy ở phút 00, 05, 10, 20. Từ 11:00 ngày 11/12 đến 22:05 ngày 21/12, mỗi job chạy đủ mọi giờ (252, 252, 251, 251 lần), 0 thất bại. `data_sync_log` 169 giờ đến 11:20 ngày 18/12 có không khí, cảnh báo, lời gợi ý đủ 169 lần, thời tiết 163 lần dù cron gọi đủ. Theo mã trong repo, route trả 401 trước khi ghi log, nên giờ nào có log thì secret đúng. Chưa xác định SHA production | **Pass** (Hào chốt 21/12) | Handler đủ. Lịch chạy chỉ có trên Cloud, chưa gắn SHA | — | [probe API](evidence/ccc1446/08-probe-api.jsonl), [sync log](evidence/4dba6a0/T03-cloud-sync-log.json), [cron R5](evidence/cloud-2026-12-21/) |
| TC-T-04 | Tài khoản khác không đọc, sửa, xóa được mục của A. Mã lỗi theo PA4 là 401 | R4 fixture: khách và B nhận 401 cho mọi thao tác, dòng của A không đổi. Cloud R2: cả 5 thao tác của B trả 401, RLS không cho B thấy mục của A. R1 Cloud: 404/404/404/204/404 | Pass | Fixture đủ. Cloud chỉ có ở R2 | D1 | [probe API](evidence/ccc1446/08-probe-api.jsonl), [Cloud R2](evidence/4dba6a0/cloud-ban-va.jsonl), [Cloud R1](evidence/5eea3ca/cloud-5eea3ca.jsonl) |
| TC-T-05 | Giờ phát hành lấy từ lượt CAMS đã xác minh | R4: metadata khớp thì lưu giờ phát hành. Metadata đổi hoặc thiếu thì không thêm dự báo đã xác minh mới, giữ lượt hợp lệ cũ. `issue_time` chỉ là `null` khi không có lượt đã xác minh khả dụng. 4 biến thể đạt | Pass | Đủ (fixture) | — | [PA4 API](evidence/ccc1446/04-pa4-api.log) |
| TC-T-06 | Nhãn đúng ở biên AQI, giữ số gốc | R4: 13 giá trị từ 0 đến 501 đúng nhãn, giữ nguyên số. `null` hiện thiếu dữ liệu | Pass | Đủ | — | [probe API](evidence/ccc1446/08-probe-api.jsonl), [Vitest](evidence/ccc1446/03-vitest.log) |
| TC-T-07 | Khách, phiên hết hạn và vai trò sai không vào được dữ liệu | R4: 10 API trả 401 cho khách và phiên hết hạn, trang về `/auth`, user vào `/admin` bị chuyển `/forbidden`. Cloud R2 cho kết quả giống. Quyền admin chỉ thử bằng fixture, đúng phạm vi PA4 | Pass | Fixture đủ. Cloud chỉ có ở R2 | — | [probe API](evidence/ccc1446/08-probe-api.jsonl), [probe web](evidence/ccc1446/08-probe-web.jsonl), [Cloud R2](evidence/4dba6a0/cloud-ban-va.jsonl) |
| TC-T-08 | Lịch sử đúng vùng, đúng khoảng | R4: 24, 48, 168 giờ lấy đủ hai đầu, bỏ điểm lệch 1 giây, không lẫn khu vực, đúng thứ tự | Pass | Đủ | — | [probe API](evidence/ccc1446/08-probe-api.jsonl) |
| TC-T-09 | Hủy OAuth, mã sai, phiên cũ đều quay về an toàn và đăng nhập lại được | Callback giả lập, R4: từ chối, thiếu mã, mã sai, phiên cũ đều về `/auth` có câu báo tiếng Việt, đăng nhập lại được. Cloud R2 tự host: luồng đi qua `accounts.google.com`, lời từ chối do script gửi. Chưa có người bấm Hủy rồi đăng nhập thật trên trang Google | Pass (Hào xác nhận 18/12) | Giả lập đủ. Cloud chỉ có ở R2. Google thật chưa chạy | — | [probe web](evidence/ccc1446/08-probe-web.jsonl), [Cloud R2](evidence/4dba6a0/T09-tu-host-127.jsonl), [ảnh](evidence/4dba6a0/T09-huy-google.png) |

### Giao diện · chủ ca Đạt · Chromium

| Mã | Kỳ vọng | Thực tế lần hợp lệ gần nhất | Trạng thái | Cây cuối | Lỗi | Bằng chứng |
|---|---|---|---|---|---|---|
| TC-UI-01 | Khách mở trang chủ, đăng nhập, tạo tài khoản | R4: cả ba trang mở được khi chưa đăng nhập. Demo không gọi dữ liệu thật | Pass | Đủ | — | [probe web](evidence/ccc1446/08-probe-web.log), [smoke](evidence/ccc1446/06-smoke-e2e.log) |
| TC-UI-02 | Sai mật khẩu báo lỗi, đúng mật khẩu thấy dữ liệu của A | R4: “Thông tin đăng nhập không hợp lệ”, 0 cookie phiên. Đúng mật khẩu thấy ngưỡng và khu vực của A, không thấy của B | Pass | Đủ | — | [probe web](evidence/ccc1446/08-probe-web.jsonl) |
| TC-UI-03 | Đăng ký cần xác nhận email | R4: hiện hướng dẫn xác nhận email, vẫn chưa đăng nhập. Không gửi email thật | Pass | Đủ | — | [smoke TC-04-03](evidence/ccc1446/06-smoke-e2e.log) |
| TC-UI-04 | Đổi khu vực cập nhật AQI và PM2.5 | R4: L1 42, 10 µg/m³, 09:00. L2 75, 23 µg/m³, 09:30, không còn số của L1 | Pass | Đủ | — | [probe web](evidence/ccc1446/08-probe-web.jsonl) |
| TC-UI-05 | Có trạng thái tải | R4: “Đang tải dữ liệu…”, không hiện số cũ | Pass | Đủ | — | [probe web](evidence/ccc1446/08-probe-web.jsonl) |
| TC-UI-06 | Bản đồ và lịch sử 24 giờ, 48 giờ, 7 ngày theo khu vực đang chọn | R4 với style Mapbox giả lập: marker L2 hiện AQI 72 và giờ, chọn từ popup đổi khu vực, lịch sử 24 giờ, 48 giờ, 7 ngày đúng khu vực. Tile Mapbox thật chưa kiểm | Pass | Đủ với bản đồ giả lập | D2 | [log](evidence/ccc1446/09-ui06-map.log), [24h](evidence/ccc1446/anh/TC-UI-06-DID-130-24h.png), [48h](evidence/ccc1446/anh/TC-UI-06-DID-130-48h.png), [7 ngày](evidence/ccc1446/anh/TC-UI-06-DID-130-168h.png) |
| TC-UI-07 | Mặc định PM2.5 giờ +1 đến +6 theo giờ phát hành, có nguồn | R4: 18, 19, 20, 22, 24, 26 µg/m³ từ 09:00 đến 14:00, phát hành 08:00. Điểm 07:00 chỉ ở lịch sử | Pass | Đủ | D3 | [probe web](evidence/ccc1446/08-probe-web.jsonl), [ảnh](evidence/ccc1446/anh/TC-UI-07-forecast.png) |
| TC-UI-08 | Không có dự báo thì báo rõ, không vẽ đường | R4: dự báo rỗng và toàn `null` đều báo không có, không vẽ đường | Pass | Đủ | — | [PA4 Web](evidence/ccc1446/07-pa4-web.log), [smoke](evidence/ccc1446/06-smoke-e2e.log) |
| TC-UI-09 | Lỗi có nút thử lại, thử lại thì hết lỗi | R4: 42, rồi 503 có “Thử lại”, rồi 55 và hết lỗi | Pass | Đủ | — | [probe web](evidence/ccc1446/08-probe-web.jsonl), [ảnh](evidence/ccc1446/anh/TC-UI-09-503.png) |
| TC-UI-10 | Không có bản ghi hợp lệ | R4: “Chưa có dữ liệu cho khu vực này.” Giờ thiếu vẫn để trống | Pass | Đủ | — | [probe web](evidence/ccc1446/08-probe-web.jsonl) |
| TC-UI-11 | Nhãn dữ liệu cũ quá 3 giờ | R4: 2:59:59 và 3:00:00 chưa gắn nhãn, 3:00:01 gắn “Dữ liệu cũ” | Pass | Đủ | — | [probe web](evidence/ccc1446/08-probe-web.jsonl), [ảnh](evidence/ccc1446/anh/TC-UI-11-stale.png) |
| TC-UI-12 | Bản đồ lỗi vẫn chọn được khu vực | R4: không có token, bản đồ báo chưa cấu hình, danh sách vẫn đổi khu vực | Pass | Đủ | — | [ảnh](evidence/ccc1446/anh/TC-UI-12-map-fallback.png) |
| TC-UI-13 | Không tràn ngang ở 390×844 và 1440×900 | R4: trang chủ, đăng nhập, dashboard ở 390×844 và 1440×900 đều 0 px tràn. Dashboard 320×800 cũng đạt. Smoke CI dùng chiều cao 850 px, khác PA4. Chưa thử Firefox, zoom 200%, reflow 320 px cho trang chủ và đăng nhập | Pass | Đủ cho Chromium | — | [probe web](evidence/ccc1446/08-probe-web.jsonl), [390](evidence/ccc1446/anh/TC-UI-13-390-app.png), [1440](evidence/ccc1446/anh/TC-UI-13-1440-app.png), [320](evidence/ccc1446/anh/TC-UI-13-320-app.png) |
| TC-UI-14 | Dùng được bằng bàn phím, thấy focus, tương phản AA | R4: bàn phím và focus đạt, 20 lượt axe 0 vi phạm. Nút đang chọn: 4,32:1 ở R1, 4,79:1 ở R2, từ `30a0252` là `#FCECD8` trên `#486C2F` = 5,24:1 (tính từ mã màu). Hào thử VoiceOver ở R2: tên ô nhập và nút, câu báo lỗi, trạng thái nút đang chọn đều đạt, chưa ghi trình duyệt | Pass | Bàn phím, axe đủ. VoiceOver chỉ có ở R2, trước lần đổi màu cuối | D8 | [axe](evidence/ccc1446/08-a11y.jsonl), [bàn phím](evidence/ccc1446/08-keyboard.jsonl), [focus](evidence/ccc1446/anh/TC-UI-14-focus.png) |

### Nghiệp vụ · chủ ca Tiến

| Mã | Kỳ vọng | Thực tế lần hợp lệ gần nhất | Trạng thái | Cây cuối | Lỗi | Bằng chứng |
|---|---|---|---|---|---|---|
| TC-B-01 | Khu vực đã lưu còn sau tải lại | R4: thêm L1, đổi sang L2, xóa, tải lại sau mỗi bước đều đúng. Dữ liệu B không đổi | Pass | Đủ | — | [probe web](evidence/ccc1446/08-probe-web.jsonl) |
| TC-B-02 | CRUD ngưỡng và biên hợp lệ | R4: −1, 0, 100,5, 3001, rỗng bị chặn ở giao diện và API. AQI 1, 3000 và PM2.5 0,1, 3000 được lưu. Sửa, tắt, bật, xóa còn sau tải lại | Pass | Đủ | — | [probe web](evidence/ccc1446/08-probe-web.jsonl), [probe API](evidence/ccc1446/08-probe-api.jsonl) |
| TC-B-03 | Đạt hoặc vượt ngưỡng thì có thông báo | R4: ngưỡng 100, AQI 100 và 101 mỗi lần đúng một thông báo cho A | Pass | Đủ | — | [probe API](evidence/ccc1446/08-probe-api.jsonl) |
| TC-B-04 | Một thông báo mỗi ngưỡng mỗi ngày ICT | R4: số thông báo lúc 16:59:59, 17:00:00 UTC là 1 và 2, chạy lại không tăng | Pass | Đủ | — | [probe API](evidence/ccc1446/08-probe-api.jsonl) |
| TC-B-05 | Dữ liệu không đủ điều kiện không tạo thông báo | R4: dưới ngưỡng, cũ 3 giờ 1 giây, ở tương lai, `null`, ngưỡng tắt đều 0 thông báo | Pass | Đủ | — | [probe API](evidence/ccc1446/08-probe-api.jsonl) |
| TC-B-06 | Chỉ chủ sở hữu xem và đánh dấu đã đọc | R4: hiển thị và đã đọc đúng. B đánh dấu A2 nhận 401, A2 vẫn chưa đọc. Mục bị xóa ở tab khác báo “Mục này không còn tồn tại…”, hết phiên mới mời đăng nhập | Pass | Đủ | D1 | [probe web](evidence/ccc1446/08-probe-web.jsonl), [ảnh](evidence/ccc1446/anh/TC-B-06-B.png) |
| TC-B-07 | Khu vực bị từ chối và lưu trùng | R4: khu vực tắt, không tồn tại, sai định dạng trả 400 cho cả khu vực đã lưu và ngưỡng. Lưu trùng trả 409. Danh sách không đổi | Pass | Đủ | D6 | [probe API](evidence/ccc1446/08-probe-api.jsonl) |

### Chất lượng

| Mã | Chủ ca | Kỳ vọng | Thực tế lần hợp lệ gần nhất | Trạng thái | Cây cuối | Lỗi | Bằng chứng |
|---|---|---|---|---|---|---|---|
| TC-Q-01 | Hào | P95 ≤ 2.000 ms với 50 người dùng đồng thời | R2, xem [bảng dưới](#tc-q-01--hiệu-năng). Cả 6 lượt đạt, 0 lỗi | Pass | Chưa đo lại. Chưa đo trên Vercel | — | [log](evidence/4dba6a0/Q01-cloud-50-nguoi.jsonl) |
| TC-Q-02 | Tiến | ≥ 4/5 người tự chọn khu vực và đọc AQI trong 60 giây | R6, theo Hào báo: 5 người được mời, 5/5 đạt, trung bình 48 giây. Chưa có bảng thời gian từng người P1–P5 | **Pass** (Hào chốt 23/12) | Chưa ghi SHA | — | Chưa lưu phiếu P1–P5 |
| TC-Q-03 | Hào | Hết phiên, giới hạn đăng nhập, thử lại | R4 fixture: sai mật khẩu, hết phiên, 429 giả lập, đăng nhập lại đều đúng. Cloud R2: gửi 30 lần sai liên tiếp, 10 lần trả 400 `invalid_credentials`, 20 lần 429; form giữ dữ liệu, không cấp phiên, đăng nhập lại được sau 11 giây. Hai câu lỗi giới hạn hiện tiếng Anh | Pass | Fixture đủ. Giới hạn thật chỉ có ở R2 | — | [probe web](evidence/ccc1446/08-probe-web.jsonl), [Cloud](evidence/4dba6a0/Q03-gioi-han-that.jsonl), [ảnh](evidence/4dba6a0/Q03-gioi-han-that.png) |

### Ca tùy chọn

| Mã | Kỳ vọng | Thực tế | Trạng thái | Bằng chứng |
|---|---|---|---|---|
| TC-C-01 | Lời khuyên có nhãn, lỗi độc lập | R4: AQI 151 hiện lời khuyên chung có nhãn. Thiếu lời khuyên có trạng thái riêng, phần khác không ảnh hưởng. Không đánh giá chất lượng nội dung từ nhà cung cấp. Trên Cloud, job lời gợi ý thất bại 169/169 lần trong 7 ngày vì 9Router trả 401 | Pass | [optional](evidence/ccc1446/12-optional.log) |

## Tổng hợp

| Cách tính | Pass | Fail | Blocked | Not Run | Thực thi | Tỷ lệ đạt |
|---|---|---|---|---|---|---|
| R0 · `a2c2be4` | 14 | 3 | 13 | 3 | 17/33 = 51,52% | 14/17 = 82,35% |
| R1 · `5eea3ca` | 27 | 5 | 0 | 1 | 32/33 = 96,97% | 27/32 = 84,38% |
| **Cộng dồn R1–R6** | **33** | **0** | **0** | **0** | **33/33 = 100%** | **33/33 = 100%** |

Hào chốt TC-T-03 = Pass ngày 21/12 dựa trên lịch sử cron R5. SHA production chưa xác định nên phần lịch chạy chưa gắn được với cây cuối. Theo tầng: Unit 1/1 (T-06). Integration 8/8 (T-01–T-05, T-07–T-09). System 14/14 (UI-01–UI-14). Acceptance 10/10 (B-01–B-07, Q-01–Q-03). Hào chốt TC-Q-02 = Pass ngày 23/12 theo kết quả buổi thử 5 người, trung bình 48 giây; bảng từng người chưa lưu.

**Trên cây cuối `ac01849`:**

- 25 ca chạy lại đủ ở R4 và đạt: T-01, T-02, T-05, T-06, T-08, UI-01 đến UI-13, B-01 đến B-07.
- 5 ca có phần fixture đạt ở R4, còn phần Cloud hoặc VoiceOver mới chạy ở `4dba6a0`: T-04, T-07, T-09, UI-14, Q-03.
- Q-01 chỉ đo ở `4dba6a0`.
- T-03 có handler đạt ở R4. Phần lịch chạy đạt trên Cloud ở R5, chưa biết production chạy SHA nào.
- Q-02 đạt 5/5 theo Hào báo. Chưa ghi SHA và môi trường của buổi thử.

Giữa `4dba6a0` và cây cuối chỉ đổi 3 file mã nguồn: thêm mã `ITEM_UNAVAILABLE` vào thân phản hồi 401, đổi câu báo ở client và đổi màu nút đang chọn. Mã HTTP và luồng đăng nhập không đổi. Dù vậy, phần Cloud và VoiceOver vẫn cần chạy lại trước khi ghi “đã kiểm trên bản cuối”.

## TC-Q-01 · Hiệu năng

Nguồn: [Q01-cloud-50-nguoi.jsonl](evidence/4dba6a0/Q01-cloud-50-nguoi.jsonl).

- **SHA:** `4dba6a0`.
- **Môi trường:** app tự host tại `127.0.0.1:3100` trên máy Hào, nối Supabase Cloud dùng chung. Log không ghi chế độ chạy server (`next start` hay `next dev`).
- **Thời điểm:** 18/12/2026 11:47:03–11:50:07 ICT, không trùng phút chạy cron.
- **Làm nóng:** gửi tuần tự 10 GET cho mỗi API trước lượt 1.
- **Mỗi lượt:** 10 đợt × 50 GET song song, các đợt cách nhau ít nhất 700 ms. Cookie luân phiên giữa hai phiên QA A/B, nên đây là 50 yêu cầu đồng thời từ 2 tài khoản chứ không phải 50 tài khoản khác nhau.
- **Lỗi:** status khác 200 được tính là lỗi.

| API | Lần | Thời lượng (s) | Số request | Tỷ lệ lỗi | P50 (ms) | P95 (ms) | Max (ms) | Đạt? |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| `/api/air-quality/current` | 1 | 38,7 | 500 | 0% | 725 | 1.515 | 9.587 | Đạt |
| `/api/air-quality/current` | 2 | 29,3 | 500 | 0% | 595 | 1.923 | 7.467 | Đạt |
| `/api/air-quality/current` | 3 | 18,2 | 500 | 0% | 521 | 1.203 | 2.330 | Đạt |
| `/api/map/snapshot` | 1 | 25,0 | 500 | 0% | 872 | 1.800 | 3.775 | Đạt |
| `/api/map/snapshot` | 2 | 27,2 | 500 | 0% | 787 | 1.675 | 7.407 | Đạt |
| `/api/map/snapshot` | 3 | 36,1 | 500 | 0% | 790 | 1.641 | 10.997 | Đạt |

**Chưa xác minh:** chưa đo trên Vercel, chưa đo trên cây cuối, chưa dùng 50 tài khoản riêng. Các phản hồi chậm nhất từ 7,4 đến 11 giây nằm ngoài P95 nhưng người dùng vẫn có thể gặp. Chỉ đo lại trên môi trường được Hiếu cho phép thử tải.

## Bỏ qua và giới hạn của R4

- Smoke bỏ qua “Flood V7” vì cần `FLOOD_E2E`. Luồng chính chạy với `NEXT_PUBLIC_FLOOD_MODE=off`.
- PA4 API bỏ qua TC-NFR-05 (RLS Cloud) vì R4 không nạp biến `PA4_STAGING_*`.
- PA4 Web loại 3 ca `@optional` theo cấu hình. Ba ca này chạy riêng và đạt ([log](evidence/ccc1446/12-optional.log)).
- Fixture Supabase không có RLS và không kiểm khóa ngoại của bảng ngưỡng.
