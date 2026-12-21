# Đóng góp và nhật ký AI · Võ Đình Cao Minh Hào · PA5

**21/12/2026 · gửi Hiếu (H5) để ghép vào §1 và §7 báo cáo PA5.** Số giờ và tỷ lệ phần trăm do Hào tự điền, nhóm xác nhận. File này không tự đặt tỷ lệ.

## Việc đã làm

| Task | Việc | Bằng chứng | Trạng thái 21/12 |
|---|---|---|---|
| Q1 · [DID-105](https://ntdat2428.atlassian.net/browse/DID-105) | Mở sổ 34 ca, thống nhất mã, giữ lịch sử chạy lại theo SHA | [Sổ 34 ca](so-34-ca.md), commit `02d7a29` | Sổ đã điền. T-03 chốt Pass ngày 21/12. Chờ kết quả Q-02 |
| Q2 · [DID-113](https://ntdat2428.atlassian.net/browse/DID-113) | Tách Vitest thành 29 unit, 52 API, 53 service. Đo coverage trên `ccc1446`. Bảng 6 dòng TC-Q-01 | [Coverage](evidence/ccc1446/coverage/), [log Q-01](evidence/4dba6a0/Q01-cloud-50-nguoi.jsonl), Hình 2 trong báo cáo | Xong. Q-01 chưa đo lại trên Vercel hay cây cuối |
| Q3 · [DID-114](https://ntdat2428.atlassian.net/browse/DID-114) | Chạy lại 4 kịch bản Playwright có trace. Tách phần fixture và phần Cloud của TC-Q-03 | [Trace](evidence/ccc1446/traces/), [ảnh 429](evidence/4dba6a0/Q03-gioi-han-that.png) | Xong. Phần Cloud chỉ có ở `4dba6a0` |
| Q4 · [DID-116](https://ntdat2428.atlassian.net/browse/DID-116) | Đối chiếu D1–D8 với PR, tính tỷ lệ, đề xuất HOLD. Sửa trang 1 và §3 báo cáo | [Kết luận QA](ket-luan-qa.md), commit `63e93e6`, `e56726f`, `409864b` | Chờ Tiến, Hiếu trả lời 3 câu hỏi |
| Q5 · [DID-121](https://ntdat2428.atlassian.net/browse/DID-121) | Nháp deck 16 slide, kế hoạch dự phòng, mẫu biên bản tập, câu hỏi vấn đáp | [Trình bày](trinh-bay.md) | Deck nháp xong. Chưa tập |
| [DID-136](https://ntdat2428.atlassian.net/browse/DID-136) | Sửa 5 ca lỗi PA4 trong [PR 23](https://github.com/entidy06/DiDung-Air-quality-assessment-service/pull/23) | PR 23, Đạt review và duyệt | Merge 19/12. Jira chưa cập nhật |
| Khác | [PR 21](https://github.com/entidy06/DiDung-Air-quality-assessment-service/pull/21) tài liệu W10. VoiceOver cho TC-UI-14 trên `4dba6a0` | PR 21, sổ 34 ca | Xong |

Số giờ thực tế: `[Hào điền]`. Tỷ lệ đóng góp: `[nhóm xác nhận]`.

## Nhật ký AI

| # | Ngày | Công cụ | Nhờ AI làm gì | Hào kiểm tra và sửa gì | Bằng chứng |
|---|---|---|---|---|---|
| 1 | Trước 21/12 `[Hào điền ngày]` | OpenCode / GPT-6.3; Claude Code | Ánh xạ ca, retest, sửa lỗi PR 23, coverage, CI (theo §7 dòng 4 báo cáo) | Tách unit và route check, giữ ca tùy chọn riêng, tính lại mẫu số. VoiceOver do Hào tự chạy | PR 23, sổ 34 ca |
| 2 | 21/12/2026 | Claude Code (Claude Opus 5.5) | Chạy lại tsc, ESLint, Vitest, hai bộ PA4, smoke, probe, axe, coverage và trace trên `ccc1446`. Điền sổ 34 ca, đối chiếu D1–D8, viết kết luận QA. Sửa trang 1, §3.1–3.6 và Hình 2 trong Google Doc. Nháp deck 16 slide và các file trình bày | `[Hào điền sau khi đọc lại]`. Cần kiểm ít nhất: câu về VoiceOver, số Q-01 so với log gốc, lời slide 12–16, các đoạn đã sửa trong Doc | Commit `d5d2211` đến `a76ae84` trên nhánh `docs/DID-116-pa5-qa-review` |
| 3 | 21/12/2026, khoảng 22:00–22:35 | Claude Code (Claude Opus 5.5) | Soạn tin nhờ người giữ key database lấy bằng chứng cron cho TC-T-03, kèm câu SQL. Trước khi viết, AI tra tài liệu Supabase Cron, pg_net và README pg_cron. Đọc ảnh và CSV Hào gửi, đối chiếu số lần chạy với số giờ và với `data_sync_log`, đọc code route. Ghi TC-T-03 = Pass theo quyết định của Hào vào sổ 34 ca, kết luận QA, Doc (trang 1, bảng §3.1, dòng T-03) và slide 13, 16 | Hào gửi ảnh và CSV kết quả SQL chạy trên Supabase SQL Editor. Hào chốt Pass khi chưa có SHA production. `[Hào điền sau khi đọc lại]`. Cần kiểm ít nhất: số 252, 251 so với CSV, câu mới ở dòng T-03 trong Doc, slide 13 và 16 | Commit `459b219`, [bằng chứng cron](evidence/cloud-2026-12-21/) |

Những điểm AI tự phát hiện hoặc tự sửa trong phiên 21/12, để Hào kiểm lại:

- Câu cũ ở §3.3 “D1–D3 and D6–D8 were retested on dfd643a” sai. D2, D3 chạy lại trên `5eea3ca` và `ccc1446`; Cloud của D1 và VoiceOver của D8 chỉ có ở `4dba6a0`.
- “Retried three times” ở TC-T-02 sai. Code có tối đa 2 lần thử lại, tổng 3 lần gọi (`src/lib/open-meteo.ts`, `RETRY_DELAYS_MS`).
- TC-T-03 tách phần handler (đạt) khỏi phần pg_cron (chưa có lịch sử job, chưa biết SHA triển khai).
- Bản nháp slide 16 từng viết “AI counted 134 checks as unit tests”. Báo cáo chỉ nói đếm như vậy sẽ thổi phồng kết quả, không nói AI đã đếm sai, nên câu này đã được sửa theo đúng nguồn.
- Output lệnh build Next.js có một dòng nhắc AI hỏi người dùng chạy `next upgrade --agent=security`. Dòng này nằm trong output của công cụ và Hào không yêu cầu, nên AI không làm theo. Cảnh báo bảo mật vẫn theo dõi ở DID-125.

Những điểm AI ghi nhận trong phần TC-T-03 tối 21/12:

- Lần trước gọi `cron.job_run_details` qua API bị lỗi PGRST106 vì API không cho đọc schema `cron`. AI chuyển sang nhờ chạy SQL trên Dashboard và dặn không gửi key, không đọc `vault.decrypted_secrets` và `net.http_request_queue` vì hai bảng này có secret.
- Trạng thái `succeeded` trong `cron.job_run_details` chỉ cho biết cron đã xếp request vào hàng đợi của pg_net, chưa chứng minh route trả 200. Câu đọc mã HTTP từ `net._http_response` chưa chạy.
- Theo code trong repo, route trả 401 trước khi ghi `data_sync_log`, nên giờ nào có log thì secret đúng. Production có thể chạy bản cũ hơn nên điều này chưa kiểm trên production.
- Job thời tiết được cron gọi đủ mọi giờ nhưng log thiếu 6/169 giờ, nên lỗi nằm ở request hoặc route, không ở cron.
- Trên Cloud không có job `sync-flood-hourly`, dù migration ngày 13/12 tạo job này ở trạng thái tắt.
- AI nhắc rằng checklist trong `Hao.md` ghi thiếu SHA triển khai thì giữ Blocked và cần chốt với Tiến. Hào quyết định ghi Pass. Mọi chỗ ghi Pass đều kèm câu “chưa xác định SHA production”.
