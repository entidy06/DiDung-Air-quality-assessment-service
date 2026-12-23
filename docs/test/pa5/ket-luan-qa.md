# Kết luận QA PA5 · bảng thống nhất cho trang 1 và §3

**Q4 · DID-116 · cập nhật 23/12/2026 · `main@6b7d006` · đề xuất phát hành (GO).** Gửi Hiếu (PM) và Tiến (BA) để chốt số trên trang 1 và §3 của [báo cáo PA5](https://docs.google.com/document/d/1s3f8w0kwpWyAgqMwN6V7FojXWpLVFCXLqXEu658bB-8/edit?tab=t.0). Chi tiết từng ca ở [sổ 34 ca](so-34-ca.md).

## Cần hai bạn trả lời

TC-T-03 đã chốt **Pass** ngày 21/12 (Hào), dựa trên lịch sử cron đọc từ Supabase Cloud: 4 job chạy đủ mọi giờ từ 11/12 đến 21/12, 0 thất bại ([bằng chứng](evidence/cloud-2026-12-21/)). Chưa xác định được SHA production.

TC-Q-02 đã chốt **Pass** ngày 23/12 (Hào): 5 người được mời, 5/5 đạt, thời gian trung bình 48 giây. Chưa lưu bảng thời gian từng người P1–P5, chưa ghi ngày thử, môi trường và SHA.

1. **Tiến:** có đồng ý quy tắc “PM2.5 `null` thì bỏ cả dòng của giờ đó, kể cả khi US AQI hợp lệ” không (TC-T-02, D7, TC-08-03)?
2. ~~**Hiếu:** gửi URL, SHA triển khai và kết quả đạt của `/auth`, `/app` để đóng D4.~~ D4 đóng ngày 23/12: production trả `/auth` 200, `/app` 307 về đăng nhập. SHA triển khai chính xác vẫn chưa có; Hiếu gửi nếu lấy được từ Vercel.
3. ~~**Hiếu và Tiến:** xác nhận BA, PM cho kết luận release.~~ BA, QA và PM đã xác nhận ngày 23/12 (Hào báo).

## Số cho trang 1 và §3.1

| Mục | Giá trị đề xuất | Nguồn |
|---|---|---|
| Bản ứng viên | `main@6b7d006` (tree `e3c6d21`), 22 commit sau `ccc1446` qua PR #24–#28. Chưa gắn tag. Bản kiểm đủ 33 ca là `ccc1446`, cùng tree với `dfd643a` và `50b7732` | `git rev-parse <sha>^{tree}` |
| Chạy lại tự động trên `6b7d006` (23/12) | tsc, ESLint, Vitest 137/137, PA4 API 17 + 1 bỏ qua, build, smoke 36 + 1 bỏ qua, PA4 Web 13/13 | [log R7](evidence/6b7d006/) |
| Cộng dồn qua `5eea3ca`, `4dba6a0`, cây cuối | 33 Pass, 0 Fail, 0 Blocked, 0 Not Run | [sổ](so-34-ca.md#tổng-hợp) |
| Tỷ lệ thực thi | 33/33 = 100%, mục tiêu 100% | (Pass + Fail) / 33 |
| Tỷ lệ đạt | 33/33 = 100%, mục tiêu ≥ 90% | Pass / (Pass + Fail) |
| Chạy lại đủ trên cây cuối (21/12) | 25 ca, fixture | [log R4](evidence/ccc1446/) |
| Phần Cloud, VoiceOver, tải mới chạy ở `4dba6a0` | T-04, T-07, T-09, UI-14, Q-01, Q-03 | [log Cloud](evidence/4dba6a0/) |
| TC-C-01 tùy chọn | Pass trên `ccc1446`, không tính vào 33 | [log](evidence/ccc1446/12-optional.log) |
| Lỗi Critical/High còn mở | Không. D4 đóng ngày 23/12 | [kiểm route](evidence/6b7d006/08-production-routes.txt) |

Theo tầng: Unit 1/1. Integration 8/8. System 14/14. Acceptance 10/10.

## Đối chiếu lỗi D1–D8

| ID | Lỗi | Mức | PR, commit | Kiểm tra lại thực tế | Trạng thái |
|---|---|---|---|---|---|
| D1 | B thao tác mục của A nhận 404/204 thay vì 401 (T-04, B-06) | Medium · P1 | [#23](https://github.com/entidy06/DiDung-Air-quality-assessment-service/pull/23): `dfac0a7`, `bf68ffd` | Fixture: `dfd643a`, `ccc1446` trả 401 cho cả 6 thao tác, câu báo mục không còn tồn tại hiện đúng. Cloud: chỉ chạy ở `4dba6a0`, cả 5 thao tác trả 401 | Fixed. Jira DID-123 vẫn To Do |
| D2 | Thiếu lịch sử 48 giờ, 7 ngày (UI-06) | High · P1 | [#22](https://github.com/entidy06/DiDung-Air-quality-assessment-service/pull/22): `5eea3ca` | `ccc1446`: lịch sử 24 giờ, 48 giờ, 7 ngày đúng khu vực, bản đồ dùng style Mapbox giả lập. Tile thật chưa kiểm | Fixed. DID-130 vẫn In review |
| D3 | Lần mở đầu không phải PM2.5 giờ +1 đến +6 (UI-07) | High · P1 | [#22](https://github.com/entidy06/DiDung-Air-quality-assessment-service/pull/22): `5eea3ca` | `ccc1446`: 09:00–14:00 từ lượt phát hành 08:00 | Fixed. DID-133 vẫn In review |
| D4 | `/auth`, `/app` trên Vercel trả 404 | High · P1 | [#26](https://github.com/entidy06/DiDung-Air-quality-assessment-service/pull/26): `2a53414` (route `/app/[[...section]]`) | 21/12 19:27 ICT: `/auth` 404, `/app` 404. 23/12 20:58 ICT: `/` 200, `/auth` 200, `/app` 307 về `/auth?next=/app`, `/api/locations` 401. Production khớp route của PR #26. Phiên đã đăng nhập trên production chưa kiểm | Fixed. DID-124 chưa cập nhật |
| D5 | Mưa thiếu hiện thành 0 | Medium · P2 | [#20](https://github.com/entidy06/DiDung-Air-quality-assessment-service/pull/20): `3166572` | `ccc1446`: 7 ca hồi quy mưa trong `presentation.test.ts` đạt. Không thuộc 33 ca Must | Fixed |
| D6 | Lưu được ngưỡng cho khu vực đã tắt (B-07) | Medium · P2 | [#23](https://github.com/entidy06/DiDung-Air-quality-assessment-service/pull/23): `40ca5bb` | `dfd643a`, `ccc1446`: khu vực tắt, không tồn tại, sai định dạng trả 400, không tạo ngưỡng | Fixed |
| D7 | PM2.5 `null` ghi đè số đã lưu (T-02) | High · P1 | [#23](https://github.com/entidy06/DiDung-Air-quality-assessment-service/pull/23): `46e8bf6` | `4dba6a0`, `dfd643a`, `ccc1446`: 18,4 giữ nguyên. Chỉ probe tạm kiểm, repo chưa có test tự động. Hiếu chưa gửi lần kiểm riêng | Fixed, chờ Tiến xác nhận quy tắc |
| D8 | Nút đang chọn ở biểu đồ 4,32:1, dưới AA (UI-14) | Medium · P2 | [#23](https://github.com/entidy06/DiDung-Air-quality-assessment-service/pull/23): `4dba6a0` (4,79:1), `30a0252` (5,24:1) | `dfd643a`, `ccc1446`: 20 lượt axe 0 vi phạm, bàn phím đạt. VoiceOver chỉ ở `4dba6a0`, trước lần đổi màu cuối | Fixed |

Câu cũ ở §3.3 “D1–D3 and D6–D8 were retested on dfd643a” chưa đúng: D2, D3 chạy lại trên `5eea3ca` và `ccc1446`, không chạy trên `dfd643a`; Cloud của D1 và VoiceOver của D8 chỉ có ở `4dba6a0`.

**Quan sát chưa mở lỗi**, chờ Hiếu quyết:

- Job thời tiết thiếu log 6/169 giờ trên Cloud dù cron gọi đủ mọi giờ, nên lỗi nằm ở request hoặc route, không ở cron.
- Cloud không có job `sync-flood-hourly`. Migration ngập ngày 13/12 có thể chưa áp lên Cloud.
- Job lời gợi ý thất bại 169/169 lần vì 9Router trả 401, lần thành công cuối 16/11/2026.
- Hai câu báo giới hạn đăng nhập hiện tiếng Anh.

## Điều kiện phát hành PA4 §2.6

| Điều kiện | Hiện trạng | Đạt? |
|---|---|---|
| Thực thi đủ 33 ca Must | 33/33. Q-02 đạt 5/5 ngày 23/12 | Đạt |
| Tỷ lệ đạt ≥ 90% | 100% số ca đã chạy | Đạt |
| Không còn Critical/High mở | D4 đóng ngày 23/12 | Đạt |
| BA, QA, PM xác nhận | Đã xác nhận ngày 23/12 (Hào báo) | Đạt |

**Kết luận đề xuất:** nhóm thực thi 33/33 ca Must trên `ccc1446`, đạt 33/33. Bộ kiểm thử tự động chạy lại trên `main@6b7d006` ngày 23/12 và đạt hết. D4 đã đóng, BA, QA và PM đã xác nhận ngày 23/12. Cả bốn điều kiện PA4 §2.6 đạt, đề xuất **phát hành (GO)** `main@6b7d006`.

Giới hạn còn ghi: SHA production chính xác chưa xác định; phiên đã đăng nhập trên production chưa kiểm; probe tạm, axe, Cloud và VoiceOver chưa chạy lại trên `6b7d006`; phần Cloud của T-04, T-07, T-09, Q-01, Q-03 vẫn ở `4dba6a0`.

## Việc còn lại theo người

| Người | Việc | Để làm gì |
|---|---|---|
| Hiếu | Gửi SHA production từ Vercel nếu lấy được (D4 đã đóng 23/12). Xem vì sao Cloud chưa có job ngập. Chạy lại T-04, T-07, T-09, Q-03 trên Cloud với bản cuối. Xác nhận môi trường được phép thử tải cho Q-01. Kiểm lại T-02 | Gắn production và lịch chạy T-03 với SHA, đưa phần Cloud về cây cuối |
| Tiến | Chốt quy tắc PM2.5 `null`. Gửi phiếu P1–P5 của TC-Q-02 nếu còn giữ. Đã xác nhận BA ngày 23/12 | Có bằng chứng cho Q-02 |
| Đạt | Tile Mapbox thật cho UI-06. Firefox, zoom 200%, reflow 320 px cho trang chủ và đăng nhập (UI-13; dashboard 320 px đã đạt). VoiceOver sau `30a0252` cho UI-14 | Gỡ các giới hạn đang ghi trong §3.2 |
| Hào | Chốt T-03 = Pass ngày 21/12 từ lịch sử cron. Hình 2 trong Doc đã thay bằng [ảnh `ccc1446`](evidence/ccc1446/coverage/hinh-2-ccc1446.png) ngày 21/12. Nhận kết quả từ ba bạn, cập nhật sổ, tính lại tỷ lệ. Đã xác nhận QA ngày 23/12 | Chốt §3 |

Mọi Jira liên quan (DID-123, DID-130, DID-133, DID-136) chưa cập nhật trạng thái sau khi PR #22, #23 được merge.
