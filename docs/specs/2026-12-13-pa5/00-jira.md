# Phân công Jira đã duyệt • PA5 DiDung

**Ngày 13/12/2026** · Đã tạo 20 Task theo bản duyệt, 5 mỗi người. Mã H/T/D/Q nối các tài liệu với Jira. Giữ nguyên issue cũ, để trống hạn nộp vì chưa xác minh Moodle. [Xem 20 task trên Jira](https://ntdat2428.atlassian.net/issues/?jql=project%20%3D%20DID%20AND%20key%20%3E%3D%20DID-103%20AND%20key%20%3C%3D%20DID-122%20ORDER%20BY%20key%20ASC).

- [DID-24](https://ntdat2428.atlassian.net/browse/DID-24) nhận 16 việc về sản phẩm, kiểm thử, triển khai và hồ sơ PA5.
- [DID-25](https://ntdat2428.atlassian.net/browse/DID-25) nhận T5, D4, D5, Q5. URL video của D4 cũng phải có trong mục Deployment của báo cáo.
- [DID-61](https://ntdat2428.atlassian.net/browse/DID-61) đã có bằng chứng đăng nhập cũ. [DID-99](https://ntdat2428.atlassian.net/browse/DID-99) theo dõi EDA PM2.5 riêng. Không tạo trùng hay tự đổi hai việc này.

## Cách đọc

**A** chốt phạm vi và mở PR · **B** hoàn thiện sản phẩm và triển khai sớm · **C** đo, nghiệm thu và sửa lỗi · **D** phát hành, quay video, tổng kết · **E** tập trình bày và bàn giao. Đây là mốc bàn giao nội bộ. Có thể mời người dùng, chuẩn bị slide, lời dẫn và nháp báo cáo từ A. Phụ thuộc bên dưới là đầu vào cần có khi kết luận, không bắt tất cả chờ để khởi động.

Tóm tắt Jira dùng dạng **PA5 – [mã] Tiêu đề**. Các trường đã điền gồm Task, epic cha, assignee và priority. Mốc, phụ thuộc, reviewer và tiêu chí thuộc phần mô tả. Mỗi người đính kèm bằng chứng đã che dữ liệu riêng, ghi SHA nếu liên quan, ghi AI log và nhờ reviewer khác người làm xác nhận. Không thay đổi quy trình Jira hay tạo liên kết chặn tự động.

| Mã | Jira | Việc | Chủ trì | Review | Epic | Ưu tiên | Mốc |
|---|---|---|---|---|---|---|---|
| H1 | [DID-104](https://ntdat2428.atlassian.net/browse/DID-104) | Tích hợp mã nguồn và xác nhận CI trên PR | Hiếu | Hào | DID-24 | High | A |
| H2 | [DID-106](https://ntdat2428.atlassian.net/browse/DID-106) | Hoàn thiện API và kiểm tra TC-T-01 đến TC-T-09 | Hiếu | Tiến | DID-24 | High | B |
| H3 | [DID-107](https://ntdat2428.atlassian.net/browse/DID-107) | Triển khai ứng viên và xác minh dịch vụ thật | Hiếu | Hào | DID-24 | High | B |
| H4 | [DID-117](https://ntdat2428.atlassian.net/browse/DID-117) | Chốt release, README và hướng dẫn sử dụng | Hiếu | Đạt | DID-24 | High | D |
| H5 | [DID-122](https://ntdat2428.atlassian.net/browse/DID-122) | Tổng hợp báo cáo, đóng góp, AI log và nộp PA5 | Hiếu | Tiến | DID-24 | High | E |
| T1 | [DID-103](https://ntdat2428.atlassian.net/browse/DID-103) | Chốt phạm vi và ma trận yêu cầu PA2–PA5 | Tiến | Hiếu | DID-24 | High | A |
| T2 | [DID-110](https://ntdat2428.atlassian.net/browse/DID-110) | Nghiệm thu nghiệp vụ TC-B-01 đến TC-B-07 | Tiến | Hào | DID-24 | High | C |
| T3 | [DID-111](https://ntdat2428.atlassian.net/browse/DID-111) | Tổ chức kiểm thử với 5 người dùng cho TC-Q-02 | Tiến | Đạt | DID-24 | High | C |
| T4 | [DID-115](https://ntdat2428.atlassian.net/browse/DID-115) | Chốt Feature Status và viết phần Implementation | Tiến | Đạt | DID-24 | High | C |
| T5 | [DID-118](https://ntdat2428.atlassian.net/browse/DID-118) | Tổng kết kế hoạch và thực tế, Waterfall, Scrum và AI | Tiến | Hiếu | DID-25 | Medium | D |
| D1 | [DID-108](https://ntdat2428.atlassian.net/browse/DID-108) | Hoàn thiện dự báo PM2.5 mặc định từ giờ +1 đến +6 | Đạt | Tiến | DID-24 | High | B |
| D2 | [DID-109](https://ntdat2428.atlassian.net/browse/DID-109) | Hoàn thiện bản đồ và lịch sử 24h, 48h, 7 ngày | Đạt | Hiếu | DID-24 | High | B |
| D3 | [DID-112](https://ntdat2428.atlassian.net/browse/DID-112) | Thực thi 14 ca giao diện và kiểm tra accessibility | Đạt | Hào | DID-24 | High | C |
| D4 | [DID-119](https://ntdat2428.atlassian.net/browse/DID-119) | Quay video toàn bộ Must-have và bàn giao URL | Đạt | Tiến | DID-25 | High | D |
| D5 | [DID-120](https://ntdat2428.atlassian.net/browse/DID-120) | Chuẩn bị và diễn tập live demo tình huống đi ra ngoài | Đạt | Hào | DID-25 | High | E |
| Q1 | [DID-105](https://ntdat2428.atlassian.net/browse/DID-105) | Mở sổ 34 ca kiểm thử và theo dõi lỗi | Hào | Tiến | DID-24 | High | A |
| Q2 | [DID-113](https://ntdat2428.atlassian.net/browse/DID-113) | Đo unit coverage và hiệu năng TC-Q-01 | Hào | Hiếu | DID-24 | High | C |
| Q3 | [DID-114](https://ntdat2428.atlassian.net/browse/DID-114) | Xác minh 4 kịch bản Playwright và TC-Q-03 | Hào | Đạt | DID-24 | High | C |
| Q4 | [DID-116](https://ntdat2428.atlassian.net/browse/DID-116) | Tổng hợp kết quả, kiểm tra hồi quy và kết luận release | Hào | Tiến | DID-24 | High | C |
| Q5 | [DID-121](https://ntdat2428.atlassian.net/browse/DID-121) | Ráp slide, điều phối diễn tập và chuẩn bị vấn đáp | Hào | Hiếu | DID-25 | Medium | E |

## Trương Lê Trung Hiếu

### H1 · Tích hợp mã nguồn và xác nhận CI trên PR

DID-24 · High · Mốc A · Hào review · Có thể bắt đầu ngay · Đọc mục 04, 08 trong [mục lục](README.md).

So sánh main với 4aa13ac và ace946d, chọn thay đổi cần giữ, tránh nhập lại phần đã có. Ghi SHA ứng viên và các bước CI.

**Bàn giao** — PR có review, link và ảnh lần chạy thành công có build và unit test, ảnh ESLint mới nhất, ghi rõ lỗi đã sửa. Đối chiếu SHA sau merge.

### H2 · Hoàn thiện API và kiểm tra TC-T-01 đến TC-T-09

DID-24 · High · Mốc B · Tiến review · Đầu vào từ H1, T1 · Đọc mục 03, 05, 09 trong [mục lục](README.md).

Đối chiếu hợp đồng 401/404, nguồn và thời điểm CAMS, dữ liệu lịch sử, OAuth, bảo vệ bản ghi và đồng bộ. Phối hợp Đạt về dữ liệu cho D1/D2.

**Bàn giao** — Có kết quả từng mã kèm SHA, phản hồi đã che dữ liệu và PR sửa lỗi. Tách xác thực handler với chạy cron tự động, bổ sung minh chứng từ H3 trước khi kết luận.

### H3 · Triển khai ứng viên và xác minh dịch vụ thật

DID-24 · High · Mốc B · Hào review · Đầu vào từ H1 · Đọc mục 09 trong [mục lục](README.md).

Tạo bản chạy được sớm, ghi URL và SHA. Kiểm tra tài khoản QA, OAuth, Mapbox, Supabase và lịch đồng bộ. Cập nhật bản triển khai sau mỗi đợt sửa.

**Bàn giao** — Có đối chiếu URL với SHA, kết quả smoke, log lịch chạy và dữ liệu đầu ra. Nêu rõ dịch vụ nào chỉ giả lập hoặc bị chặn. Không công khai khóa.

### H4 · Chốt release, README và hướng dẫn sử dụng

DID-24 · High · Mốc D · Đạt review · Đầu vào từ Q4, T4 · Đọc mục 09, 15 trong [mục lục](README.md).

Chốt phiên bản đã được BA, QA, PM duyệt. Đối chiếu code, môi trường và tài khoản giảng viên. Bổ sung hướng dẫn cài đặt, sử dụng, khôi phục và giới hạn.

**Bàn giao** — Tag trỏ đúng SHA đã nghiệm thu, release notes và README có thể làm theo. Người khác mở được URL và dùng được tài khoản QA qua kênh riêng.

### H5 · Tổng hợp báo cáo, đóng góp, AI log và nộp PA5

DID-24 · High · Mốc E · Tiến review · Đầu vào từ H4, T5, D4, Q5 · Đọc mục 14, 15 trong [mục lục](README.md).

Xác nhận hạn và định dạng trên Moodle ngay khi bắt đầu. Thu phần viết và chứng cứ từng người, ráp báo cáo theo mẫu, kiểm tra mục lục, quyền xem và gói nộp.

**Bàn giao** — Phần trăm được xác nhận đủ 100%, AI log đã rà soát. Có bản duyệt cuối, liên kết đã kiểm tra và biên nhận sau khi người phụ trách nộp.

## Trần Minh Tiến

### T1 · Chốt phạm vi và ma trận yêu cầu PA2–PA5

DID-24 · High · Mốc A · Hiếu review · Có thể bắt đầu ngay · Đọc mục 02, 03 trong [mục lục](README.md).

Lấy PA4 Google Docs đã review làm mốc. Nối FR/NFR, UC, quyết định PA3 và mã TC. Ghi chỗ khác biệt với PDF, đặc biệt 401/404, D-07 và D-09.

**Bàn giao** — Đủ 11 FR và 8 NFR, phân biệt Must/optional, có quyết định cho sai khác hoặc người xử lý và ảnh hưởng. Xác nhận cơ sở 33 ca Must.

### T2 · Nghiệm thu nghiệp vụ TC-B-01 đến TC-B-07

DID-24 · High · Mốc C · Hào review · Đầu vào từ T1, H2, H3 · Đọc mục 03, 05, 06 trong [mục lục](README.md).

Đối chiếu lưu khu vực, ngưỡng, cảnh báo, quyền xem thông báo và chống trùng theo ngày Việt Nam. Lập lỗi khi khác kỳ vọng.

**Bàn giao** — Bảy kết quả có bằng chứng trên bản tích hợp, liên kết defect và retest nếu có. BA ghi kết luận cho FR-07 đến FR-09.

### T3 · Tổ chức kiểm thử với 5 người dùng cho TC-Q-02

DID-24 · High · Mốc C · Đạt review · Đầu vào từ T1, H3 · Đọc mục 07 trong [mục lục](README.md).

Mời người tham gia sớm, xin đồng ý, chuẩn bị cùng điểm bắt đầu. Đo thời gian chọn khu vực và đọc AQI mà không hướng dẫn.

**Bàn giao** — Bảng ẩn danh 5 lượt, thời gian, thành công và trợ giúp. Kết luận theo ngưỡng ít nhất 4/5 hoàn thành trong 60 giây, ghi hạn chế.

### T4 · Chốt Feature Status và viết phần Implementation

DID-24 · High · Mốc C · Đạt review · Đầu vào từ T1, H1, H2, D1, D2 · Đọc mục 03, 04 trong [mục lục](README.md).

Đối chiếu MVVM với source, thiết kế với bản chạy, thống kê PR/review, lấy 1–2 góp ý có thay đổi thực tế và kết quả static analysis.

**Bàn giao** — Bảng trạng thái từng UC có nguồn, ưu tiên, giới hạn. Có lý do lệch PA3 và liên kết PR, ảnh, kết quả. Cập nhật sau retest trước H4.

### T5 · Tổng kết kế hoạch và thực tế, Waterfall, Scrum và AI

DID-25 · Medium · Mốc D · Hiếu review · Đầu vào từ T4, Q4 · Đọc mục 13, 14 trong [mục lục](README.md).

Đối chiếu PA1 với weekly, Jira, Git và xác nhận thành viên về lịch, effort, scope. Phân tích một vấn đề quy trình và một ví dụ AI có ích hoặc gây sai lệch.

**Bàn giao** — Có bảng planned/actual, nguồn và phần thiếu, nêu việc làm tốt, chưa tốt, thay đổi cụ thể cho sprint. Cung cấp nội dung slide tổng kết.

## Nguyễn Thành Đạt

### D1 · Hoàn thiện dự báo PM2.5 mặc định từ giờ +1 đến +6

DID-24 · High · Mốc B · Tiến review · Đầu vào từ T1, H1 · Đọc mục 03, 04, 05 trong [mục lục](README.md).

Đối chiếu D-07 với API và giao diện. Phối hợp Hiếu về issue_time, đơn vị, nguồn và trạng thái thiếu dự báo. Xin duyệt bản vẽ trước khi sửa UI.

**Bàn giao** — Bản tích hợp mở đúng metric và cửa sổ giờ phát hành, không gán giờ tải thay giờ phát hành. Đính kèm PR và kết quả TC-UI-07/08, TC-T-05.

### D2 · Hoàn thiện bản đồ và lịch sử 24h, 48h, 7 ngày

DID-24 · High · Mốc B · Hiếu review · Đầu vào từ T1, H1 · Đọc mục 03, 04, 05 trong [mục lục](README.md).

Đối chiếu D-09, xác nhận bản vẽ bộ chọn trước khi sửa UI. Đồng bộ khoảng thời gian, khu vực, biểu đồ và khả năng chọn khi bản đồ lỗi.

**Bàn giao** — Có minh chứng cho ba khoảng theo cùng khu vực, TC-UI-06/12 và TC-T-08. Ghi rõ khi dùng bản đồ giả lập.

### D3 · Thực thi 14 ca giao diện và kiểm tra accessibility

DID-24 · High · Mốc C · Hào review · Đầu vào từ D1, D2, H3 · Đọc mục 05, 07 trong [mục lục](README.md).

Chạy TC-UI-01 đến TC-UI-14 trên bản tích hợp. Ghi riêng loading, empty, stale, retry, bàn phím, tương phản, bố cục. Kiểm tra thêm TC-C-01 tùy chọn.

**Bàn giao** — Có 14 kết quả UI và dòng tùy chọn riêng, ảnh 390/1440, bằng chứng lỗi và kiểm tra lại. Nêu phần chưa kiểm chứng bằng công cụ hỗ trợ.

### D4 · Quay video toàn bộ Must-have và bàn giao URL

DID-25 · High · Mốc D · Tiến review · Đầu vào từ H4, D3 · Đọc mục 10 trong [mục lục](README.md).

Soạn lời dẫn sớm, quay bản đã chốt. Phối hợp Hiếu lấy minh chứng đồng bộ nền, kiểm tra và lưu dữ liệu. Che thông tin nhạy cảm.

**Bàn giao** — Video tối đa 10 phút, có mốc thời gian cho 11 FR, chỉ rõ dữ liệu mô phỏng, kiểm tra quyền mở bằng tài khoản ngoài nhóm.

### D5 · Chuẩn bị và diễn tập live demo tình huống đi ra ngoài

DID-25 · High · Mốc E · Hào review · Đầu vào từ H4 · Đọc mục 11, 12 trong [mục lục](README.md).

Chốt tài khoản, khu vực, dữ liệu, tình huống cảnh báo và phương án dự phòng. Dẫn demo trên bản đã nghiệm thu, phối hợp cả nhóm khi chuyển phần.

**Bàn giao** — Có kịch bản bấm theo thời gian, điều kiện bắt đầu, cách khôi phục, bản ghi dự phòng và kết quả diễn tập với Q5.

## Võ Đình Cao Minh Hào

### Q1 · Mở sổ 34 ca kiểm thử và theo dõi lỗi

DID-24 · High · Mốc A · Tiến review · Đầu vào từ T1 · Đọc mục 03, 05, 06 trong [mục lục](README.md).

Chuẩn bị sổ theo PA4 §4–5, tách 33 Must và TC-C-01. Gắn người chạy, tầng chính, trạng thái, SHA và đường dẫn. Tiếp nhận lỗi trong suốt PA5.

**Bàn giao** — Đủ 34 mã duy nhất, đối chiếu được với 19 yêu cầu. Mỗi lỗi có TC, severity, priority, người xử lý, PR và lần kiểm tra lại khi đóng.

### Q2 · Đo unit coverage và hiệu năng TC-Q-01

DID-24 · High · Mốc C · Hiếu review · Đầu vào từ H1, H3 · Đọc mục 07, 08 trong [mục lục](README.md).

Phân loại Vitest Unit/API, đo statement và branch coverage phần nghiệp vụ. Điều phối đo hiệu năng môi trường được phép theo PA4.

**Bàn giao** — Có số unit test, phạm vi đo, ảnh coverage, nhánh thiếu. Báo P95, số yêu cầu và lỗi theo endpoint với 50 người đồng thời, đối chiếu 2 giây.

### Q3 · Xác minh 4 kịch bản Playwright và TC-Q-03

DID-24 · High · Mốc C · Đạt review · Đầu vào từ H1, H3 · Đọc mục 05, 07, 08 trong [mục lục](README.md).

Dùng lại 2 kịch bản UC-04 và 2 kịch bản UC-05 trong hai bộ web. Tách kiểm tra phiên hết hạn, retry và giới hạn đăng nhập theo PA4.

**Bàn giao** — Có 4 liên kết script và kết quả theo SHA, ảnh hoặc trace. Ghi riêng phần Cloud chưa kiểm chứng của TC-Q-03. Đối chiếu phạm vi thực tế của CI.

### Q4 · Tổng hợp kết quả, kiểm tra hồi quy và kết luận release

DID-24 · High · Mốc C · Tiến review · Đầu vào từ Q1, Q2, Q3, H2, T2, T3, D3 · Đọc mục 05, 06, 15 trong [mục lục](README.md).

Tổng hợp bốn tầng, đối chiếu lỗi với PR và chạy lại các luồng ảnh hưởng trên SHA cuối. Tính tỷ lệ đúng mẫu số, xin kết luận BA, Tester, PM.

**Bàn giao** — Bảng kết quả, sổ lỗi và trạng thái từng điều kiện PA4 §2.6 có nguồn. Nếu chưa đạt, nêu lý do, việc cần làm và chặn H4 đến khi được xử lý.

### Q5 · Ráp slide, điều phối diễn tập và chuẩn bị vấn đáp

DID-25 · Medium · Mốc E · Hiếu review · Đầu vào từ T5, D5 · Đọc mục 01, 11, 12 trong [mục lục](README.md).

Thu slide của cả bốn người, ghép số liệu đã xác minh và demo. Điều phối tập bằng tiếng Anh, bấm giờ từng người và rà câu hỏi.

**Bàn giao** — Khoảng 15–20 slide, 15 phút trình bày, mỗi người ít nhất 2 phút, dự trù tối đa 10 phút Q&A. Có bản dự phòng và biên bản tập.

## Phạm vi đã duyệt

Chỉ tạo 20 Task nói trên. Duyệt danh sách Jira không cấp quyền triển khai, sửa UI, thay đổi schema, viết thêm test hoặc nộp bài. Từng thay đổi thực tế theo quy trình của repo.
