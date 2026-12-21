# PA5 · Võ Đình Cao Minh Hào — QA và trình bày

**Ưu tiên:** Chốt kết quả theo đúng SHA, làm rõ TC-T-03 và kiểm tra lại các phần còn thiếu. Mốc rà soát: 21/12/2026, `main@ccc1446`, **HOLD**. W10 ghi hạn 23/12; Hiếu xác nhận giờ nộp trên Moodle.

[PA5 cần cập nhật](https://docs.google.com/document/d/1s3f8w0kwpWyAgqMwN6V7FojXWpLVFCXLqXEu658bB-8/edit?tab=t.0) · [PA4 đã duyệt](https://docs.google.com/document/d/1CMeGU2wBpRw5DwQc1rka08P59ONGcgq4y1z0GUK0pM8/edit) · [Phân công Jira](../../docs/specs/2026-12-13-pa5/00-jira.md#võ-đình-cao-minh-hào)

## 1. Rà sổ kiểm thử và lỗi · DID-105, DID-116 · §3.1–3.3

- [ ] Dùng [sổ 34 ca](../../docs/specs/2026-12-13-pa5/17-so-34-ca.md) làm chỉ mục. Đính kèm sổ đã điền, mỗi ca có SHA, người chạy, thời điểm ICT, môi trường, kỳ vọng, thực tế, trạng thái, lỗi và bằng chứng ẩn danh. Giữ lịch sử chạy lại. Tách TC-C-01 khỏi 33 Must.
- [ ] **Trang 1 và §3.1:** Tách kết quả tổng hợp qua nhiều bản khỏi kết quả trên SHA cuối. `dfd643a`, `50b7732`, `ccc1446` có cùng cây mã nguồn. [PR #22](https://github.com/entidy06/DiDung-Air-quality-assessment-service/pull/22) và [#23](https://github.com/entidy06/DiDung-Air-quality-assessment-service/pull/23) ghi Cloud và VoiceOver chạy trên `4dba6a0`. Gắn log mới nếu đã kiểm tra lại.
- [ ] **TC-T-02:** Sửa “retried three times” thành “up to two retries, three attempts in total” theo [Open-Meteo](../../src/lib/open-meteo.ts#L48). Nhận quyết định PM2.5 `null` từ Tiến và bằng chứng retest từ Hiếu. Phân biệt kết quả thủ công với phạm vi test tự động.
- [ ] **TC-T-03:** Nhận bằng chứng scheduler từ Hiếu. Ghi riêng kết quả xác thực handler; phần `pg_cron` thiếu lịch sử job hoặc SHA triển khai giữ `Blocked`. Chốt trạng thái ca tổng với Tiến trước khi tính tỷ lệ.
- [ ] **TC-T-05:** Ghi “không thêm dự báo đã xác minh mới, giữ lượt hợp lệ cũ”. `issue_time` chỉ là `null` khi không có lượt đã xác minh khả dụng.
- [ ] **§3.3 D1–D8:** Đối chiếu từng lỗi với PR và lần kiểm tra lại thực tế. Sửa câu khẳng định toàn bộ D1–D3, D6–D8 đã retest trên `dfd643a`. Tách kiểm tra giao diện, Cloud và VoiceOver. Giữ D4 mở tới khi Hiếu cung cấp URL, SHA và kết quả kiểm tra đạt.

## 2. Bổ sung bằng chứng chất lượng · DID-113, DID-114 · §3.2, §3.4–3.6

- [ ] **TC-Q-01:** Điền sáu dòng bên dưới từ log gốc. Ghi SHA, môi trường, thời lượng, bước làm nóng cache và 50 người dùng đồng thời. So từng P95 với 2.000 ms. Nếu thiếu log, ghi phần chưa xác minh; chỉ đo lại trên môi trường được phép.

| API | Lần | Số request | Tỷ lệ lỗi | P95 (ms) | Đạt? |
|---|---:|---:|---:|---:|---|
| `/api/air-quality/current` | 1 | | | | |
| `/api/air-quality/current` | 2 | | | | |
| `/api/air-quality/current` | 3 | | | | |
| `/api/map/snapshot` | 1 | | | | |
| `/api/map/snapshot` | 2 | | | | |
| `/api/map/snapshot` | 3 | | | | |

- [ ] **TC-Q-03 và các ca Cloud:** Phối hợp Hiếu rà TC-T-04/07/09, kiểm tra phiên hết hạn, giới hạn đăng nhập và phục hồi. Tách kết quả callback giả lập với đăng nhập Google thật. Dùng tài khoản QA được phép, che thông tin riêng.
- [ ] **TC-UI-06/13/14:** Nhận minh chứng từ Đạt. Phân biệt nền Mapbox giả lập với tile thật. Ghi sai khác giữa chiều cao 850 px đã chạy và 390×844, 1440×900 trong PA4. Bổ sung hoặc ghi thiếu Firefox, reflow 320 px, zoom và VoiceOver sau lần sửa tương phản cuối.
- [ ] **§3.4:** Đối chiếu 134 Vitest (29 presentation, 52 API, 53 service) và PA4 API 17 đạt, 1 bỏ qua. Đo lại statement/branch coverage trên SHA cuối nếu có thể; nếu chưa đo, giữ nhãn `a2c2be4` cho hình và số liệu cũ.
- [ ] **§3.5–3.6:** Gắn trace hoặc ảnh cho TC-04-06, TC-04-02, TC-05-01, TC-05-05. Phân biệt Chromium smoke trên CI với 13 script PA4 Web chạy riêng. Ghi rõ mỗi ca bị bỏ qua và lý do.

## 3. Bàn giao kết luận và slide · DID-116, DID-121

- [ ] Nhận TC-Q-02 từ Tiến, 9 ca kỹ thuật từ Hiếu, 7 ca nghiệp vụ từ Tiến và 14 ca UI từ Đạt. Tổng hợp theo [quy tắc PA5](../../docs/specs/2026-12-13-pa5/05-thuc-thi-kiem-thu.md): thực thi = `(Pass + Fail) / 33`; tỷ lệ đạt = `Pass / (Pass + Fail)`. Nếu chỉ TC-T-03 chuyển sang Blocked, kết quả giả định là 31 Pass, 1 Blocked, 1 Not Run; chờ sổ thực tế trước khi công bố.
- [ ] Gửi Hiếu và Tiến một bảng thống nhất cho trang 1 và §3. Chỉ đề xuất phát hành khi thực thi đủ 33 Must, đạt ≥90%, không còn lỗi Critical/High mở và có xác nhận BA, QA, PM. Ghi rõ ngoại lệ nếu được duyệt.
- [ ] **§6–7:** Ráp slide tiếng Anh theo outline 16 trang, diễn tập 15 phút cùng Đạt và nhóm, mỗi người ít nhất 2 phút, dự trù tối đa 10 phút hỏi đáp. Gửi Hiếu slide, bản dự phòng, biên bản tập, đóng góp và AI log cá nhân.
