# Đầu việc triển khai bộ test PA4

**Trạng thái** Đã duyệt, đang triển khai · **Đầu vào** [Đặc tả](spec.md), [Kế hoạch](plan.md), [Danh mục test case](test-cases.md)

Mã T theo cấu trúc tasks của Spec Kit. Nhãn `[P]` đánh dấu đầu việc có thể tiến hành song song sau tiền đề chung. Nhãn UC hoặc NFR trỏ về nhóm trong danh mục.

## Giai đoạn 1 · Duyệt và chuẩn bị

- [x] T001 Duyệt phạm vi, kịch bản và cách chia CI/staging trong `spec.md`, `plan.md`, `test-cases.md`.
- [ ] T002 Chốt các kỳ vọng đang chờ trong `plan.md`, ưu tiên mã HTTP cho TC-07-04 và cách biểu diễn metadata thiếu trong TC-09-04/TC-10-05.
- [x] T003 Đối chiếu bản code được kiểm trong PA4 trước khi mở gate, ghi rõ ca sẵn sàng và ca thiếu tiền đề.
- [x] T004 Dựng fixture chung cho DB/provider/Auth, clock và tập users/locations. Tạo nhóm Unit/API/Web có thể chạy theo TC ID. Cập nhật dependency và CI theo kế hoạch đã duyệt.

## Giai đoạn 2 · Tự động hóa hành vi sẵn có

- [x] T005 [P] [UC-04, UC-15] Kiểm landing và các nhánh auth, định tuyến theo phiên/vai trò, callback mock và route guard. Thêm smoke theo `plan.md`.
- [ ] T006 [P] [UC-01, UC-02, UC-03, UC-09, UC-10] Kiểm dữ liệu đúng vị trí, phân loại, map/history hiện có, metadata, nhánh empty/stale/error và xử lý phản hồi sai thứ tự. Chạy các biến thể có đủ oracle.
- [x] T007 [P] [UC-06, UC-07] Kiểm threshold CRUD và thông báo hiện có ở API, gồm độc lập giữa hai owner, unread count và tính bền của mark-read.
- [x] T008 [P] [UC-08, UC-11] Kiểm ghi dữ liệu, lỗi provider, job auth, so sánh ngưỡng/độ mới và idempotency ở baseline. Kiểm dữ liệu lưu riêng khỏi số đếm candidate.
- [x] T009 [NFR-07] Thêm ma trận responsive 390/1440 px cho các màn đã có. Đưa Unit/API và Web smoke đã ổn định vào workflow PR sau khi xác nhận chạy được ở Node 22.

## Giai đoạn 3 · Đối chiếu bản build với yêu cầu trong PA4

- [ ] T010 [P] [UC-02, UC-08, UC-09] Kiểm PM2.5 của Open-Meteo phủ +1h đến +6h, chấp nhận giờ bổ sung, và kiểm thời điểm mô hình riêng theo D-07. Đối chiếu validation, reject/stale và retry theo PA3 bảng C6. Ghi kết quả theo từng biến thể.
- [ ] T011 [P] [UC-03, UC-05, UC-07, UC-10] Kiểm lịch sử 24 giờ theo phạm vi đã chốt, saved-location CRUD, SCR-07 và làm mới/thử lại từng thẻ. Ghi Blocked cho bước thiếu đường chạy.
- [ ] T012 [P] [UC-06, UC-11] Chạy biên hợp lệ theo metric, dữ liệu bị reject, đổi ngày UTC+7 và chống trùng qua DB. Ghi sai lệch và tiền đề còn thiếu theo từng ca.
- [ ] T013 [P] [NFR-04, NFR-07] Kiểm tương phản, focus, bàn phím và reflow trên build được bàn giao. Đối chiếu D-11 và cập nhật bằng chứng theo màn hình.

## Giai đoạn 4 · Tích hợp, nghiệm thu và báo cáo

- [ ] T014 [P] [UC-03, UC-04, UC-08, UC-11] Kiểm Mapbox, Supabase Auth/email, Google OAuth, lịch cron và thông báo do job tạo ở staging. Ghi trường hợp phụ thuộc chưa cấu hình.
- [ ] T015 [P] [UC-04, UC-05, UC-06, UC-07, UC-11, NFR-02, NFR-08] Chạy kiểm quyền A/B bằng tài khoản thường trên Cloud. Kiểm ràng buộc chống trùng khi job đồng thời và dọn fixture.
- [ ] T016 [P] [NFR-01, NFR-03] Thực hiện đo tải và buổi dùng thử theo mục tiêu được xác nhận.
- [x] T017 Giới hạn phạm vi chạy vào Must và NFR liên quan. Loại các ca thuộc tính năng tùy chọn chưa triển khai và giữ ca tham chiếu cho phần đã có.
- [ ] T018 Hào và Codex cùng nghiệm thu kết quả theo TC ID và ma trận FR/AC/NFR. Sau khi xác nhận, ghi kết quả Pass, Fail, Blocked và Deferred cùng bằng chứng vào báo cáo PA4.

## Phụ thuộc và thứ tự

T001 và T003 cần hoàn tất trước T004. T002 áp dụng cho assertion có kỳ vọng đang chờ. Giai đoạn 2 dùng fixture chung ở T004. Giai đoạn 3 chạy trên bản đang kiểm và ghi nhận ca sai yêu cầu hoặc thiếu đường chạy. Giai đoạn 4 cần build và staging có cấu hình phù hợp. T018 tổng hợp kết quả đã được rà và xác nhận.

## Phạm vi đã nối vào CI

44 mã TC trong danh mục có lượt chạy tự động, một số mã mới chạy các biến thể có sẵn trên baseline. Tên bài test chứa TC ID để lọc và đối chiếu. Kết quả của từng workflow được ghi theo commit chạy.

| Bộ test | Mã TC |
| --- | --- |
| [Unit định dạng và điều hướng](../../../tests/presentation.test.ts) | TC-01-03, TC-04-06, TC-09-01, TC-10-01, TC-10-05 |
| [API đọc dữ liệu và tài khoản](../../../tests/service-flows.test.ts) | TC-01-01/04, TC-02-04, TC-03-01/02/05, TC-04-07, TC-06-01/02/03/05, TC-07-01/02/03/04, TC-10-02 |
| [Đồng bộ và evaluator](../../../tests/service-flows.test.ts#L282) | TC-08-01/02/05/06, TC-11-01/02/03/05/06 |
| [Browser smoke Chromium](../../../tests/use-case-flows.e2e.ts) | TC-01-01/02/04, TC-02-03, TC-03-04, TC-04-01…06, TC-06-01, TC-09-01, TC-10-01/02/03/05, TC-15-01…04, TC-NFR-02 |

- TC-07-04 kiểm dữ liệu của A vẫn nguyên và B chỉ nhận lỗi chung. Assertion mã HTTP E2 vẫn theo mục cần chốt trong `plan.md`.
- TC-10-05 kiểm thời điểm thiếu và không hiển thị thời điểm lấy dữ liệu thay thế. Quyết định chi tiết về nguồn thiếu và việc giữ hoặc ẩn giá trị còn ở T002.
- TC-11-02 chạy các biến thể tuổi dữ liệu, dữ liệu tương lai/rỗng và null. Biến thể rejected phụ thuộc xác thực ở ingestion. TC-11-04 được kiểm theo UTC+7 trên bản hiện tại trong PA4.
- Các kết quả OAuth và tài khoản trong CI dùng dịch vụ giả lập. Các luồng xác minh email với provider, RLS, Mapbox thật và cron vẫn ở nhóm tích hợp.
- T006 có thêm kết quả TC-09-02 và TC-09-04 trong suite PA4. UC-05, dự báo PM2.5, lịch sử 24 giờ, SCR-07 và làm mới/thử lại từng thẻ được đối chiếu trong giai đoạn 3.

Chạy cục bộ sau `npm ci` và `npx playwright install chromium`: `npm test` chạy Unit/API. `npm run test:e2e` build và chạy app với fixture HTTP ở loopback. Workflow dùng bản build đã tạo với cấu hình fixture tương ứng.

Xác minh cục bộ trên `test/ci` với Node 22 và bản build dùng fixture. `npm ci`, typecheck, lint và build đạt. Vitest qua 73/73 lượt và Playwright Chromium qua 31/31 lượt. Kết quả GitHub Actions sẽ có khi nhánh được đưa lên PR.

## Kết quả sơ bộ cần nghiệm thu

Đã đối chiếu 25 ca Must/NFR ngoài bộ hồi quy CI và lưu kết quả thực thi, phạm vi chưa kiểm và điều kiện staging trong [remaining-cases.md](remaining-cases.md). Hai ca TC-02-01 và TC-11-04 ở lượt sơ bộ trước cũng đã được chạy lại trong suite PA4.

Các lỗi được yêu cầu theo dõi riêng nằm trong [sổ lỗi PA4](defects.md).
