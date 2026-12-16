# Kết quả kiểm thử sơ bộ 25 ca Must/NFR ngoài CI

**Bản kiểm ngày 04/12/2026** Code sản phẩm `a255879`, build Next.js production, Node 22, fixture Supabase/Open-Meteo cục bộ và Chromium.  
**Nguồn kỳ vọng** [Danh mục test case](test-cases.md) dùng PA2 và PA3, đặc biệt D-07, D-08 và D-09. Phần này lưu kết quả trước khi nghiệm thu báo cáo PA4.

Suite dành cho PA4 đã thực thi **14 mã**, với **8 mã Fail**, **4 mã Pass** và **2 mã Pass phần đã chạy**. **6 mã Blocked** gồm 5 ca CRUD khu vực đã lưu và 1 ca RLS trên Supabase Cloud. Còn **5 ca test tay hoặc UAT**.

Kết quả theo lượt chạy: Vitest PA4 4 Pass, 4 Fail, 1 skip. Chromium PA4 4 Pass, 4 Fail, 1 skip. Bộ hồi quy CI chạy lại đạt 73/73 lượt Unit/API và 31/31 lượt Chromium.

## 14 mã đã thực thi

| Mã TC | Kết quả | Bằng chứng quan sát được |
| --- | --- | --- |
| TC-02-01 | **Pass · API** | API trả đủ điểm PM2.5 của L1 từ +1h đến +6h. Điểm +7h là giờ bổ sung được chấp nhận. Không trả điểm tại T0 hoặc của L2. Issue time được kiểm riêng ở TC-09-03. |
| TC-02-02 | **Fail · Web** | Đã mở SCR-03 sau đăng nhập. Không tìm thấy lựa chọn PM2.5 trong biểu đồ. Bước đổi chỉ số theo vùng chưa chạy được. |
| TC-03-03 | **Pass · API và Web** | Phạm vi đã chốt là 24 giờ. API trả điểm biên T0−24h và điểm mới hơn thuộc L1, loại điểm cũ hơn, tương lai và khác vùng. UI mở được biểu đồ Lịch sử của vùng đang chọn. |
| TC-06-04 | **Pass · Web** | Form chặn cả sáu giá trị sai biên. Chỉ AQI 1 và PM2.5 0,1 gửi yêu cầu lưu và đều nhận HTTP 201. |
| TC-07-05 | **Fail · Web** | Phiên thường mở `/notifications` được đưa đến khu ngưỡng. Không hiện trung tâm thông báo đã mô tả trong SCR-07. |
| TC-08-03 | **Fail · API** | Payload thử có `hourly_units.pm2_5 = "unsupported"` thay vì µg/m³. Route vẫn gửi lưu và ghi đè dòng cùng khóa trong fixture. Không có lý do từ chối trong log của lượt. |
| TC-08-04 | **Pass phần đã chạy · API/Model** | Giữ nguyên nguồn và hai timestamp. Hàm phân loại ở tầng tiêu thụ nhận đúng 3h là còn hạn và 3h01 là stale. Lượt này chưa xác nhận có trạng thái stale lưu riêng tại tầng đồng bộ. |
| TC-08-07 | **Fail · API** | Hai batch được gửi nhưng cả hai đều thiếu `domains=cams_global` và không có lượt đọc metadata trước/sau. Dừng ở kiểm tra điều kiện xác minh. |
| TC-08-09 | **Fail · API** | `POST /api/sync/air-quality-model` gặp HTTP 429 từ Open-Meteo giả lập. Job trả 500 sau một lần gọi nên không tới response thành công đã chuẩn bị. Đây là phép kiểm retry theo thiết kế PA3. |
| TC-09-02 | **Pass phần đã chạy · API và Web** | History và snapshot giữ đúng vùng/mốc. Trên Web có nhãn mô hình, giờ UTC+7 và nguồn bản đồ Open-Meteo/CAMS. Fixture không bật Mapbox thật nên chưa xác minh tooltip marker. |
| TC-09-03 | **Fail · Web** | Ca kiểm thời điểm chạy của mô hình **Open-Meteo** theo AC-F02-01 và D-07. Fixture có thời điểm chạy 08:00 UTC+7 và thời điểm tải khác. Biểu đồ dựng được nhưng không hiển thị thời điểm chạy của nguồn. |
| TC-09-04 | **Pass · Web** | Thẻ AQI báo thiếu thời điểm và không dùng thời điểm lấy dữ liệu thay thế. Nhãn Open-Meteo/CAMS phù hợp với luồng AQI một nguồn hiện tại. |
| TC-10-04 | **Fail · Web trên a255879** | Thẻ Chất lượng không khí tại `/app` hiện lỗi fixture 500 và chưa có nút Làm mới hoặc Thử lại. Ảnh do Hào gửi ngày 04/12 cho thấy nút **Làm mới ↻** trong thẻ thuộc giao diện câu chuyện. Ảnh xác nhận sự hiện diện của nút trên giao diện đó. Hành vi bấm nút sau lỗi 500 trên build của ảnh chưa được kiểm. |
| TC-11-04 | **Fail · API** | Job `POST /api/jobs/evaluate-alerts` tạo thông báo theo ngưỡng. Số thông báo thực tế 1, 1, 2 thay vì 1, 2, 2 theo D-08. Khóa ngày đổi lúc 00:00 UTC. |

Các lỗi TC-08-03, TC-08-07, TC-08-09 và TC-11-04 được lưu trong [sổ lỗi PA4](defects.md).

Ghi chú TC-06-04. Lượt kiểm cũ gọi trực tiếp API và handler chấp nhận giá trị sai biên. Kết quả hiện tại chỉ áp dụng cho form web theo phạm vi đã chốt.

## 6 mã Blocked

| Mã TC | Trạng thái | Lý do và việc còn thiếu |
| --- | --- | --- |
| TC-05-01, TC-05-02, TC-05-03, TC-05-04, TC-05-05 | **Blocked** | Đã kiểm bằng phiên A trên build thật. `GET /api/me/locations` trả 404. Cần đường CRUD khu vực đã lưu và UI tương ứng theo D-09 để chạy các bước xem, tạo, sửa, xóa, kiểm quyền và lỗi lưu. |
| TC-NFR-05 | **Blocked · đã viết automation Cloud** | Cần Supabase staging có 2 tài khoản test và dữ liệu riêng từng tài khoản trong profiles, user_locations, alert_thresholds, notifications. Lượt hiện tại skip vì thiếu cấu hình staging. Suite dùng publishable key và hai phiên người dùng, đồng thời tạo một ngưỡng thử dùng riêng cho phép kiểm sửa/xóa rồi dọn theo ID. |

## 5 ca test tay và nghiệm thu

| Mã TC | Phần Hào thực hiện |
| --- | --- |
| TC-08-08 | Đối chiếu actual schedule và log của một chu kỳ cron thật trên staging. |
| TC-11-07 | Xác nhận thông báo do job thật tạo, hiển thị cho đúng tài khoản và giữ trạng thái đã đọc. Cần SCR-07 và cron staging hoạt động. |
| TC-NFR-01 | Kiểm tay tương phản, focus và bàn phím ở các màn hình bàn giao. |
| TC-NFR-03 | Đo độ trễ trên staging theo kịch bản k6 với cache có sẵn. |
| TC-NFR-04 | Điều phối bài dùng thử chọn khu vực và đọc AQI với 5 người đại diện. |

## Chạy lại

- `npm run test:pa4:api` chạy ca API/Model và tự kiểm điều kiện staging cho TC-NFR-05.
- `npm run test:pa4:web` chạy trên build với fixture HTTP và dùng `grepInvert` để loại ca có nhãn `@optional`. Trace ca lỗi nằm trong `test-results-pa4/`. [Playwright grepInvert](https://playwright.dev/docs/api/class-testconfig#test-config-grep-invert)
- Hai lệnh PA4 trả mã lỗi khi phát hiện sai lệch. CI trên PR tiếp tục dùng `npm test` và `npm run test:e2e` cho bộ hồi quy hiện hữu.
- TC-NFR-05 đọc `PA4_STAGING_SUPABASE_URL`, `PA4_STAGING_SUPABASE_PUBLISHABLE_KEY`, `PA4_STAGING_USER_A_EMAIL`, `PA4_STAGING_USER_A_PASSWORD`, `PA4_STAGING_USER_B_EMAIL`, `PA4_STAGING_USER_B_PASSWORD` từ môi trường. Chạy riêng bằng `npm run test:pa4:api -- -t TC-NFR-05`.

Nguồn triển khai test runner và kiểm quyền. [Vitest include](https://vitest.dev/config/include) · [Playwright configuration](https://playwright.dev/docs/test-configuration) · [Supabase RLS](https://supabase.com/docs/guides/database/postgres/row-level-security)
