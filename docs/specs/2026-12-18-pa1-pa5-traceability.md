# DiDung · Đặc tả truy vết PA1–PA5 tại `a2c2be4`

**Mục tiêu:** giúp người đọc xác định yêu cầu gốc, quyết định thay thế, vị trí thực thi và bằng chứng cần để đóng mỗi yêu cầu. [Hướng dẫn đọc repo](../tu-pa1-den-pa5.md) giải thích luồng sử dụng. Tài liệu này ghi nhận trạng thái ngày 18/12/2026, không thay đổi thiết kế, schema, mã nguồn, phạm vi nghiệm thu hay trạng thái Jira.

## 1. Căn cứ và quy tắc đối chiếu

| Đầu vào | Dùng để kết luận |
|---|---|
| [PA1 §3–4](../../pa/PA1/10-PA1.pdf), [PA2 §5 và RTM](../../pa/PA2/10-PA2.pdf) | Phạm vi, mức ưu tiên, người dùng và điều kiện chấp nhận. RTM là ma trận nối yêu cầu với các sản phẩm bàn giao. |
| [PA3 tr. 100–102](../../pa/PA3/10-PA3.pdf) | D-06 giữ nguyên AQI và gom bốn nhóm hiển thị; D-07 quy định mốc thời gian; D-08 đổi cách chống trùng; D-09 mô tả giao diện đích; D-10 hoãn UC-12/14; D-11 yêu cầu kiểm tra lại tương phản. |
| [PA4 PDF](../../pa/PA4/10-PA4.pdf), [PA4 đã review trên Drive](https://docs.google.com/document/d/1CMeGU2wBpRw5DwQc1rka08P59ONGcgq4y1z0GUK0pM8/edit) | Dùng §2.6, §4–5 và quyết định `401` trong bản Drive. [Danh mục đối chiếu](2026-12-13-pa5/17-so-34-ca.md) nối mã báo cáo với mã script; các ô ban đầu trong mẫu không phải kết quả PA5. |
| [Mã tích hợp](https://github.com/entidy06/DiDung-Air-quality-assessment-service/tree/a2c2be400be5b7006dfbf18779c1d2314611eb6e), [PA5 §2–4](../../pa/PA5/10-PA5.pdf) | Trạng thái quan sát ở từng lớp. `Done` trong Feature Status chỉ nói về hành vi cốt lõi ở môi trường ghi rõ. Nghiệm thu cần cả các ca phụ thuộc và xác nhận của nhóm. |

PA1 đề xuất quyết định phát hành cuối W10 (06/12), demo cuối W11 (13/12). [Báo cáo W10 thực tế](https://github.com/entidy06/DiDung-Air-quality-assessment-service/blob/a2c2be4/docs/management/weekly/W10-status.docx) dùng kỳ 10–16/12 và chốt số liệu 15/12. Vì vậy đối chiếu theo **ngày và SHA**, không ghép hai tuần chỉ vì cùng nhãn. [PR 19](https://github.com/entidy06/DiDung-Air-quality-assessment-service/pull/19) và [PR 20](https://github.com/entidy06/DiDung-Air-quality-assessment-service/pull/20) xảy ra sau mốc chốt. Hạn 23/12 theo W10; chưa đối chiếu biên nhận Moodle.

## 2. Ma trận yêu cầu chức năng

Mã ca rút gọn bỏ `TC-`. **Lệch**: đã thấy ít nhất một kết quả trái kỳ vọng. **Thiếu**: có ca chưa đủ bằng chứng, chưa kết luận toàn yêu cầu. **Đạt fixture**: các ca ánh xạ đã đạt trong môi trường mô phỏng. Xem kết quả cụ thể ở §4.

| PA1 · PA2 | UC và điều kiện chính | Điểm thực thi | PA4 | PA5 |
|---|---|---|---|---|
| F01 · FR-01 | UC-08. Thu thập đúng nguồn, đúng khu vực, có lịch và log | [Open-Meteo](../../src/lib/open-meteo.ts), [đồng bộ](../../src/app/api/sync/), [lịch](../../supabase/migrations/20261024045615_set_production_domain_for_cron_jobs.sql) | T-01/02/03 | Thiếu log tự chạy |
| F01 · FR-02 | UC-08/10/11. Bảo toàn số 0, đơn vị, thời gian và dữ liệu hợp lệ | [Nạp AQI](../../src/app/api/sync/air-quality-model/route.ts), [log](../../src/lib/supabase/data-sync-log.ts) | T-01/02/05, B-05, UI-11 | Thiếu bộ đầu vào và lượt CAMS thay đổi |
| F07 · FR-03 | UC-01/09/10. AQI, PM2.5, nhãn mô hình và giờ đúng vùng | [current](../../src/app/api/air-quality/current/route.ts), [presentation](../../src/lib/api/presentation.ts) | T-06, UI-04/09/10/11 | Thiếu đối chiếu hai vùng và chuỗi thử lại |
| F07 · FR-04 | UC-03/09/10. Cùng vùng trên bản đồ và lịch sử 24 h, 48 h, 7 ngày | [snapshot](../../src/app/api/map/snapshot/route.ts), [history](../../src/app/api/air-quality/history/route.ts), [useAirTrend](../../src/hooks/use-environment.ts) | T-08, UI-06/12 | Lệch D-09, DID-109 |
| F02 · FR-05 | UC-02/09/10. Mặc định PM2.5 từ giờ +1 đến +6 theo lượt phát hành | [forecast](../../src/app/api/air-quality/forecast/route.ts), [TrendCard](../../src/app/_components/experience/dashboard-experience.tsx) | T-05, UI-07/08 | Lệch D-07, DID-108 |
| F05 · FR-06 | UC-04. Đăng ký, đăng nhập, kết thúc phiên và bảo vệ dữ liệu | [callback](../../src/app/auth/callback/route.ts), [getViewer](../../src/lib/auth/authorization.ts), [kiểm phiên API](../../src/lib/api/require-user.ts) | T-04/07/09, UI-02/03, Q-03 | Lệch mã HTTP; thiếu Cloud |
| F05 · FR-07 | UC-05/06. CRUD đúng chủ sở hữu, đúng vùng và đúng ngưỡng | [khu vực](../../src/app/api/me/locations/route.ts), [ngưỡng](../../src/app/api/me/thresholds/route.ts), [validation](../../src/lib/api/validation.ts) | T-04, B-01/02/07 | Lệch mã HTTP; thiếu biên trên |
| F06 · FR-08 | UC-11. Chỉ tạo thông báo khi đủ điều kiện, chống trùng theo ngày ICT | [evaluate-alerts](../../src/app/api/jobs/evaluate-alerts/route.ts) | T-03, B-03/04/05 | Logic đạt fixture; thiếu lịch thật |
| F06 · FR-09 | UC-07. Danh sách, số chưa đọc và thao tác chỉ của chủ sở hữu | [notifications](../../src/app/api/me/notifications/route.ts), [đánh dấu đọc](../../src/app/api/me/notifications/%5Bid%5D/read/route.ts) | T-04, B-06 | Ca dùng chung T-04 lệch; B-06 thiếu ID hợp lệ |
| F07 · FR-10 | UC-01/02/03/10. Phân biệt đang tải, rỗng, cũ, lỗi và thử lại | [useApiResource](../../src/hooks/use-api-resource.ts), [Status](../../src/app/_components/experience/dashboard-experience.tsx) | UI-05/08/09/10/11 | Thiếu loading và chuỗi 503 |
| F07/F05 · FR-14 | UC-15. Khách hiểu mục đích, biết cần đăng nhập, mở được đăng ký | [trang chủ](../../src/app/page.tsx), [minh họa](../../src/hooks/use-landing-demo.ts) | UI-01 | Đạt fixture |

Ngoài 11 FR Must: FR-11/UC-12 (so sánh mô hình PM2.5) và FR-13/UC-14 (giám sát quản trị) hoãn theo D-10. FR-12/UC-13 là Could; [advisories](../../src/app/api/advisories/current/route.ts) đọc nội dung đã lưu. TC-C-01 đạt với nội dung mẫu. Không dùng kết quả này để khẳng định 9Router đang hoạt động trên Cloud.

## 3. Chất lượng và điều kiện cần bổ sung

| PA2 | Ca liên quan | Kết luận và giới hạn |
|---|---|---|
| NFR-01 Hiệu năng | Q-01 | Chưa đo. Cần môi trường được phép; ba lượt cho từng endpoint `current` và `map/snapshot` sau làm nóng cache, 50 người đồng thời, số request, tỷ lệ lỗi, P95 từng lượt ≤2 giây. |
| NFR-02 Quyền | T-03/04/07/09, B-02, Q-03 | T-04 lệch HTTP. Tách quyền gọi job, xác thực phiên và quyền trên từng bản ghi. |
| NFR-03 Dễ dùng | Q-02 | Chưa có 5 người dùng. Ít nhất 4/5 tự chọn khu vực và đọc AQI trong 60 giây. |
| NFR-04 Trợ năng | UI-14 | Chưa kiểm đầy đủ bàn phím, focus và tương phản WCAG 2.2 AA theo PA3 P1–P7. |
| NFR-05 Phục hồi | T-02/09, B-05, UI-08/09, Q-03 | Chưa đủ 100% lỗi mô phỏng. `500` rồi AQI 62 chưa chứng minh chuỗi AQI 42, `503`, thử lại, AQI 55. |
| NFR-06 Nguồn và giờ | T-01/02/05/06/08, UI-04 | Cần đối chiếu metadata khi CAMS đổi lượt và trên các cửa sổ lịch sử dài. |
| NFR-07 Responsive | UI-13 | Đạt fixture Chromium, khung 390×850 và 1440×850 không tràn ngang. |
| NFR-08 Riêng tư | T-04/07, B-01/06 | Fixture giữ dữ liệu chủ sở hữu ở các thao tác đã kiểm. Còn thiếu RLS Cloud A/B trên cùng SHA và bằng chứng đã che danh tính. |

## 4. Sổ kết quả tại mốc PA5

Ngày 18/12/2026, Linux, Node 22.24.0 khi chạy kiểm tra, fixture Supabase, Chromium, bản build `off`. Phân loại tạm theo hành vi quan sát. Dùng bộ dữ liệu tương đương khi bao phủ cùng hành vi; trường hợp thiếu biến thể bắt buộc ghi Blocked. Dù còn thiếu bước, một sai khác đã quan sát đủ để ghi Fail. Không suy từ trạng thái Jira ra kết quả.

| Trạng thái | Số Must | Mã PA4 |
|---|---:|---|
| Pass | 14 | T-06; UI-01/02/03/08/10/11/12/13; B-01/03/04/05/07 |
| Fail | 3 | T-04, UI-06, UI-07 |
| Blocked | 13 | T-01/02/03/05/07/08/09; UI-04/09; B-02/06; Q-01/03 |
| Not Run | 3 | UI-05/14; Q-02 |
| Tùy chọn | — | C-01 Pass, tách khỏi mẫu số 33 |

**PA4 §2.6:** thực thi `(14 + 3) / 33 = 51,52%`, mục tiêu 100%. Tỷ lệ đạt `14 / 17 = 82,35%`, mục tiêu ≥90%. Chưa đạt điều kiện phát hành. Nếu chạy đủ 33 ca thì cần tối thiểu 30 Pass, không còn lỗi Critical/High mở và có xác nhận BA, QA, PM. Xem từng quan sát ở [PA5 §3.2–3.3](../../pa/PA5/10-PA5.pdf).

### Ba ví dụ vì sao script đạt mà ca PA4 vẫn sai

1. **TC-T-04.** [TC-05-04](../../tests/requirements.pa4-api.ts) yêu cầu B sửa/xóa khu vực của A nhận `404`; [TC-06-05](../../tests/service-flows.test.ts) yêu cầu sửa ngưỡng trả `404`, xóa trả `204`. Fixture xác nhận dữ liệu A vẫn còn. PA4 Drive yêu cầu `401`. Đây là sai khác hợp đồng; bằng chứng hiện có chưa cho thấy rò rỉ dữ liệu. Riêng TC-07-04 dùng `N1/N0` nên bị chặn bởi `isRowId` trước truy vấn. Muốn chốt B-06 cần ID số hợp lệ thuộc A và phiên B.
2. **TC-UI-06.** [TC-03-03](../../tests/requirements.pa4-web.ts) kiểm lịch sử của vùng và múi giờ. Trace có biểu đồ “Lịch sử US AQI”, thiếu bộ chọn 48 giờ và 7 ngày. Đối chiếu `TrendCard` và `useAirTrend` cho thấy chưa có trạng thái chọn độ dài cửa sổ.
3. **TC-UI-07.** Cùng file, TC-02-02 chỉ kiểm hai lựa chọn chỉ số. Trace ban đầu ghi “Dự báo US AQI”. Với `issue_time` 08:00, điều kiện nghiệm thu yêu cầu sáu mốc PM2.5 09:00–14:00, loại +0, +7 và +12. API có thể trả nhiều hơn; ViewModel cần chọn đúng khoảng mặc định.

### Đếm đúng số lượt tự động

| Nguồn | Kết quả | Giới hạn |
|---|---|---|
| [Vitest mặc định](../../package.json) | 132 đạt: [29 unit](../../tests/presentation.test.ts), [52 API](../../tests/api-contracts.test.ts), [51 service](../../tests/service-flows.test.ts) | V8 5.1.2 cấp tạm cho lần đo, không thêm dependency. Phạm vi `src/lib/**/*.ts` và `src/app/api/**/route.ts`: 663/1.438 statements, 604/1.386 branches. |
| `npm run test:pa4:api` | 13 đạt, 1 bỏ qua | [Cloud RLS](../../tests/account-isolation.pa4-api.ts) thiếu phiên A/B staging. |
| `npm run test:e2e` | 32 đạt, 1 bỏ qua | [Smoke](../../tests/use-case-flows.e2e.ts) bỏ qua V7 khi tắt lớp ngập. |
| `npm run test:pa4:web` | 12 đạt | [Cấu hình](../../playwright.pa4.config.ts) loại `@optional`. Lần chạy lại có trace không cộng vào tổng. |
| `@optional` chạy riêng | 3 đạt | Bản cấu hình tạm bỏ `grepInvert`, chọn `@optional`: hai ca lời khuyên, một ca phân quyền admin. |

ESLint: 0 vấn đề; `tsc --noEmit` đạt. Build đầu dừng với cảnh báo bảo mật Next.js 16.4.2; chạy lại thành công trên cùng phiên bản. Rủi ro còn mở. [CI PR 21](https://github.com/entidy06/DiDung-Air-quality-assessment-service/actions/runs/50090596020/job/154435418427) đạt trên `d95f2ef`; số trong bảng lấy từ lần chạy riêng trên bản merge `a2c2be4`. [Cấu hình CI](../../.github/workflows/ci.yml) không bao gồm toàn bộ các dòng trên.

## 5. Bàn giao và quyết định còn mở

- **Hiếu, Tiến:** chốt cách xử lý mã HTTP và kiểm quyền trên Cloud. Xác minh SHA triển khai, phiên đăng nhập, Mapbox, cron và log. Ngày 18/12, [URL Vercel](https://didung-air-quality.vercel.app/) trả `/` 200, `/api/me` 401 cho khách, `/auth` và `/app` 404. Chưa thể gắn URL với bản đang chấm.
- **Đạt:** đối chiếu DID-108/109 với hai ca UI lệch; kiểm lại D-11. Video ≤10 phút cần URL xem được và ghi rõ dữ liệu mô phỏng. Phạm vi ngập cần quyết định riêng nếu đưa vào bản nộp.
- **Hào, Tiến:** hoàn tất ca thiếu, P95, UAT, phân loại lỗi và hồi quy. Mỗi lần chạy giữ mã ca, thời điểm ICT, SHA, môi trường, dữ liệu đã ẩn danh, kỳ vọng, thực tế, trạng thái, người xác nhận và PR sửa lỗi.
- **Cả nhóm:** [20 việc PA5](2026-12-13-pa5/00-jira.md) chia đều theo số việc; cần xác nhận phần trăm thực tế, giờ công và AI log từng người. Chỉ sau quyết định phát hành mới gắn tag, bàn giao tài khoản riêng, chốt video, slide và biên nhận. Không đưa mật khẩu vào báo cáo hoặc Git.
