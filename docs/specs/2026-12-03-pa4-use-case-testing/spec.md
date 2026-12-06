# Đặc tả bộ test theo use case PA4

**Nhánh làm việc** `test/ci` · **Ngày** 03/12/2026 · **Trạng thái** Đã duyệt, đang triển khai  
**Mốc đối chiếu code** `a255879`  
**Đọc cùng** [Test case chi tiết](test-cases.md) · [Kế hoạch chạy](plan.md) · [Đầu việc](tasks.md)

## User Scenarios & Testing

**P1 — Kiểm thử 12 use case Must.** Từ vai trò khách, người dùng và quản trị, kiểm tra quyền truy cập, dữ liệu hiển thị và thao tác đang dùng. Với hai luồng nội bộ UC-08 và UC-11, kích hoạt từng job theo hợp đồng và kiểm lại bản ghi. UC-09/10 được kiểm qua UC-01/02/03, nơi người dùng thực sự thấy nhãn và trạng thái.

**P2 — Xác nhận trên môi trường tích hợp.** Dùng staging và dữ liệu thử để xác nhận RLS, luồng thật với Supabase Auth/Google, Mapbox và lịch cron. Kiểm tra tương phản, bàn phím, responsive và các mục tiêu usability/performance đề xuất trong PA2.

Phạm vi chạy gồm Must và các NFR liên quan. [Ca tham chiếu Should/Could](test-cases.md#ca-tham-chiếu-ngoài-phạm-vi-chạy) chỉ lưu các kịch bản của lời khuyên AQI và quyền truy cập trang quản trị hiện hữu.

### Ma trận truy vết

| Use case | Phạm vi kiểm | FR | AC hoặc quyết định liên quan | Ca kiểm thử |
| --- | --- | --- | --- | --- |
| UC-01 | AQI/PM2.5 hiện tại và chọn vùng | FR-03, FR-10 | AC-F07-01/02/03/05, D-06 | [TC-01-01…04](test-cases.md#uc-01--xem-aqi-theo-khu-vực), TC-09, TC-10 |
| UC-02 | Dự báo PM2.5 và trạng thái dự báo | FR-05, FR-10 | AC-F02-01/02, D-07 | [TC-02-01…04](test-cases.md#uc-02--xem-dự-báo-pm25), TC-08-07, TC-09-03, TC-10-03/04 |
| UC-03 | Bản đồ và lịch sử theo vùng/khoảng thời gian | FR-04, FR-10 | AC-F07-04, D-09 | [TC-03-01…05](test-cases.md#uc-03--khám-phá-bản-đồ-và-lịch-sử), TC-09-02/04, TC-10-02/03/04 |
| UC-04 | Đăng nhập, đăng ký, OAuth và bảo vệ đích truy cập | FR-06 | AC-F05-01/02/04/05 | [TC-04-01…07](test-cases.md#uc-04--đăng-nhập-hoặc-đăng-ký), TC-15-03/04 |
| UC-05 | Xem/thêm/sửa/xóa khu vực theo tài khoản | FR-07 | AC-F05-05/06, BR-06, D-09 | [TC-05-01…05](test-cases.md#uc-05--quản-lý-khu-vực-đã-lưu), TC-NFR-05 |
| UC-06 | Tạo/sửa/bật/tắt/xóa ngưỡng | FR-07, hỗ trợ FR-08 | AC-F05-03/05/06 | [TC-06-01…05](test-cases.md#uc-06--cấu-hình-ngưỡng-cảnh-báo), TC-11-07, TC-NFR-05 |
| UC-07 | Danh sách thông báo, đếm và đánh dấu đã đọc | FR-09 | AC-F06-03/04/07, BR-06, D-09 | [TC-07-01…05](test-cases.md#uc-07--xem-thông-báo-trong-ứng-dụng), TC-11-07, TC-NFR-05 |
| UC-08 | Đồng bộ AQ/thời tiết, xác thực và lưu nguồn | FR-01, FR-02 | AC-F01-01…05, D-07, D-09 | [TC-08-01…09](test-cases.md#uc-08--thu-thập-và-kiểm-tra-dữ-liệu-nguồn) |
| UC-09 | Nguồn, thời gian, provenance qua màn hình cha | FR-03, FR-04, FR-05 | AC-F07-01/04, AC-F02-01, BR-02 | [TC-09-01…04](test-cases.md#uc-09--hiển-thị-nguồn-thời-gian-và-xuất-xứ), TC-01-01, TC-02-01 |
| UC-10 | Stale, thiếu dữ liệu, lỗi và thử lại qua màn hình cha | FR-10, FR-02 | AC-F02-02, AC-F07-02/03/05, D-07, D-09 | [TC-10-01…05](test-cases.md#uc-10--hiển-thị-stale-thiếu-dữ-liệu-và-lỗi), TC-02-03, TC-03-04 |
| UC-11 | Đánh giá ngưỡng và ghi thông báo | FR-08, FR-02 | AC-F06-01/02/05/06 cập nhật theo D-08 | [TC-11-01…07](test-cases.md#uc-11--đánh-giá-ngưỡng-và-tạo-thông-báo) |
| UC-15 | Landing công khai và đường dẫn đến auth | FR-14 | AC-FR14-01, SCR-01 | [TC-15-01…04](test-cases.md#uc-15--xem-trang-giới-thiệu) |

Các số rút gọn như TC-09/TC-10 trong ma trận trỏ tới nhóm tương ứng. NFR-01/03/04/07 có [ca dùng chung](test-cases.md#nfr--kiểm-tra-xuyên-use-case). NFR-02/08 có thêm ca theo UC-04/05/06/07 và job guards. NFR-05/06 nằm trong các ca UC-08/09/10 và xử lý lỗi nơi liên quan.

### Edge Cases

- Biên nhóm AQI, mẫu thiếu, mốc đúng/quá 3 giờ, dự báo giờ thứ 1/6/7, và đổi ngày tại nửa đêm Việt Nam.
- Phiên hết hạn, phản hồi tới sai thứ tự, lựa chọn không được hỗ trợ, lỗi mạng và lỗi ghi dữ liệu.
- Đồng bộ cùng khóa, job phát lại/đồng thời, và truy cập dữ liệu của tài khoản khác.

## Requirements

- **TR-001** Mỗi ca có mã riêng và sáu trường theo bài giảng. Truy vết ca về use case, luồng, FR/AC/BR/NFR hoặc quyết định phù hợp.
- **TR-002** Phân biệt kiểm UI, API và dữ liệu lưu khi một yêu cầu có nhiều tầng. Ca bảo vệ dữ liệu phải kiểm cả kết quả yêu cầu lẫn dữ liệu bị tác động.
- **TR-003** Dùng dữ liệu và đồng hồ cố định trong CI. Kiểm tra phụ thuộc thật trên staging hoặc UAT theo kế hoạch môi trường.
- **TR-004** Trong PA4, chạy các ca có đường kiểm trên bản đang nghiệm thu và đối chiếu với kỳ vọng đã duyệt. Ghi Fail khi thấy sai lệch, Blocked khi thiếu tiền đề và Deferred với phạm vi được hoãn.
- **TR-005** Tuân thủ PA3 D-06–D-11 khi đã có quyết định tương ứng. Các chi tiết còn chưa chốt được ghi trong [plan.md](plan.md#điểm-cần-chốt-khi-duyệt).
- **TR-006** Phạm vi kế hoạch này là kiểm thử chức năng và NFR đã nêu cho các use case. OpenAQ, ứng dụng dự báo ngập và các kênh thông báo email/SMS/push ngoài phạm vi PA2/PA3 đang xét.

## Success Criteria

- **SC-001** Ma trận bao phủ đủ 11 FR Must, 12 UC Must và truy vết NFR-01 đến NFR-08.
- **SC-002** Mỗi ca mô tả dữ liệu tái lập được, có thao tác đánh số và kỳ vọng quan sát được. Ca ghi dữ liệu nêu rõ kết quả sau khi đọc lại.
- **SC-003** Khi bộ test được thực thi, người duyệt thấy kết quả theo TC ID. Chỉ báo đạt trọn phạm vi Must khi các ca Must áp dụng đều qua và các quyết định còn mở đã được xử lý. Hào và Codex đối chiếu kết quả trước khi đưa vào báo cáo PA4.

## Assumptions

- Nội dung dùng bản PA2/PA3 Markdown đã cung cấp và đặc tả UC-15 do người dùng gửi. [PA2 trong repo](../../../pa/PA2/10-PA2.pdf) · [PA3 trong repo](../../../pa/PA3/10-PA3.pdf)
- Các ngưỡng NFR-01 và NFR-03 giữ trạng thái đề xuất của PA2.
- Kế hoạch được lưu theo cấu trúc feature của Spec Kit. Các template được tạo/giải bằng CLI 1.4.5 trong vùng tạm, rồi lưu bộ tài liệu dưới `docs/specs/` theo [AGENTS.md](../../../AGENTS.md). [Spec Kit Core Commands](https://github.github.io/spec-kit/overview/core.html)
