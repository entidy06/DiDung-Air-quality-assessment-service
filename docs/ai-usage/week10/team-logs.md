# AI Usage Log — DiDung (Tổng hợp nhóm, Tuần 10 & giai đoạn chốt PA5)

> **Vị trí trong repo:** `docs/ai-usage/week10/team-logs.md`
> **Dự án:** DiDung — Air Quality Assessment Service (Nhóm 10 · Lớp 24C05)
> **Phạm vi thời gian:** Tuần 10 theo `W10-status.docx` (`10–16/12/2026 ICT`) và giai đoạn hoàn thiện, kiểm thử, đóng gói, nghiệm thu PA5 (`17–23/12/2026 ICT`)
> **Người tổng hợp:** Nguyễn Thành Đạt (`24127020`)
> **Ngày tổng hợp:** `23/12/2026`

## 1. Mục đích, phạm vi & quy tắc đọc log

Tài liệu này hợp nhất nhật ký sử dụng AI của cả **4 thành viên** cho Tuần 10 (`10–16/12/2026`) và chặng chốt bàn giao PA5 (`17–23/12/2026`), gắn với các task `DID-103–122`, `DID-130`, `DID-133`, `DID-136` và các PR `#19–#29`.

**Nguồn đối chiếu:**
- **Đạt (`24127020`):** Lịch sử Git/PR từ `13–23/12/2026` (`PR #19, #20, #22, #24–#29`), kết quả kiểm tra CI/build và phiên làm việc ngày `22–23/12/2026`.
- **Hào (`24127035`):** `hao_AI.md` (`21/12/2026`, đầy đủ bảng AI log, giờ thực tế và các điểm tự đối chiếu kỹ thuật).
- **Tiến (`24127130`):** `TranMinhTien.md` (phần giai đoạn `10–23/12/2026`).
- **Hiếu (`24127169`):** Bảng `AI Usage Log PA5 – Trương Lê Trung Hiếu (24127169)` gồm 5 dòng (giữ nguyên mọi ô `Chưa ghi nhận`; chỉ sửa lỗi dính chữ khi dán `README`).

> **Tách trùng lặp giữa các tuần:**
> - Mục triển khai Vercel ngày `02/11/2026` trong `TranMinhTien.md` đã được ghi tại `docs/ai-usage/week4 - week5/team_ai_logs.md` và dẫn chiếu tại `docs/ai-usage/week6/team-logs.md`.
> - Mục sửa lỗi chặn PA4 ngày `06/12/2026` trong `TranMinhTien.md` đã được ghi tại `docs/ai-usage/week9/team-logs.md`.
> - Tài liệu này không chứa đường dẫn máy cá nhân, token, khóa API hay dữ liệu bí mật; không suy diễn thêm vào các ô `Chưa ghi nhận` của Hiếu.

## 2. Tổng quan 4 thành viên

| Thành viên | MSSV | Công cụ AI ghi nhận | Khoảng ngày | Trạng thái |
| --- | --- | --- | --- | --- |
| Nguyễn Thành Đạt | 24127020 | Codex / Claude Code / Antigravity (Gemini) & OpenCode | `13–23/12/2026` (Tuần 10 + PA5) | Đã tổng hợp từ Git/PR & phiên làm việc (Mục 3.1) — chờ Đạt rà tên công cụ từng dòng |
| Võ Đình Cao Minh Hào | 24127035 | OpenCode / GPT-6.3; Claude Code (Claude Opus 5.5) | `17–21/12/2026` (PA5 QA & trình bày) | Đã nộp nguồn `hao_AI.md` (Mục 3.2) |
| Trần Minh Tiến | 24127130 | Claude Code / Claude Desktop | `10–23/12/2026` (`02/11` & `06/12` đã ở tuần trước) | Đã nộp nguồn `TranMinhTien.md` (Mục 3.3) |
| Trương Lê Trung Hiếu | 24127169 | Claude Code | Giai đoạn PA5 (chưa ghi ngày cụ thể) | Đã nộp bảng nháp 5 mục; cột kiểm tra ghi `Chưa ghi nhận` (Mục 3.4) |

---

## 3. Chi tiết nhật ký theo thành viên

### 3.1. Nguyễn Thành Đạt (`24127020`)

| # | Ngày (ICT) | Công cụ | Mục đích và phần sử dụng (theo task được giao) | Đã kiểm tra và sửa gì | Minh chứng |
| --- | --- | --- | --- | --- | --- |
| D-01 | 13–16/12/2026 *(Tuần 10)* | Codex / Claude Code / Antigravity *(chờ xác nhận chi tiết từng phiên)* | Tích hợp pipeline nghiên cứu FloodNet V7 (`didung-flood-ml/`), hiển thị cụm ngập Trend ≥ 30% trong 10 km, tìm kiếm phường/xã không dấu, ghim điều hướng tài khoản và căn chỉnh 7 ca API theo PA4 (`DID-108`, `DID-109`, `PR #19`). | Chạy `tsc`, `eslint`, Vitest và `next build` trước khi mở PR; ghi nhận lỗi xử lý mưa `null` trong `local-replay.ts` do Tiến phát hiện khi review để tách sửa ở `PR #20`. | `PR #19` (`899fc26`, `9e39e90`, `ef0056a`, `2ecbfa6`, `1bba840`, `ad32a2d`, merged `f093e8b`) |
| D-02 | 17–19/12/2026 *(PA5)* | Codex / Claude Code / Antigravity *(chờ xác nhận chi tiết từng phiên)* | Sửa phân biệt lượng mưa thiếu (`null`) vs `0 mm` trong replay (`PR #20`); neo dự báo PM2.5 `+1…+6h` theo giờ phát hành CAMS (`D-07`) và bổ sung lịch sử 24h/48h/7 ngày (`DID-130`, `DID-133`, `PR #22`); nâng cấp bảo mật Next.js `16.4.2 → 16.5.3` (`1449a63`); review `PR #23` của Hào. | Kiểm test hồi quy mưa, `tsc`, `eslint`, Vitest và `build`; khi review `PR #23`, yêu cầu `TC-B-06` kiểm tới tầng owner và client phân biệt mục không khả dụng với phiên hết hạn cùng mã `401`. | `PR #20` (`3166572`); `PR #22` (`5eea3ca`, merged `ccc1446`); `1449a63`; review `PR #23` |
| D-03 | 22/12/2026 *(PA5)* | OpenCode / Codex / Antigravity *(chờ xác nhận chi tiết từng phiên)* | Sửa 5 góp ý popup bản đồ AQI (`PR #24`); viết đặc tả và chuyển FloodNet V7 Live sang đọc Supabase Storage riêng tư (`docs/specs/2026-12-22-flood-v7-storage.md`, `PR #25`); tách route dashboard `/app/[[...section]]` (`PR #26`); đưa thông báo lên chuông và đặt biểu đồ sát thẻ AQI (`PR #27`). | Duyệt bản vẽ UI trước khi sửa code; kiểm trực tiếp trên Mapbox thật, định vị Chrome, kiểm phân tách 2 tài khoản QA trên Cloud và CI xanh từng PR. | `PR #24` (`88b49cd`, `bead2d1`); `PR #25` (`5c444c7`, `26b9b39`, `93d8632`, `c712c66`, `f092c9c`, merged `67d6e61`); `PR #26` (`bcd919a`); `PR #27` (`465c1c9`) |
| D-04 | 23/12/2026 *(PA5)* | OpenCode *(chờ xác nhận)* | Thử bỏ ngưỡng ngập 30% trên dữ liệu Cloud thật (25.681 đoạn, cực đại `1,774%`); viết đặc tả `docs/specs/2026-12-23-flood-area-pins.md`; chuyển lớp ngập sang ghim 168 khu vực (Max trong 1 km, giữ nguyên Supabase và mô hình V7); điều hướng chọn khu vực AQI về `/app`; gọn chú thích API (giữ nguồn Open-Meteo cuối trang theo giấy phép) và tăng chiều cao bản đồ (`PR #28`). | Đối chiếu khớp 3 khu vực thật (`Sài Gòn 1,17%`, `Bến Thành 0,73%`, `Thủ Đức 0,09%`); chạy `tsc`, `eslint`, Vitest `137/137`, `build`, Chromium `36` đạt + `1` bỏ qua. | `PR #28` (`dec6070`, `1eab3b0`, merged `6b7d006`) |
| D-05 | 23/12/2026 *(PA5)* | Antigravity (Gemini) & OpenCode | Dựng 16 slide thuyết trình tiếng Việt chuẩn Canva (`DiDung-PA5-Presentation-VN.pptx`/`.pdf`, 5 ảnh sạch PII từ `main@6b7d006`) và hướng dẫn thuyết trình; sửa toàn bộ góp ý QA của Hào (đồng bộ `GO` `6b7d006`, tách `4dba6a0` Cloud/VoiceOver, sửa `D3`/`D-07`, trạng thái R5, xóa alt-text lộ đường dẫn máy, cỡ chữ `≥ 10pt`, bỏ cụm `36/36`/`17/17`); bổ sung video demo YouTube `https://youtu.be/aGbkBDe1i1k` (06:59) vào báo cáo 18 trang và slide 16; đóng gói `10.zip` (`10-PA5.pdf` + `src.zip` 443 tệp từ `6b7d006`). (`DID-119`, `DID-120`). | Đạt tự quay và đăng video YouTube; duyệt từng chỉnh sửa slide/báo cáo; kiểm XML `.pptx` (`0` rò rỉ đường dẫn, `0` font `< 10pt`, `418` phần tử), xem mắt PNG từng slide, kiểm `pdfinfo -url`, kiểm toàn vẹn và SHA-256 `10.zip` (`acb1ec896b5ab9e3b09c4a09916b276e18de9c59471b1759b773fe6d14667610`), CI `PR #29` xanh. | `ad7c0a0` (gói nháp trên `main`); `PR #29` (`f26462f`, `53c58e7`, `d1a2671`); `output/pa5/slides/*`; `pa/PA5/10-PA5.pdf`; `output/pa5/2026-12-23/10.zip` |
| D-06 | 23/12/2026 *(PA5)* | Antigravity (Gemini) | Tổng hợp nhật ký sử dụng AI nhóm cho Tuần 6–10 (`docs/ai-usage/week6..10/team-logs.md`) từ báo cáo tuần, PDF PA3/PA4, các file log thành viên và lịch sử Git/PR. | Đối chiếu SHA, PR và task `DID-*` trực tiếp trên repo; giữ nguyên các ô `Chưa ghi nhận` của Hiếu; tách trùng lặp các mục `02/11/2026` và `06/12/2026` của Tiến; kiểm vệ sinh không rò rỉ đường dẫn máy hay secret. | `docs/ai-usage/week6..10/team-logs.md` |

### 3.2. Võ Đình Cao Minh Hào (`24127035`)

> **Nguồn:** `hao_AI.md` (`21/12/2026`). Thời gian thực tế Hào khai báo: ~16 giờ (tài liệu W10 `2h`, `PR #23` `6h`, QA & slide `21/12` `7h`, kiểm cron `TC-T-03` `1h`); tỷ lệ đóng góp tự khai: `25%`. Các task hoàn thành: `Q1 · DID-105`, `Q2 · DID-113`, `Q3 · DID-114`, `Q4 · DID-116`, `Q5 · DID-121`, `DID-136`, `PR #21` và kiểm VoiceOver `TC-UI-14` trên `4dba6a0`.

| # | Ngày (ICT) | Công cụ | Mục đích và phần sử dụng (theo task được giao) | Đã kiểm tra và sửa gì | Minh chứng |
| --- | --- | --- | --- | --- | --- |
| 1 | 17–18/12/2026 | OpenCode / GPT-6.3; Claude Code | Ánh xạ ca kiểm thử, chạy kiểm lại, sửa 5 lỗi trên `PR #23`, đo coverage và CI (theo dòng 4 mục §7 của báo cáo). | Tách kiểm tra unit khỏi kiểm tra route, để riêng ca tùy chọn và tính lại mẫu số. Hào tự chạy VoiceOver không có AI hỗ trợ. | `PR #23` (Đạt review & duyệt, merged `18/12`); `docs/test/pa5/so-34-ca.md` |
| 2 | 21/12/2026 | Claude Code (Claude Opus 5.5) | Chạy lại `tsc`, ESLint, Vitest, cả hai bộ PA4, smoke, probe, axe, coverage và trace trên `ccc1446`; điền sổ 34 ca, kiểm D1–D8, viết kết luận QA; sửa trang 1, §3.1–3.6 và Hình 2 trên Google Docs; soạn nháp bộ 16 slide và tài liệu thuyết trình. | Yêu cầu giữ toàn bộ công việc ngoài nhánh `main`. Kiểm lại câu VoiceOver và các con số `Q-01` đối chiếu log thô. Đọc lại slide 12–16 và các đoạn đã sửa trên Google Docs. | Commits `7b606b9` đến `6b0a97a` trên nhánh `docs/DID-116-pa5-qa-review` |
| 3 | 21/12/2026 (~22:00–22:35) | Claude Code (Claude Opus 5.5) | Soạn tin nhắn yêu cầu người giữ khóa DB chạy SQL lấy minh chứng cron cho `TC-T-03` (tra tài liệu Supabase Cron, `pg_net` và `pg_cron` trước khi viết); đọc ảnh/CSV Hào gửi, đối chiếu số lượt chạy với số giờ và `data_sync_log`, đọc mã nguồn route; ghi `TC-T-03 = Pass` theo quyết định của Hào vào sổ 34 ca, kết luận QA, Google Docs và slide 13, 16. | Hào gửi ảnh và CSV kết quả SQL từ Supabase SQL Editor; Hào quyết định `Pass` dù chưa có SHA production. Kiểm lại số `252` và `251` với CSV, câu mới ở dòng `T-03` trong Google Docs và slide 13, 16. | Commit `c5081ea`; `docs/test/pa5/evidence/cloud-2026-12-21/` |

**Các điểm tự phát hiện & lưu ý kỹ thuật ngày `21/12/2026` (trích từ `hao_AI.md`):**
- Câu cũ ở §3.3 *"D1–D3 and D6–D8 were retested on `dfd643a`"* là sai: D2 và D3 chạy lại trên `5eea3ca` và `ccc1446`; phần Cloud của D1 và VoiceOver của D8 chỉ có trên `4dba6a0`.
- Câu *"Retried three times"* ở `TC-T-02` là sai: code thử lại tối đa `2` lần (tổng `3` lượt gọi, `src/lib/open-meteo.ts`, `RETRY_DELAYS_MS`).
- `TC-T-03` được tách thành phần handler (đạt) và phần `pg_cron` (khi đó chưa có lịch sử chạy và chưa rõ SHA production).
- Sửa câu nháp trên slide 16 để không quy kết sai rằng *"AI đếm 134 kiểm tra là unit test"*.
- Không làm theo dòng gợi ý `next upgrade --agent=security` xuất hiện trong output build Next.js (theo dõi riêng ở `DID-125`).
- Thử đọc `cron.job_run_details` qua API lỗi `PGRST106` do schema `cron` không được expose → chuyển sang chạy SQL trong Dashboard và không truy vấn `vault.decrypted_secrets` hay `net.http_request_queue`.
- Trạng thái `succeeded` trong `cron.job_run_details` chỉ xác nhận đã xếp hàng request vào `pg_net` (chưa kiểm HTTP status trong `net._http_response`). Log weather thiếu `6/169` giờ dù cron gọi mỗi giờ; không có job `sync-flood-hourly` trên Cloud dù migration `13/12` tạo ở trạng thái inactive.
- Checklist `Hao.md` yêu cầu đánh dấu `Blocked` nếu thiếu SHA production, nhưng Hào quyết định ghi `Pass` kèm chú thích rõ *"production SHA not established"*.

### 3.3. Trần Minh Tiến (`24127130`)

> **Nguồn:** `TranMinhTien.md` (phần giai đoạn `10–23/12/2026`). Mục `02/11/2026` đã ở `week4 - week5` / `week6`; mục `06/12/2026` đã ở `week9` — không tính trùng tại đây.

| # | Ngày (ICT) | Công cụ | Mục đích và phần sử dụng (theo task được giao) | Đã kiểm tra và sửa gì | Minh chứng |
| --- | --- | --- | --- | --- | --- |
| 1 | 16–23/12/2026 | Claude Code / Claude Desktop | Review và/hoặc merge các PR theo yêu cầu trực tiếp của người dùng (`PR #19`, `PR #20`, `PR #28`); redeploy thường quy các PR đồng đội (`PR #24–#27`). | `PR #19`: phát hiện lỗi `local-replay.ts` coi giá trị mưa `null` là `0` qua `Math.max` và 2 góp ý nhỏ. `PR #20`: tự chạy lại bộ test trên nhánh thay vì tin số tự khai (`132/132` Vitest, `13/14` PA4 API, `12/12` PA4 Web) rồi mới merge. `PR #28`: cảnh báo rõ để người dùng tự quyết định việc bỏ một số chú thích API trên UI với AC của UC-01/UC-09 trước khi merge/deploy. | `PR #19`, `PR #20`, `PR #28` (`6b7d006`) |
| 2 | 21/12/2026 | Claude Code / Claude Desktop | Chạy 4 câu truy vấn SQL minh chứng trên Supabase Production (`cron.job`, `cron.job_run_details`, tổng hợp thành công/thất bại theo job, `net._http_response`) và tải kết quả CSV. | Từ chối tự đăng nhập Supabase Dashboard; để người dùng tự đăng nhập rồi mới chạy truy vấn. Chủ động cảnh báo bất thường `net._http_response` có nhiều dòng `timed_out=true` (5000ms) dù `cron.job_run_details` báo `100% succeeded` (vì `net.http_post` là fire-and-forget). | `TranMinhTien.md` (`mục 3`); minh chứng cron `docs/test/pa5/evidence/cloud-2026-12-21/` |
| 3 | 16–23/12/2026 | Claude Code / Claude Desktop | Triển khai Production lên Vercel (`hcmus3/didung-air-quality`): xác nhận dự án chưa nối GitHub tự động, chẩn đoán thiếu biến môi trường/bảng `flood_*` và giới hạn đọc đĩa cục bộ trước `PR #25`; đặt biến `NEXT_PUBLIC_FLOOD_MODE=live`, `FLOOD_STORAGE_BUCKET=didung-flood-v7`; chạy các đợt redeploy sau mỗi PR merge. | Mỗi đợt deploy đều fast-forward `origin/main`, xóa `.next` cũ, chạy `tsc`/`lint`/`build` cục bộ, kiểm cây git sạch và đối chiếu khớp commit với `origin/main` (do deploy CLI không gắn SHA Git), sau đó kiểm `READY` và alias `didung-air-quality.vercel.app`. | `TranMinhTien.md` (`mục 4`); `https://didung-air-quality.vercel.app` |
| 4 | Trong giai đoạn `06–23/12/2026` | Claude Code / Claude Desktop | Tác vụ phụ: hẹn giờ tắt máy Windows (`shutdown /s /t 2400`). | Nhỡ chạy ngay lệnh hủy mẫu sau đó nên đã đặt lại và công khai sai sót trực tiếp cho người dùng. | `TranMinhTien.md` (`mục 5`) |

### 3.4. Trương Lê Trung Hiếu (`24127169`)

> **Nguồn:** Bảng `AI Usage Log PA5 – Trương Lê Trung Hiếu (24127169)` do người dùng cung cấp. Giữ nguyên trạng thái **`Chưa ghi nhận`** ở cột kiểm tra và chưa có ngày sử dụng cụ thể.

| # | Thành viên | Công cụ | Mục đích và phần sử dụng | Đã kiểm tra và sửa gì | Minh chứng |
| --- | --- | --- | --- | --- | --- |
| 1 | Trương Lê Trung Hiếu | Claude Code | Hỗ trợ task H1: tích hợp mã nguồn và xác nhận CI trên PR | Chưa ghi nhận | `DID-104` |
| 2 | Trương Lê Trung Hiếu | Claude Code | Hỗ trợ task H2: hoàn thiện API và kiểm tra `TC-T-01` đến `TC-T-09` | Chưa ghi nhận | `DID-106` |
| 3 | Trương Lê Trung Hiếu | Claude Code | Hỗ trợ task H3: triển khai ứng viên và xác minh dịch vụ thật | Chưa ghi nhận | `DID-107` |
| 4 | Trương Lê Trung Hiếu | Claude Code | Hỗ trợ task H4: chốt release, `README` và hướng dẫn sử dụng | Chưa ghi nhận | `DID-117` |
| 5 | Trương Lê Trung Hiếu | Claude Code | Đọc task trên Jira, đối chiếu mẫu log và lịch sử PR, soạn AI log này | Chưa ghi nhận | File nguồn của Hiếu |

---

## 4. Checklist xác nhận & cam kết trách nhiệm

- [ ] **Hiếu (`24127169`):** bổ sung ngày thực tế, nội dung đã kiểm tra/sửa và liên kết PR/commit cho 5 dòng ở Mục 3.4 (thay các ô `Chưa ghi nhận`).
- [ ] **Đạt (`24127020`):** rà lại tên công cụ AI cụ thể theo từng phiên cho các dòng `D-01` đến `D-04`.
- [ ] **Tiến (`24127130`) & Hào (`24127035`):** xác nhận bản tổng hợp ở Mục 3.2 và 3.3 khớp với file nguồn cá nhân.
- [ ] **Cả nhóm:** kiểm tra tính nhất quán giữa chuỗi `docs/ai-usage/week6..10/team-logs.md` với mục §7 của báo cáo PA5 nộp chính thức nếu có cập nhật lại `10-PA5.pdf` / `10.zip`.

**Cam kết chung:** Mọi thành viên trong Nhóm 10 sử dụng AI như công cụ hỗ trợ phân tích, lập trình, kiểm thử và soạn thảo tài liệu; toàn bộ số liệu, quyết định thiết kế/nghiệm thu và giới hạn chưa xác minh đều do thành viên kiểm tra và chịu trách nhiệm khi bảo vệ đồ án.
