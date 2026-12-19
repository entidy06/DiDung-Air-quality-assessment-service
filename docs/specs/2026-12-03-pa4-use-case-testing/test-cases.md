# Danh mục test case PA4

**Phạm vi chạy** 64 ca của 12 use case Must và 5 ca NFR liên quan. Xem [phạm vi đã nối vào CI](tasks.md#phạm-vi-đã-nối-vào-ci) để biết các biến thể đã tự động hóa.

Bảng từng ca giữ sáu trường và thứ tự ở trang 13 của bài giảng *Software Testing* của Nguyễn Minh Huy. Dòng dưới tiêu đề bổ sung truy vết luồng, tiêu chí chấp nhận và cách chạy. Các ca ghi **Nghiệm thu PA4** dùng tiêu chí đã duyệt để đối chiếu với bản build đang kiểm. Ghi **Fail** khi chạy được và phát hiện sai lệch, hoặc **Blocked** khi thiếu đường chạy hay điều kiện kiểm thử. Các đầu vào được liệt kê là lượt độc lập trừ khi các bước yêu cầu chạy thành một chuỗi. Cấp kiểm thử, cách chuẩn bị và trạng thái chạy được giải thích trong [plan.md](plan.md).

## Dữ liệu dùng chung

| Mã | Dữ liệu cụ thể hoặc quy ước |
| --- | --- |
| T0 | `2026-12-03T03:00:00Z` = 10:00 ngày 03/12 tại TP.HCM. Mặc định cố định ở test runner. Ca chuyển ngày ghi đồng hồ riêng. |
| A, B, C, ADM | Hai tài khoản thường độc lập A/B, tài khoản thường trống C, tài khoản quản trị ADM. Mỗi lượt dùng phiên riêng. ID tài khoản và thông tin đăng nhập do fixture cung cấp. |
| L1, L2, L3, L4 | Bốn ID hợp lệ của dữ liệu giả lập. L1/L2/L3 đang hoạt động, L4 bị vô hiệu. L1 là Bến Nghé thử nghiệm, L2 là Thủ Đức thử nghiệm. L3 mặc định trống dữ liệu môi trường. |
| TA1, TB1 | Ngưỡng thử của A ở L1 và B ở L2. Mặc định đang bật, US AQI 100 nếu ca không khai báo khác. |
| N0–N4, S1 | Các ID thông báo và vị trí đã lưu trong fixture. N0 không tồn tại. N1/N2/N4 thuộc A, N3 thuộc B. S1 thuộc A. Trạng thái đọc theo từng ca. |
| Nguồn và lưu trữ | Air-quality mặc định là Open-Meteo modeled, ngày giờ UTC ISO, đơn vị PM2.5 µg/m³. Giờ trình bày ở giao diện dùng UTC+7. Test API xác minh đơn vị qua schema/hợp đồng nguồn khi đơn vị không có cột riêng. DB và upstream đều là fixture trong CI. |
| Kích hoạt job | HTTP POST dùng cron secret giả lập trong CI, tách khỏi thông tin truy cập dùng cho staging. Lượt đối chiếu quyền dùng danh tính phiên của A/B, tài khoản đặc quyền chỉ dùng cho seed và dọn fixture có phạm vi. |

## UC-01 · Xem AQI theo khu vực

Must · FR-03, FR-10 · SCR-02

### TC-01-01 · Hiển thị số liệu hiện tại đúng khu vực

**Truy vết** Main · AC-F07-01  
**Thực hiện** CI Web + CI API

| Field | Specification |
| --- | --- |
| **Test Case** | TC-01-01 — Hiển thị số liệu hiện tại đúng khu vực |
| **Related Use Case** | UC-01 |
| **Context** | A đăng nhập. Đồng hồ T0, danh mục có L1 và L2. |
| **Input Data** | L1 tại T0−1h có US AQI 62, PM2.5 18.4 µg/m³. L1 tại T0+1h có AQI 95. L2 tại T0−1h có AQI 122. |
| **Expected Output** | SCR-02 hiện 62 và 18.4 µg/m³ của L1, có nhãn nguồn, thời điểm và dữ liệu mô hình. API chọn mốc hợp lệ gần nhất của L1. |
| **Test Steps** | 1. Mở /app.<br>2. Chọn L1.<br>3. Đọc card.<br>4. Đối chiếu API current với fixture. |

### TC-01-02 · Tìm và đổi khu vực khi phản hồi đến sai thứ tự

**Truy vết** A1 · AC-F07-01, AC-F07-03  
**Thực hiện** CI Web

| Field | Specification |
| --- | --- |
| **Test Case** | TC-01-02 — Tìm và đổi khu vực khi phản hồi đến sai thứ tự |
| **Related Use Case** | UC-01 |
| **Context** | A mở SCR-02 tại L1 và danh mục đã tải. |
| **Input Data** | Trì hoãn yêu cầu L1. Tìm L2, trả dữ liệu L2 trước rồi trả L1. |
| **Expected Output** | Sau khi chọn, tiêu đề, số và trạng thái tiếp tục thuộc L2, kể cả sau khi yêu cầu L1 hoàn tất. |
| **Test Steps** | 1. Chọn L1.<br>2. Tìm và chọn L2.<br>3. Trả hai phản hồi theo thứ tự định sẵn.<br>4. Đối chiếu trạng thái sau mỗi lượt. |

### TC-01-03 · Kiểm tra biên của bốn nhóm hiển thị US AQI

**Truy vết** Main · BR-01, D-06  
**Thực hiện** CI Unit

| Field | Specification |
| --- | --- |
| **Test Case** | TC-01-03 — Kiểm tra biên của bốn nhóm hiển thị US AQI |
| **Related Use Case** | UC-01 |
| **Context** | Hàm định dạng nhận số US AQI gốc. |
| **Input Data** | Các giá trị 0, 50, 51, 100, 101, 150, 151, 200, 201, 300, 301, 500, 501 và null. |
| **Expected Output** | Các nhóm UI lần lượt theo dải 0–50 Tốt, 51–100 Trung bình, 101–150 Nhạy cảm, từ 151 Xấu. Hiện đúng giá trị gốc, kể cả 501. Null hiện dấu — và trạng thái thiếu. |
| **Test Steps** | 1. Chạy từng dòng như một lượt riêng.<br>2. So sánh nhóm, giá trị và nhãn dữ liệu. |

### TC-01-04 · Từ chối truy cập dữ liệu hiện tại khi thiếu phiên

**Truy vết** E3 · FR-06, NFR-02  
**Thực hiện** CI Web + CI API

| Field | Specification |
| --- | --- |
| **Test Case** | TC-01-04 — Từ chối truy cập dữ liệu hiện tại khi thiếu phiên |
| **Related Use Case** | UC-01 |
| **Context** | Trình duyệt không có phiên hợp lệ. |
| **Input Data** | /app và GET /api/air-quality/current?locationId=L1. |
| **Expected Output** | Trang chuyển đến /auth?next=/app. API trả 401 và phản hồi không chứa số liệu của L1. |
| **Test Steps** | 1. Mở /app trong ngữ cảnh khách.<br>2. Gọi API không gửi phiên.<br>3. Kiểm URL, trạng thái và nội dung. |

## UC-02 · Xem dự báo PM2.5

Must · FR-05, FR-10 · SCR-03

### TC-02-01 · Bao phủ 1–6 giờ dự báo PM2.5 từ Open-Meteo

**Truy vết** Main · AC-F02-01, D-07  
**Thực hiện** Nghiệm thu PA4 · API tự động

| Field | Specification |
| --- | --- |
| **Test Case** | TC-02-01 — Bao phủ 1–6 giờ dự báo PM2.5 từ Open-Meteo |
| **Related Use Case** | UC-02 |
| **Context** | A đăng nhập. Đồng hồ T0. L1 và L2 có dữ liệu mô hình từ Open-Meteo. |
| **Input Data** | L1 có điểm tại T0 và T0+1h đến T0+7h. L2 có điểm T0+1h. |
| **Expected Output** | API trả đủ điểm PM2.5 của L1 từ +1h đến +6h và ghi nhận đây là dữ liệu mô hình. Có thể trả thêm giờ dự báo của L1. Điểm tại T0 và điểm của L2 không xuất hiện. Thời điểm của lần chạy Open-Meteo được kiểm riêng ở TC-09-03. |
| **Test Steps** | 1. Gọi API dự báo với L1 và không truyền số giờ.<br>2. So giá trị và giờ hiệu lực từ +1h đến +6h.<br>3. Kiểm phạm vi khu vực và thời điểm hiện tại. |

### TC-02-02 · Dùng đúng dữ liệu khi đổi khu vực hoặc chỉ số

**Truy vết** A1 · AC-F02-01, D-07  
**Thực hiện** Nghiệm thu PA4 · Web tự động

| Field | Specification |
| --- | --- |
| **Test Case** | TC-02-02 — Dùng đúng dữ liệu khi đổi khu vực hoặc chỉ số |
| **Related Use Case** | UC-02 |
| **Context** | SCR-03 có lựa chọn PM2.5 và AQI theo D-07. |
| **Input Data** | L1 có PM2.5 19 và AQI 62. L2 có PM2.5 31 và AQI 108 ở T0+1h. |
| **Expected Output** | Ở L2, PM2.5 hiển thị 31 µg/m³. Khi chọn AQI, biểu đồ ghi US AQI và hiển thị 108. Chuỗi L1 biến mất. |
| **Test Steps** | 1. Mở dự báo L1.<br>2. Đổi sang L2.<br>3. Đổi chỉ số sang AQI.<br>4. So nhãn và dữ liệu sau mỗi thao tác. |

### TC-02-03 · Dự báo không có điểm sử dụng được

**Truy vết** E1 · AC-F02-02  
**Thực hiện** CI Web

| Field | Specification |
| --- | --- |
| **Test Case** | TC-02-03 — Dự báo không có điểm sử dụng được |
| **Related Use Case** | UC-02 |
| **Context** | A ở SCR-03, L3 hoạt động nhưng thiếu dự báo. |
| **Input Data** | Lượt 1 API trả items rỗng. Lượt 2 mọi điểm tương lai đều có giá trị chỉ số null. |
| **Expected Output** | Hiện thông báo hết dữ liệu dự báo. Số điểm usable bằng 0 và đường biểu đồ trống. Màn hình không chuyển nhầm sang lịch sử. |
| **Test Steps** | 1. Mở dự báo L3.<br>2. Chạy từng biến thể độc lập.<br>3. Kiểm trạng thái và số điểm biểu đồ. |

### TC-02-04 · Khách không đọc được dự báo

**Truy vết** E2 · FR-06, NFR-02  
**Thực hiện** CI Web + CI API

| Field | Specification |
| --- | --- |
| **Test Case** | TC-02-04 — Khách không đọc được dự báo |
| **Related Use Case** | UC-02 |
| **Context** | Không có phiên. |
| **Input Data** | Mở /forecast và gọi GET /api/air-quality/forecast?locationId=L1. |
| **Expected Output** | Web đưa đến đăng nhập qua route bảo vệ. API trả 401 và không trả chuỗi dự báo. |
| **Test Steps** | 1. Mở URL trong ngữ cảnh khách.<br>2. Gọi API.<br>3. Đối chiếu URL đích và response. |

## UC-03 · Khám phá bản đồ và lịch sử

Must · FR-04, FR-10 · SCR-04

### TC-03-01 · Snapshot ghép marker với số liệu mới nhất của đúng khu vực

**Truy vết** Main · AC-F07-04  
**Thực hiện** CI API + CI Web

| Field | Specification |
| --- | --- |
| **Test Case** | TC-03-01 — Snapshot ghép marker với số liệu mới nhất của đúng khu vực |
| **Related Use Case** | UC-03 |
| **Context** | A đăng nhập, adapter bản đồ giả lập chạy, đồng hồ T0. |
| **Input Data** | L1 và L2 hoạt động, lần lượt AQI 62 và 122 tại T0−1h. L1 có thêm giá trị 49 tại T0−2h. L3 không có dòng mới. L4 không hoạt động. |
| **Expected Output** | L1 và L2 hiện đúng tọa độ, giá trị và thời điểm từng nơi. L3 hiện thiếu dữ liệu, L4 vắng khỏi snapshot. Chọn marker L2 cập nhật vị trí đang chọn. |
| **Test Steps** | 1. Gọi snapshot.<br>2. Mở bản đồ.<br>3. Chọn L2.<br>4. So dữ liệu marker, danh sách và vị trí ViewModel. |

### TC-03-02 · Giới hạn lịch sử đúng khu vực và thời gian, theo thứ tự tăng

**Truy vết** Main · AC-F07-04  
**Thực hiện** CI API + CI Web

| Field | Specification |
| --- | --- |
| **Test Case** | TC-03-02 — Giới hạn lịch sử đúng khu vực và thời gian, theo thứ tự tăng |
| **Related Use Case** | UC-03 |
| **Context** | A đăng nhập, T0 cố định. |
| **Input Data** | L1 có các mốc T0−24h, T0−2h, T0, T0−24h−1s, T0+1s. L2 có một dòng trong khoảng. API hiện có from=T0−24h và to=T0. |
| **Expected Output** | Ba mốc L1 trong khoảng, kể cả hai điểm biên, được trả theo thứ tự tăng. Biểu đồ lịch sử mặc định hiện đúng chuỗi mô hình của L1. |
| **Test Steps** | 1. Gọi GET history với from/to.<br>2. Mở lịch sử trên dashboard.<br>3. So timestamps và giá trị. |

### TC-03-03 · Xem lịch sử 24 giờ của khu vực đang chọn

**Truy vết** A1 · AC-F07-04  
**Thực hiện** Nghiệm thu PA4 · Web và API tự động

| Field | Specification |
| --- | --- |
| **Test Case** | TC-03-03 — Xem lịch sử 24 giờ của khu vực đang chọn |
| **Related Use Case** | UC-03 |
| **Context** | A đăng nhập, có dữ liệu lịch sử cho L1 và L2. |
| **Input Data** | L1 có điểm ở T0−1h, T0−24h, T0−25h và T0+1h. L2 có một điểm trong khoảng 24 giờ. |
| **Expected Output** | API lịch sử mặc định của L1 trả hai điểm ở T0−24h và T0−1h, theo thứ tự tăng. UI mở được biểu đồ Lịch sử cho vùng đã chọn. Phạm vi nghiệm thu chốt 24 giờ. |
| **Test Steps** | 1. Gọi API lịch sử cho L1 không truyền khoảng thời gian.<br>2. So dữ liệu trả về với các mốc biên.<br>3. Mở Lịch sử trên web và kiểm yêu cầu của vùng đang chọn cùng biểu đồ. |

### TC-03-04 · Bản đồ không tải nhưng chuỗi lịch sử sẵn có

**Truy vết** E4 · UC-03  
**Thực hiện** CI Web + Tay staging Mapbox

| Field | Specification |
| --- | --- |
| **Test Case** | TC-03-04 — Bản đồ không tải nhưng chuỗi lịch sử sẵn có |
| **Related Use Case** | UC-03 |
| **Context** | A đăng nhập, snapshot và history vẫn thành công. |
| **Input Data** | Hỏng khởi tạo adapter hoặc chặn tải style Mapbox. History trả hai điểm hợp lệ. |
| **Expected Output** | Vùng bản đồ hiện lỗi của bản đồ. Vùng lịch sử vẫn hiện hai điểm và không nhận trạng thái lỗi từ Mapbox. |
| **Test Steps** | 1. Mở dashboard.<br>2. Gây lỗi riêng ở tầng bản đồ.<br>3. Mở lịch sử.<br>4. Đối chiếu hai vùng độc lập. |

### TC-03-05 · Khách không xem được snapshot và lịch sử

**Truy vết** E3 · NFR-02  
**Thực hiện** CI API

| Field | Specification |
| --- | --- |
| **Test Case** | TC-03-05 — Khách không xem được snapshot và lịch sử |
| **Related Use Case** | UC-03 |
| **Context** | Không có phiên hợp lệ. |
| **Input Data** | GET /api/map/snapshot và GET /api/air-quality/history?locationId=L1. |
| **Expected Output** | Hai endpoint trả 401 và không có danh sách khu vực hay chuỗi giá trị trong payload. |
| **Test Steps** | 1. Gọi hai endpoint độc lập.<br>2. So mã và body. |

## UC-04 · Đăng nhập hoặc đăng ký

Must · FR-06 · SCR-05

### TC-04-01 · Đăng nhập đúng tài khoản và đúng đích

**Truy vết** Main/A3 · AC-F05-01  
**Thực hiện** CI Web + Tay staging Supabase

| Field | Specification |
| --- | --- |
| **Test Case** | TC-04-01 — Đăng nhập đúng tài khoản và đúng đích |
| **Related Use Case** | UC-04 |
| **Context** | SCR-05 và Supabase Auth của staging hoặc adapter giả lập sẵn sàng. |
| **Input Data** | Tài khoản A vai trò user, ADM vai trò admin. Biến thể A có next=/app?origin=test. |
| **Expected Output** | A tới /app hoặc URL /app hợp lệ đã yêu cầu. ADM tới /admin. Mở /auth với phiên hợp lệ tiếp tục tới trang theo vai trò. A chỉ thấy cài đặt của mình. |
| **Test Steps** | 1. Dùng ngữ cảnh tách riêng cho từng vai trò.<br>2. Đăng nhập.<br>3. Đọc URL và tài khoản hiển thị.<br>4. Mở lại /auth. |

### TC-04-02 · Sai thông tin hoặc dịch vụ Auth lỗi

**Truy vết** E1 · AC-F05-02  
**Thực hiện** CI Web

| Field | Specification |
| --- | --- |
| **Test Case** | TC-04-02 — Sai thông tin hoặc dịch vụ Auth lỗi |
| **Related Use Case** | UC-04 |
| **Context** | Khách ở form đăng nhập. |
| **Input Data** | Chạy riêng email sai định dạng, mật khẩu sai cho tài khoản thử và lỗi mạng từ adapter. |
| **Expected Output** | Email sai được báo không hợp lệ. Sai mật khẩu/lỗi mạng hiện thông báo an toàn. Vẫn ngoài vùng bảo vệ và không có phiên mới. |
| **Test Steps** | 1. Nhập từng biến thể.<br>2. Gửi form.<br>3. Kiểm thông báo, URL và phản hồi vùng bảo vệ. |

### TC-04-03 · Đăng ký khi yêu cầu và khi không yêu cầu xác minh

**Truy vết** A1/E1 · AC-F05-04  
**Thực hiện** CI Web + Tay staging Supabase

| Field | Specification |
| --- | --- |
| **Test Case** | TC-04-03 — Đăng ký khi yêu cầu và khi không yêu cầu xác minh |
| **Related Use Case** | UC-04 |
| **Context** | Khách ở /auth. Có mailbox thử nghiệm cho cấu hình đang bật. |
| **Input Data** | Tạo người dùng mới theo từng lượt. Adapter trả success có session, success không có session do cần xác minh, và lỗi do đăng ký bị từ chối. |
| **Expected Output** | Có session thì vào đích phù hợp. Không có session thì hiện bước xác minh. Sau khi xác minh có thể đăng nhập. Yêu cầu bị từ chối không cấp quyền. |
| **Test Steps** | 1. Chọn Tạo tài khoản.<br>2. Nhập dữ liệu và gửi.<br>3. Kiểm quyền truy cập.<br>4. Với staging xác minh email rồi đăng nhập. |

### TC-04-04 · Google OAuth hoàn tất

**Truy vết** A2 · AC-F05-01  
**Thực hiện** CI API callback + Tay staging Google

| Field | Specification |
| --- | --- |
| **Test Case** | TC-04-04 — Google OAuth hoàn tất |
| **Related Use Case** | UC-04 |
| **Context** | Khách dùng cấu hình OAuth thử nghiệm đã bật. |
| **Input Data** | Lượt mock có code duy nhất hợp lệ và kết quả đổi phiên hợp lệ. Lượt staging dùng tài khoản Google thử nghiệm. |
| **Expected Output** | Callback thiết lập được phiên, chuyển đến đích được phép. Mở lại trang bảo vệ vẫn xác định đúng phiên. |
| **Test Steps** | 1. Chọn Google.<br>2. Duyệt consent ở staging hoặc cho adapter trả code.<br>3. Theo callback.<br>4. Mở lại /app. |

### TC-04-05 · Google OAuth bị hủy hoặc code không hợp lệ

**Truy vết** E2 · FR-06  
**Thực hiện** CI API callback + Tay staging Google cho consent

| Field | Specification |
| --- | --- |
| **Test Case** | TC-04-05 — Google OAuth bị hủy hoặc code không hợp lệ |
| **Related Use Case** | UC-04 |
| **Context** | Khách đã bắt đầu yêu cầu OAuth thử nghiệm. |
| **Input Data** | Các biến thể consent denied, thiếu code, code hết hạn, code đã dùng và lỗi đối chiếu phiên OAuth từ provider. |
| **Expected Output** | Quay lại /auth với lỗi an toàn, có thể bắt đầu lại, và không có phiên mới. Nội dung hiển thị không chứa code hay token. |
| **Test Steps** | 1. Kích hoạt từng kết quả callback qua adapter.<br>2. Kiểm hướng quay lại và trạng thái phiên.<br>3. Ở staging hủy consent bằng UI. |

### TC-04-06 · Điều hướng sau đăng nhập chỉ tới đích được phép

**Truy vết** E3 · FR-06, NFR-02  
**Thực hiện** CI Unit + CI Web

| Field | Specification |
| --- | --- |
| **Test Case** | TC-04-06 — Điều hướng sau đăng nhập chỉ tới đích được phép |
| **Related Use Case** | UC-04 |
| **Context** | Phiên hợp lệ có vai trò user hoặc admin. |
| **Input Data** | Lượt A với next=/app?origin=test, next=/admin và đích ngoài origin. Lượt ADM với next=/admin. |
| **Expected Output** | Đích /app cùng origin được giữ cho A. Hai đích không được phép của A về /app. ADM được vào /admin. |
| **Test Steps** | 1. Chạy từng giá trị qua hàm chọn đích.<br>2. Tái hiện trên luồng đăng nhập thử.<br>3. Đọc URL cuối cùng. |

### TC-04-07 · Rào bảo vệ account API khi thiếu hoặc mất phiên

**Truy vết** Supporting · AC-F05-05, NFR-02  
**Thực hiện** CI API + CI Web

| Field | Specification |
| --- | --- |
| **Test Case** | TC-04-07 — Rào bảo vệ account API khi thiếu hoặc mất phiên |
| **Related Use Case** | UC-04 |
| **Context** | Lượt khách và lượt phiên hết hạn mà refresh thất bại. |
| **Input Data** | /app, GET /api/me, GET/POST /api/me/thresholds và GET /api/me/notifications với payload mẫu hợp lệ cho POST. |
| **Expected Output** | Web chuyển tới đăng nhập. Mọi yêu cầu API được liệt kê trả 401, không tiết lộ dữ liệu và không ghi cài đặt. |
| **Test Steps** | 1. Chạy mỗi route với từng ngữ cảnh.<br>2. So status/body và trạng thái DB giả lập trước/sau. |

## UC-05 · Quản lý khu vực đã lưu

Must · FR-07 · SCR-06 theo D-09

### TC-05-01 · Xem và thêm khu vực lưu theo tài khoản

**Truy vết** Main · FR-07, D-09  
**Thực hiện** Nghiệm thu PA4 · Web tự động + tích hợp Cloud

| Field | Specification |
| --- | --- |
| **Test Case** | TC-05-01 — Xem và thêm khu vực lưu theo tài khoản |
| **Related Use Case** | UC-05 |
| **Context** | Danh sách account-owned đã có UI/API. A có L1. B có L3. |
| **Input Data** | A thêm L2 đang hoạt động. |
| **Expected Output** | A có đúng L1 và L2 qua lần mở mới hoặc trình duyệt khác. B vẫn chỉ có L3. DB lưu L2 với owner A. |
| **Test Steps** | 1. Đăng nhập A.<br>2. Thêm L2.<br>3. Mở phiên mới của A rồi mở B.<br>4. Đối chiếu UI/API và dữ liệu lưu. |

### TC-05-02 · Sửa rồi xóa một khu vực của mình

**Truy vết** A1/A2 · AC-F05-06, D-09  
**Thực hiện** Nghiệm thu PA4 · Web tự động + tích hợp Cloud

| Field | Specification |
| --- | --- |
| **Test Case** | TC-05-02 — Sửa rồi xóa một khu vực của mình |
| **Related Use Case** | UC-05 |
| **Context** | A đã lưu L1/L2. B đã lưu L1. |
| **Input Data** | Sửa L1 của A sang L3, rồi xóa bản ghi của L3 qua màn hình cài đặt. |
| **Expected Output** | Sau sửa, A có L2/L3. Sau xóa và mở lại, A chỉ có L2. L1 của B còn nguyên. |
| **Test Steps** | 1. Sửa L1.<br>2. Tải lại và kiểm danh sách.<br>3. Xóa L3.<br>4. Đăng nhập lại và đối chiếu danh sách hai tài khoản. |

### TC-05-03 · Từ chối khu vực không hỗ trợ và bản ghi trùng

**Truy vết** E1 · FR-07, D-09  
**Thực hiện** Nghiệm thu PA4 · Web và API tự động

| Field | Specification |
| --- | --- |
| **Test Case** | TC-05-03 — Từ chối khu vực không hỗ trợ và bản ghi trùng |
| **Related Use Case** | UC-05 |
| **Context** | A đã lưu L1 và L2. |
| **Input Data** | Mỗi lượt độc lập dùng L4 bất hoạt, ID không tồn tại, thêm L1 lần nữa hoặc sửa L2 thành L1. Tạo ngưỡng cho L4 và cho ID không tồn tại. |
| **Expected Output** | UI có lỗi phù hợp. Danh sách của A vẫn gồm đúng L1 và L2. Không có hàng trùng hoặc hàng thuộc khu vực bất hoạt. Không có ngưỡng nào được tạo. |
| **Test Steps** | 1. Gửi từng thao tác.<br>2. Kiểm phản hồi.<br>3. Đọc lại dữ liệu. |

### TC-05-04 · Cô lập khu vực đã lưu giữa hai tài khoản

**Truy vết** Supporting · AC-F05-05, BR-06, NFR-08  
**Thực hiện** Nghiệm thu PA4 · API tự động + tích hợp Cloud

| Field | Specification |
| --- | --- |
| **Test Case** | TC-05-04 — Cô lập khu vực đã lưu giữa hai tài khoản |
| **Related Use Case** | UC-05 |
| **Context** | A có bản ghi S1 cho L1. B có phiên riêng, A, B được seed bằng danh tính thử nghiệm. |
| **Input Data** | B đọc danh sách của mình và thử sửa/xóa S1. Một lượt khác gọi danh sách khi thiếu phiên. |
| **Expected Output** | B chỉ thấy dữ liệu của B. S1 của A vẫn giữ nguyên. Phản hồi thử sửa/xóa là 401 với mã `ITEM_UNAVAILABLE`, không chứa nội dung của A. Khách bị từ chối 401. |
| **Test Steps** | 1. Chạy bằng danh tính thông thường của B và khách.<br>2. Mở lại danh sách A.<br>3. So trạng thái trước/sau. |

### TC-05-05 · Lỗi lưu không làm lệch danh sách

**Truy vết** E2 · FR-07  
**Thực hiện** Nghiệm thu PA4 · Web và API tự động

| Field | Specification |
| --- | --- |
| **Test Case** | TC-05-05 — Lỗi lưu không làm lệch danh sách |
| **Related Use Case** | UC-05 |
| **Context** | A có L1, adapter DB được cấu hình trả lỗi khi ghi. |
| **Input Data** | Thử thêm L2. Biến thể sửa L1 thành L2 hoặc xóa L1, nếu triển khai thao tác qua đường ghi khác. |
| **Expected Output** | UI báo thất bại, danh sách vẫn đúng trạng thái trước thao tác. Tải lại vẫn chỉ có L1. |
| **Test Steps** | 1. Mở danh sách.<br>2. Gây lỗi cho từng thao tác.<br>3. Quan sát thông báo.<br>4. Tải lại danh sách. |

## UC-06 · Cấu hình ngưỡng cảnh báo

Must · FR-07, hỗ trợ FR-08 · SCR-06

### TC-06-01 · Tạo được hai loại ngưỡng dưới đúng tài khoản

**Truy vết** Main · AC-F05-03  
**Thực hiện** CI Web + CI API

| Field | Specification |
| --- | --- |
| **Test Case** | TC-06-01 — Tạo được hai loại ngưỡng dưới đúng tài khoản |
| **Related Use Case** | UC-06 |
| **Context** | A đăng nhập, L1 và L2 hoạt động. B có phiên độc lập. |
| **Input Data** | L1/AQI=100 và L2/PM2.5=35.5 µg/m³. API metric aqi/pm25. |
| **Expected Output** | Hai lần tạo thành công bằng API 201, mỗi hàng giữ đúng vùng, metric, giá trị và owner A. GET của B không có hai bản ghi đó. |
| **Test Steps** | 1. Tạo hai ngưỡng qua SCR-06.<br>2. Kiểm response và dữ liệu lưu.<br>3. Tải lại danh sách A rồi gọi GET bằng B. |

### TC-06-02 · Sửa giá trị, bật/tắt rồi xóa ngưỡng

**Truy vết** A1/A2/A3 · AC-F05-06  
**Thực hiện** CI Web + CI API

| Field | Specification |
| --- | --- |
| **Test Case** | TC-06-02 — Sửa giá trị, bật/tắt rồi xóa ngưỡng |
| **Related Use Case** | UC-06 |
| **Context** | A có TA1=100 đang bật và thêm một ngưỡng khác. B có TB1. |
| **Input Data** | Sửa TA1 thành 120, tắt rồi bật lại, sau cùng xóa TA1. |
| **Expected Output** | Mỗi lần tải lại phản ánh giá trị/trạng thái đã lưu. Xóa thành công trả 204, TA1 biến mất. Ngưỡng còn lại và TB1 giữ nguyên. |
| **Test Steps** | 1. Thực hiện từng thay đổi.<br>2. Đọc API/DB sau từng bước.<br>3. Kiểm danh sách sau xóa. |

### TC-06-03 · Từ chối thiếu dữ liệu hoặc sai kiểu cơ bản

**Truy vết** E1 · AC-F05-03  
**Thực hiện** CI API

| Field | Specification |
| --- | --- |
| **Test Case** | TC-06-03 — Từ chối thiếu dữ liệu hoặc sai kiểu cơ bản |
| **Related Use Case** | UC-06 |
| **Context** | A có phiên. API nhận JSON. |
| **Input Data** | Các lượt thiếu location_id, metric không thuộc aqi/pm25, threshold_value là chuỗi và PATCH không có trường hỗ trợ. |
| **Expected Output** | Mỗi yêu cầu trả 400. Tổng số hàng và ngưỡng cũ giữ nguyên. |
| **Test Steps** | 1. Gửi từng payload riêng.<br>2. Kiểm status.<br>3. Đối chiếu bảng giả lập. |

### TC-06-04 · Kiểm tra biên và lưu ngưỡng từ form web

**Truy vết** E1 · PA3 §4.3 C5  
**Thực hiện** Nghiệm thu PA4 · Web tự động

| Field | Specification |
| --- | --- |
| **Test Case** | TC-06-04 — Kiểm tra biên và lưu ngưỡng từ form web |
| **Related Use Case** | UC-06 |
| **Context** | A đăng nhập và mở form thêm ngưỡng ở SCR-06. |
| **Input Data** | Với AQI, thử 0, −1, 10.5 và 1. Với PM2.5, thử 0, −0.1, 0.15 và 0.1. |
| **Expected Output** | Form chặn giá trị không hợp lệ. Chỉ AQI 1 và PM2.5 0.1 được gửi lưu. |
| **Test Steps** | 1. Chọn từng chỉ số và nhập từng giá trị.<br>2. Thử lưu từng đầu vào.<br>3. Kiểm trạng thái kiểm tra của form và các yêu cầu lưu được phát đi. |

### TC-06-05 · Lỗi ghi và bảo vệ sở hữu ngưỡng

**Truy vết** E2/Supporting · AC-F05-05, NFR-08  
**Thực hiện** CI API + Tích hợp Cloud

| Field | Specification |
| --- | --- |
| **Test Case** | TC-06-05 — Lỗi ghi và bảo vệ sở hữu ngưỡng |
| **Related Use Case** | UC-06 |
| **Context** | TA1 thuộc A. B dùng phiên thông thường. A có lượt thử riêng với lỗi lưu giả lập. |
| **Input Data** | B thử sửa/xóa TA1. A thử lưu thay đổi khi adapter báo lỗi. |
| **Expected Output** | Sửa/xóa từ B trả 401, không lộ dữ liệu và TA1 không đổi. Lượt A hiện lỗi và giá trị đã lưu không đổi. |
| **Test Steps** | 1. Gửi yêu cầu từ B.<br>2. Đọc lại bằng A.<br>3. Gây lỗi lưu cho A.<br>4. Kiểm UI và bản ghi. |

## UC-07 · Xem thông báo trong ứng dụng

Must · FR-09 · SCR-07 theo D-09

### TC-07-01 · Danh sách và số chưa đọc đúng tài khoản

**Truy vết** Main/A1 · AC-F06-04  
**Thực hiện** CI API + Tích hợp Cloud

| Field | Specification |
| --- | --- |
| **Test Case** | TC-07-01 — Danh sách và số chưa đọc đúng tài khoản |
| **Related Use Case** | UC-07 |
| **Context** | A sở hữu N1 chưa đọc, N2 đã đọc. B có N3 chưa đọc. C không có thông báo. |
| **Input Data** | GET /api/me/notifications lần lượt với phiên A, B, C. |
| **Expected Output** | A nhận đúng N1/N2 và unread_count 1. B chỉ có N3 và count 1. C có items rỗng và count 0. |
| **Test Steps** | 1. Gọi GET với ba phiên tách biệt.<br>2. Đối chiếu ID, read state và số chưa đọc. |

### TC-07-02 · Đánh dấu một thông báo đã đọc và giữ trạng thái

**Truy vết** Main · AC-F06-03  
**Thực hiện** CI API + Tích hợp Cloud

| Field | Specification |
| --- | --- |
| **Test Case** | TC-07-02 — Đánh dấu một thông báo đã đọc và giữ trạng thái |
| **Related Use Case** | UC-07 |
| **Context** | A có hai thông báo chưa đọc N1 và N4. |
| **Input Data** | A gửi PATCH /api/me/notifications/[id]/read với id N1. |
| **Expected Output** | N1 được trả với is_read=true, N4 còn chưa đọc, unread_count giảm từ 2 xuống 1. Gọi GET bằng một phiên mới của A vẫn thấy N1 đã đọc. |
| **Test Steps** | 1. Đọc danh sách ban đầu.<br>2. Gọi PATCH N1.<br>3. Đọc lại bằng phiên mới và so số đếm. |

### TC-07-03 · Từ chối yêu cầu khi phiên thiếu hoặc hết hạn

**Truy vết** E1 · NFR-02  
**Thực hiện** CI API

| Field | Specification |
| --- | --- |
| **Test Case** | TC-07-03 — Từ chối yêu cầu khi phiên thiếu hoặc hết hạn |
| **Related Use Case** | UC-07 |
| **Context** | Không có phiên hoặc phiên đã hết hạn và không refresh được. N1 tồn tại. |
| **Input Data** | GET notifications và PATCH N1 trong từng ngữ cảnh. |
| **Expected Output** | Mỗi yêu cầu trả 401, không có nội dung thông báo và N1 vẫn chưa đọc. |
| **Test Steps** | 1. Gọi cả GET/PATCH theo từng ngữ cảnh.<br>2. Kiểm mã và payload.<br>3. Kiểm lại N1 bằng A. |

### TC-07-04 · B không thể thay đổi thông báo của A

**Truy vết** E2 · AC-F06-07, BR-06, NFR-08  
**Thực hiện** CI API + Tích hợp Cloud

| Field | Specification |
| --- | --- |
| **Test Case** | TC-07-04 — B không thể thay đổi thông báo của A |
| **Related Use Case** | UC-07 |
| **Context** | Thông báo 301 chưa đọc của A. B đã đăng nhập. ID 399 hợp lệ nhưng không có trong fixture. |
| **Input Data** | B gửi PATCH đánh dấu đã đọc cho 301 và 399. |
| **Expected Output** | Cả hai trả cùng 401, mã `ITEM_UNAVAILABLE` và cùng nội dung, theo TC-T-04 của PA4. Thông báo 301, số chưa đọc của A và nội dung riêng không đổi/không bị lộ. |
| **Test Steps** | 1. So response hai lượt của B.<br>2. Gọi GET bằng A để kiểm 301 và unread_count. |

### TC-07-05 · Tương tác SCR-07 và lỗi tải/cập nhật

**Truy vết** Main/A1/E3 · AC-F06-03, AC-F06-04, D-09  
**Thực hiện** Nghiệm thu PA4 · Web tự động

| Field | Specification |
| --- | --- |
| **Test Case** | TC-07-05 — Tương tác SCR-07 và lỗi tải/cập nhật |
| **Related Use Case** | UC-07 |
| **Context** | SCR-07 đã được gắn vào luồng. A có N1. C rỗng. |
| **Input Data** | A tải thành công hoặc API GET/PATCH lỗi 500 riêng từng lượt. C nhận items rỗng. |
| **Expected Output** | Luồng thành công hiển thị N1 và trạng thái đã đọc sau thao tác. C nhận empty state. Lỗi GET/PATCH được báo, lỗi PATCH giữ trạng thái chưa đọc và count cũ. |
| **Test Steps** | 1. Mở SCR-07 bằng mỗi ngữ cảnh.<br>2. Đánh dấu đã đọc khi có hàng.<br>3. Kiểm UI và reload. |

## UC-08 · Thu thập và kiểm tra dữ liệu nguồn

Must · FR-01, FR-02 · Sync API

### TC-08-01 · Ghi dữ liệu AQ và thời tiết hợp lệ với provenance

**Truy vết** Main · AC-F01-01, AC-F01-03  
**Thực hiện** CI API

| Field | Specification |
| --- | --- |
| **Test Case** | TC-08-01 — Ghi dữ liệu AQ và thời tiết hợp lệ với provenance |
| **Related Use Case** | UC-08 |
| **Context** | Cron giả lập có quyền, L1 và L2 hoạt động. Adapter Open-Meteo và DB dùng fixture. |
| **Input Data** | AQ L1 có PM2.5 18.4 µg/m³, US AQI 62. Thời tiết L1 có lượng mưa 3.2 mm. L2 có giá trị khác, mỗi record khác valid_at/fetched_at. |
| **Expected Output** | Bảng AQ và weather có bản ghi đúng từng location_id, timestamp, nguồn và ngữ nghĩa đơn vị. AQ giữ nguồn mô hình. Mỗi job ghi kết quả và thời điểm chạy. |
| **Test Steps** | 1. Chạy POST sync air-quality-model và sync weather.<br>2. Đối chiếu request adapter.<br>3. Đọc hàng theo khóa và log từng job. |

### TC-08-02 · Chia lô, chạy lại và xử lý không có khu vực

**Truy vết** A1/A2/A3 · AC-F01-03  
**Thực hiện** CI API + CI Unit

| Field | Specification |
| --- | --- |
| **Test Case** | TC-08-02 — Chia lô, chạy lại và xử lý không có khu vực |
| **Related Use Case** | UC-08 |
| **Context** | Adapter hỗ trợ response một hoặc nhiều tọa độ. Dữ liệu ban đầu có 51 location hoạt động. |
| **Input Data** | Lượt 1 trả lô 50+1. Lượt 2 phát lại khóa location/valid_at với giá trị mới. Lượt 3 không có location hoạt động. |
| **Expected Output** | Tạo hai lô ghép đúng vị trí. Chạy lại cập nhật cùng khóa và giữ số bản ghi. Lượt trống ghi 0 bản ghi đo mới. |
| **Test Steps** | 1. Chạy lần đầu.<br>2. So danh sách tọa độ và khóa DB.<br>3. Phát lại.<br>4. Reset để chạy lượt trống. |

### TC-08-03 · Xử lý dữ liệu thiếu hoặc không hợp lệ

**Truy vết** E3 · AC-F01-02, NFR-06  
**Thực hiện** Nghiệm thu PA4 · API tự động

| Field | Specification |
| --- | --- |
| **Test Case** | TC-08-03 — Xử lý dữ liệu thiếu hoặc không hợp lệ |
| **Related Use Case** | UC-08 |
| **Context** | Có dòng hợp lệ cũ, và tầng xác thực theo PA3 đã sẵn sàng. |
| **Input Data** | Lượt tách biệt có timestamp lỗi, đơn vị sai, số bị sai kiểu, trường bắt buộc vắng hoặc một giá trị đo null. |
| **Expected Output** | Dòng lỗi bị từ chối/đánh dấu theo chính sách, có lý do kiểm tra được và không tạo measurement valid từ dòng đó. Null không biến thành 0. Dòng trước đó không bị ghi đè bằng dữ liệu sai. Nếu PM2.5 null, cả dòng của giờ đó bị bỏ qua kể cả khi US AQI có số, để không ghép PM2.5 cũ với AQI mới. Trường hợp US AQI hợp lệ chờ BA xác nhận. |
| **Test Steps** | 1. Đưa từng payload qua sync.<br>2. Đối chiếu bản ghi, cờ/nhật ký từ chối và trường bị lỗi. |

### TC-08-04 · Đánh dấu mốc cũ theo quy tắc độ mới

**Truy vết** Main/E3 · AC-F01-04, D-07  
**Thực hiện** Nghiệm thu PA4 · API tự động

| Field | Specification |
| --- | --- |
| **Test Case** | TC-08-04 — Đánh dấu mốc cũ theo quy tắc độ mới |
| **Related Use Case** | UC-08 |
| **Context** | Đồng hồ T0. Mỗi lượt có đúng một record mới nhận cho L1. |
| **Input Data** | valid_at lần lượt T0−3h và T0−3h−1s. |
| **Expected Output** | Mốc đúng 3h còn trong giới hạn. Mốc quá 3h có trạng thái stale, giữ nguyên timestamp/provenance và không được trình bày là hiện tại. |
| **Test Steps** | 1. Chạy sync với từng record độc lập.<br>2. Đọc trạng thái QA/giá trị lưu.<br>3. Kiểm trạng thái ở tầng tiêu thụ. |

### TC-08-05 · Ghi nhận lỗi provider/DB và bảo toàn dữ liệu cũ

**Truy vết** E2 · AC-F01-05, NFR-05  
**Thực hiện** CI API

| Field | Specification |
| --- | --- |
| **Test Case** | TC-08-05 — Ghi nhận lỗi provider/DB và bảo toàn dữ liệu cũ |
| **Related Use Case** | UC-08 |
| **Context** | Đã có snapshot hợp lệ cho L1. Mỗi lượt chỉ gây lỗi một phụ thuộc trước khi lô thử được ghi. |
| **Input Data** | HTTP 400, 429 kéo dài, 503 kéo dài, timeout, JSON không đọc được hoặc lỗi ghi DB. |
| **Expected Output** | Job báo thất bại và thử ghi log thất bại có source và thời điểm. Lượt có DB log khả dụng đối chiếu được metadata. Không sinh dòng valid từ lô hỏng. Snapshot cũ giữ nguyên. |
| **Test Steps** | 1. Inject lỗi theo từng lượt vào route phù hợp.<br>2. Đọc response/log.<br>3. So dữ liệu trước/sau. |

### TC-08-06 · Từ chối trigger không có cron secret hợp lệ

**Truy vết** E1 · FR-01, NFR-02  
**Thực hiện** CI API

| Field | Specification |
| --- | --- |
| **Test Case** | TC-08-06 — Từ chối trigger không có cron secret hợp lệ |
| **Related Use Case** | UC-08 |
| **Context** | Fixture xác thực cron độc lập với staging. |
| **Input Data** | Thiếu hoặc sai x-cron-secret trên hai sync route. |
| **Expected Output** | Trả 401. Không đọc nguồn, ghi bản ghi, hoặc bắt đầu ingestion. |
| **Test Steps** | 1. Gọi từng route với từng biến thể.<br>2. Kiểm response và số lần gọi các adapter. |

### TC-08-07 · Xác minh model run trước khi lưu issue time

**Truy vết** Main/E3 · AC-F02-01, PA3 D-07  
**Thực hiện** Nghiệm thu PA4 · API tự động

| Field | Specification |
| --- | --- |
| **Test Case** | TC-08-07 — Xác minh model run trước khi lưu issue time |
| **Related Use Case** | UC-08 |
| **Context** | Forecast fixture có hai batch AQ và bản ghi forecast đã xác minh từ lượt trước. |
| **Input Data** | Các lượt có bộ ba last_run_initialisation_time, last_run_availability_time, data_end_time trước/sau giống nhau, thay một trường, hoặc metadata sau không đọc được. |
| **Expected Output** | Tất cả batch AQ yêu cầu cams_global. Đọc metadata trước batch đầu và sau batch cuối theo thiết kế. Chỉ lượt trùng cả ba mới ghi forecast với generated_at = last_run_initialisation_time. Lượt lỗi giữ forecast đã xác minh cũ và không tạo issue time mới. |
| **Test Steps** | 1. Cài adapter quan sát thứ tự request.<br>2. Chạy mỗi biến thể.<br>3. So thứ tự, tham số, source, generated_at và dữ liệu lưu. |

### TC-08-08 · Cron thật gọi đúng hai sync endpoint trong staging

**Truy vết** Trigger · AC-F01-03  
**Thực hiện** Tay staging

| Field | Specification |
| --- | --- |
| **Test Case** | TC-08-08 — Cron thật gọi đúng hai sync endpoint trong staging |
| **Related Use Case** | UC-08 |
| **Context** | Project Supabase Cloud dùng cho staging đã cấu hình schedule, đích staging và credentials thử nghiệm. |
| **Input Data** | Một chu kỳ cron cho AQ và weather, với L1 thử nghiệm. Dùng dữ liệu provider có sẵn tại thời điểm kiểm tra. |
| **Expected Output** | Mỗi lịch có lần gọi tương ứng và job record audit được, cùng nguồn/location thực tế nếu provider có dữ liệu. Staging ghi rõ lỗi môi trường nếu trigger không tới đích. |
| **Test Steps** | 1. Quan sát một chu kỳ lịch hiện có.<br>2. Đối chiếu correlation theo thời gian giữa scheduler, route và log.<br>3. Lưu bằng chứng đã lọc secret. |

### TC-08-09 · Giới hạn retry cho lỗi tạm thời của provider

**Truy vết** E2 · AC-F01-05, PA3 §4.3 C6  
**Thực hiện** Nghiệm thu PA4 · API tự động

| Field | Specification |
| --- | --- |
| **Test Case** | TC-08-09 — Giới hạn retry cho lỗi tạm thời của provider |
| **Related Use Case** | UC-08 |
| **Context** | Đồng hồ giả lập và adapter provider có thể trả kết quả theo từng lần gọi. |
| **Input Data** | Lượt 1: 429 rồi success. Lượt 2: 503 ở tất cả lần gọi. Lượt 3: 400. Lượt 4: timeout của request. |
| **Expected Output** | Lượt 1 phục hồi và lưu đúng một lần. Lượt 2 dừng sau tối đa hai lượt thử lại. Lượt 3 không thử lại lỗi không tạm thời. Lượt timeout kết thúc mỗi lần theo giới hạn 10 giây của thiết kế và cũng bị giới hạn số lượt thử. |
| **Test Steps** | 1. Tiến đồng hồ giả lập theo lịch.<br>2. Chạy riêng từng biến thể.<br>3. Đếm request và kiểm dữ liệu lưu/log cuối. |

## UC-09 · Hiển thị nguồn, thời gian và xuất xứ

Must · FR-03, FR-04, FR-05 · Hành vi dùng chung của UC-01/02/03

### TC-09-01 · Phân biệt thời điểm hiệu lực và thời điểm lấy dữ liệu

**Truy vết** Main/A1 · AC-F07-01, BR-02, NFR-06  
**Thực hiện** CI Unit + CI Web

| Field | Specification |
| --- | --- |
| **Test Case** | TC-09-01 — Phân biệt thời điểm hiệu lực và thời điểm lấy dữ liệu |
| **Related Use Case** | UC-09 |
| **Context** | A mở dữ liệu hiện tại của L1 tại T0. |
| **Input Data** | valid_at=T0−1h (02:00 UTC), fetched_at=T0−15m (02:45 UTC), source Open-Meteo. Giá trị PM2.5 18.4. |
| **Expected Output** | UI diễn giải đúng nguồn và dữ liệu mô hình. Valid_at hiện 09:00 UTC+7. Nếu trình bày fetched_at, nó là 09:45 UTC+7 với nhãn lấy dữ liệu riêng. |
| **Test Steps** | 1. Mở card AQI.<br>2. So fixture và đồng hồ hiển thị.<br>3. Đọc nhãn thời điểm trong vùng chi tiết nếu có. |

### TC-09-02 · Gắn nguồn và giờ cho đúng điểm lịch sử hoặc marker

**Truy vết** Main/A1 · AC-F07-04, BR-02  
**Thực hiện** CI Web + CI API · Xác minh khoảng trống metadata

| Field | Specification |
| --- | --- |
| **Test Case** | TC-09-02 — Gắn nguồn và giờ cho đúng điểm lịch sử hoặc marker |
| **Related Use Case** | UC-09 |
| **Context** | A ở L1. Fixture map/history có hai mốc từ nguồn đã xác minh và một mốc của L2. |
| **Input Data** | L1 tại 00:00Z và 02:00Z, L2 tại 02:00Z với giá trị khác. |
| **Expected Output** | Giờ L1 là 07:00 và 09:00 UTC+7, nhãn nguồn mô hình đúng và gắn được với dữ liệu được chọn. Nếu response không mang provenance và UI không có căn cứ nguồn đã chứng minh, ghi Fail/Blocked theo thực tế. |
| **Test Steps** | 1. Mở lịch sử và marker.<br>2. So từng mốc đọc được với fixture/UI.<br>3. Kiểm trường hoặc quy tắc nguồn dùng để gắn nhãn. |

### TC-09-03 · Không suy thời điểm chạy mô hình Open-Meteo từ thời điểm lấy dữ liệu

**Truy vết** A2/E1 · AC-F02-01, D-07  
**Thực hiện** Nghiệm thu PA4 · Web và API tự động

| Field | Specification |
| --- | --- |
| **Test Case** | TC-09-03 — Không suy thời điểm chạy mô hình Open-Meteo từ thời điểm lấy dữ liệu |
| **Related Use Case** | UC-09 |
| **Context** | A mở dự báo L1. Tầng đầu vào dùng fixture cho dự báo của mô hình Open-Meteo có và thiếu thời điểm chạy đã xác minh. |
| **Input Data** | Lượt 1 valid_at=T0+1h, fetched_at=T0−15m, generated_at=T0−2h. Lượt 2 missing generated_at và không có forecast xác minh cũ. |
| **Expected Output** | Lượt 1 issue time bằng generated_at. Lượt 2 dự báo PM2.5 mục tiêu hiện không khả dụng vì không xác minh được issue time. |
| **Test Steps** | 1. Chạy từng response độc lập.<br>2. Đọc issue time, nhãn và trạng thái UI.<br>3. So mốc với API. |

### TC-09-04 · Thiếu thời điểm hiệu lực ở thẻ AQI hiện tại

**Truy vết** A2/E1 · BR-02, BR-04  
**Thực hiện** Nghiệm thu PA4 · Web tự động

| Field | Specification |
| --- | --- |
| **Test Case** | TC-09-04 — Thiếu thời điểm hiệu lực ở thẻ AQI hiện tại |
| **Related Use Case** | UC-09 |
| **Context** | A ở SCR-02. Dữ liệu AQI của bản hiện tại chỉ lấy qua Open-Meteo/CAMS. |
| **Input Data** | Một response mô phỏng thiếu `valid_at` và thiếu trường `source` cấp bản ghi. `fetched_at` là 02:45 UTC. |
| **Expected Output** | Hiện thiếu thời điểm hiệu lực. Không dùng 09:45 UTC+7 từ `fetched_at` thay cho `valid_at`. Open-Meteo/CAMS là nhãn nguồn của luồng hiện tại. |
| **Test Steps** | 1. Cấp response cho thẻ chất lượng không khí.<br>2. Kiểm nhãn nguồn và thông báo thiếu thời điểm.<br>3. Kiểm thời điểm tải dữ liệu không xuất hiện dưới dạng thời điểm hiệu lực. |


## UC-10 · Hiển thị stale, thiếu dữ liệu và lỗi

Must · FR-10 · Hành vi dùng chung của UC-01/02/03

### TC-10-01 · Phân biệt đúng biên 3 giờ và stale

**Truy vết** Main · AC-F07-02, D-07  
**Thực hiện** CI Unit + CI Web

| Field | Specification |
| --- | --- |
| **Test Case** | TC-10-01 — Phân biệt đúng biên 3 giờ và stale |
| **Related Use Case** | UC-10 |
| **Context** | A đăng nhập, đồng hồ T0, L1 có số liệu. |
| **Input Data** | Fixture độc lập có valid_at=T0−3h và T0−3h−1s. Cùng AQI và source. |
| **Expected Output** | Đúng 3h còn trong giới hạn. Lớn hơn 3h có nhãn stale và timestamp gốc. UI không hiển thị dữ liệu stale dưới nhãn hiện tại. |
| **Test Steps** | 1. Chạy từng fixture.<br>2. So điều kiện thời gian và nhãn UI.<br>3. Kiểm dữ liệu nguồn vẫn giữ nguyên. |

### TC-10-02 · Phân biệt không có dữ liệu và khu vực ngoài phạm vi

**Truy vết** A1/A2 · AC-F07-03, AC-F02-02  
**Thực hiện** CI Web

| Field | Specification |
| --- | --- |
| **Test Case** | TC-10-02 — Phân biệt không có dữ liệu và khu vực ngoài phạm vi |
| **Related Use Case** | UC-10 |
| **Context** | A mở dashboard với danh mục L1/L3 trống dữ liệu hợp lệ tại L3. |
| **Input Data** | Chạy các lượt current 404 tại L3, history items rỗng tại L3 và tìm khu vực ngoài danh mục hoạt động. |
| **Expected Output** | Current/history hiện trạng thái thiếu riêng từng view, không tạo số/đường biểu đồ. Tìm ngoài danh mục không chuyển sang giá trị của khu khác và người dùng vẫn chọn lại được. |
| **Test Steps** | 1. Chọn L3.<br>2. Mở current và history.<br>3. Tìm tên khu không hỗ trợ.<br>4. Quan sát báo trạng thái từng lượt. |

### TC-10-03 · Phân biệt lỗi đọc, timeout và phiên không hợp lệ

**Truy vết** E1 · AC-F07-05, AC-F02-02, NFR-05  
**Thực hiện** CI Web + CI API

| Field | Specification |
| --- | --- |
| **Test Case** | TC-10-03 — Phân biệt lỗi đọc, timeout và phiên không hợp lệ |
| **Related Use Case** | UC-10 |
| **Context** | A đang xem current, forecast, history và snapshot có dữ liệu. |
| **Input Data** | Trả 4xx lỗi đọc (tách khỏi 401/404), 500 hoặc timeout lần lượt cho từng view. Chạy riêng API 401 khi auth hết hạn. |
| **Expected Output** | Lỗi đọc/timeout hiện unavailable hoặc stale có nhãn rõ. Không xuất hiện số hoặc chart thay thế như dữ liệu mới. 401 dùng trạng thái xác thực hoặc về đăng nhập. |
| **Test Steps** | 1. Gây từng lỗi theo ma trận view.<br>2. Chờ trạng thái.<br>3. So với lượt 401 và đối chiếu dữ liệu hiển thị. |

### TC-10-04 · Thử lại đúng request và phục hồi từng card

**Truy vết** A3/E1 · AC-F07-05, AC-F02-02, D-09  
**Thực hiện** Nghiệm thu PA4 · Web tự động

| Field | Specification |
| --- | --- |
| **Test Case** | TC-10-04 — Thử lại đúng request và phục hồi từng card |
| **Related Use Case** | UC-10 |
| **Context** | Card current, forecast, history và map lần lượt ở trạng thái lỗi. Các card khác có dữ liệu ổn định. |
| **Input Data** | Lần đầu 500, lần sau 200 với dữ liệu L1 mới. Một lượt 500 cả hai lần. |
| **Expected Output** | Nút Thử lại hoặc Làm mới của card chỉ kích hoạt yêu cầu của card đó, bị vô hiệu lúc chờ. Thành công cập nhật card. Lỗi lặp giữ trạng thái lỗi. Các card còn lại không bị reset. |
| **Test Steps** | 1. Gây lỗi từng card.<br>2. Bấm Thử lại hoặc Làm mới trên card.<br>3. Đo số request.<br>4. So loading, success/error và trạng thái card khác. |

### TC-10-05 · Không khẳng định fresh nếu thời gian không hợp lệ

**Truy vết** E2 · BR-02, BR-04  
**Thực hiện** CI Unit + CI Web · Duyệt oracle chi tiết

| Field | Specification |
| --- | --- |
| **Test Case** | TC-10-05 — Không khẳng định fresh nếu thời gian không hợp lệ |
| **Related Use Case** | UC-10 |
| **Context** | A đang xem current và hệ thống nhận response có một giá trị số. |
| **Input Data** | valid_at=null hoặc invalid-date. Source có thật, fetched_at=T0−5m. |
| **Expected Output** | UI không nhãn fresh, không lấy fetched_at làm thời điểm hiệu lực. Cách giữ giá trị với cảnh báo hoặc ẩn giá trị chờ chốt theo view. |
| **Test Steps** | 1. Cấp từng fixture.<br>2. Mở current.<br>3. Đọc nhãn trạng thái và provenance. |

## UC-11 · Đánh giá ngưỡng và tạo thông báo

Must · FR-08, FR-02 · Job evaluate-alerts

### TC-11-01 · So sánh nhỏ hơn, bằng và lớn hơn ngưỡng

**Truy vết** Main/A3 · AC-F06-01, AC-F06-05, D-08  
**Thực hiện** CI API

| Field | Specification |
| --- | --- |
| **Test Case** | TC-11-01 — So sánh nhỏ hơn, bằng và lớn hơn ngưỡng |
| **Related Use Case** | UC-11 |
| **Context** | A có ngưỡng AQI 100 ở L1, B có ngưỡng PM2.5 35.5 ở L2. Mỗi biến thể reset notice, clock T0. |
| **Input Data** | L1 lần lượt 99, 100, 101. L2 lần lượt 35.4, 35.5, 35.6. Số liệu hợp lệ tại T0−1h. |
| **Expected Output** | Thấp hơn tạo 0 notice. Bằng và cao hơn tạo 1 notice mới mỗi ngưỡng đủ điều kiện. Owner, vùng, metric, giá trị và thời điểm kích hoạt đều đúng. Trạng thái chưa đọc. |
| **Test Steps** | 1. Seed từng biến thể và gọi POST.<br>2. Đọc notifications theo threshold_id/owner.<br>3. Đối chiếu row lưu, không suy ra từ records_synced. |

### TC-11-02 · Loại số liệu thiếu, stale, tương lai và rejected

**Truy vết** A2 · AC-F06-06, D-08  
**Thực hiện** CI API · Kiểm riêng biến thể rejected trong PA4

| Field | Specification |
| --- | --- |
| **Test Case** | TC-11-02 — Loại số liệu thiếu, stale, tương lai và rejected |
| **Related Use Case** | UC-11 |
| **Context** | A có một ngưỡng đang bật. Mỗi lượt độc lập chỉ có record được mô tả. |
| **Input Data** | Đúng T0−3h, quá 3h một giây, T0+1s, không có record, metric=null hoặc record bị gắn rejected. Mọi giá trị khác đều bằng ngưỡng. |
| **Expected Output** | Chỉ biến thể đúng 3h hợp lệ tạo 1 notice. Các lượt còn lại tạo 0, và trạng thái reject/stale vẫn truy vết được theo nền xác thực đã triển khai. |
| **Test Steps** | 1. Chạy job cho từng fixture.<br>2. Đếm notice mới.<br>3. Kiểm timestamps và trạng thái nguồn nếu có. |

### TC-11-03 · Giới hạn một thông báo mỗi ngưỡng trong cùng ngày

**Truy vết** A4 · AC-F06-02, D-08  
**Thực hiện** CI API + Tích hợp Cloud

| Field | Specification |
| --- | --- |
| **Test Case** | TC-11-03 — Giới hạn một thông báo mỗi ngưỡng trong cùng ngày |
| **Related Use Case** | UC-11 |
| **Context** | A và B có ngưỡng khác ID. Đồng hồ ở một ngày mà UTC và UTC+7 cùng ngày. |
| **Input Data** | Ngưỡng A có lượt đạt, phát lại, rớt rồi đạt tiếp trong ngày. Ngưỡng B lần đầu đạt cùng ngày. Một lượt chạy hai invocation song song với cùng fixture. |
| **Expected Output** | Mỗi ngưỡng có đúng một row cho ngày đó. Hai invocation đồng thời không tạo thêm row. Rớt rồi đạt lại cùng ngày vẫn giữ notice gốc. |
| **Test Steps** | 1. Chạy chuỗi tuần tự rồi biến thể đồng thời với fixture độc lập.<br>2. Đếm row theo threshold_id và ngày.<br>3. Kiểm cả hai owner. |

### TC-11-04 · Chuyển ngày tại nửa đêm Việt Nam

**Truy vết** A4 · AC-F06-02, D-08  
**Thực hiện** Nghiệm thu PA4 · API tự động + tích hợp Cloud

| Field | Specification |
| --- | --- |
| **Test Case** | TC-11-04 — Chuyển ngày tại nửa đêm Việt Nam |
| **Related Use Case** | UC-11 |
| **Context** | Cùng ngưỡng A đạt điều kiện trong suốt test và dữ liệu vẫn dưới 3h tuổi. |
| **Input Data** | Clock 2026-12-03T16:59:59Z và 2026-12-03T17:00:00Z, sau đó 2026-12-04T00:00:00Z. Làm mới fixture đúng lúc để cả ba lượt đều hợp lệ. |
| **Expected Output** | Dedup ngày lần lượt 2026-12-03, 2026-12-04, 2026-12-04. Tổng cộng đúng hai thông báo, tạo mới tại 17:00Z và không tạo bản thứ ba tại 00:00Z. |
| **Test Steps** | 1. Chạy job theo từng mốc.<br>2. Đọc key và số row sau mỗi lượt.<br>3. Đối chiếu dãy 1, 2, 2. |

### TC-11-05 · Bỏ qua cấu hình ngưỡng không hoạt động

**Truy vết** A1 · D-08  
**Thực hiện** CI API

| Field | Specification |
| --- | --- |
| **Test Case** | TC-11-05 — Bỏ qua cấu hình ngưỡng không hoạt động |
| **Related Use Case** | UC-11 |
| **Context** | Fixture có lượt không có ngưỡng và lượt chỉ có ngưỡng đã tắt. L1 có số vượt ngưỡng. |
| **Input Data** | Hai POST với cron secret giả lập hợp lệ. |
| **Expected Output** | Job hoàn tất mà không tạo notice mới trong cả hai lượt. Nếu đọc log, xác nhận không có hàng thông báo được lên lịch ghi. |
| **Test Steps** | 1. Chạy hai ngữ cảnh riêng.<br>2. So response và bảng notifications trước/sau. |

### TC-11-06 · Xử lý job không được phép hoặc phụ thuộc thất bại

**Truy vết** E1/E2 · FR-08, NFR-02  
**Thực hiện** CI API

| Field | Specification |
| --- | --- |
| **Test Case** | TC-11-06 — Xử lý job không được phép hoặc phụ thuộc thất bại |
| **Related Use Case** | UC-11 |
| **Context** | DB giả lập và log khả dụng trừ lượt gây lỗi log riêng. |
| **Input Data** | Thiếu/sai x-cron-secret. Các lượt có lỗi đọc threshold, đọc AQ, ghi notification, hoặc ghi log. |
| **Expected Output** | Cron không hợp lệ trả 401, không thao tác DB. Lỗi đọc/ghi chính trả thất bại và thử ghi log. Lượt lỗi log luôn kiểm response và số notice thật. Nếu đã lưu notice rồi thì khi chạy lại vẫn chỉ có đúng một theo dedup. Cách báo lỗi chỉ do log được ghi nhận riêng. |
| **Test Steps** | 1. Chạy từng biến thể.<br>2. Đối chiếu response, lần gọi adapter và DB khi hữu dụng. |

### TC-11-07 · Thông báo do job thật hiện cho đúng người

**Truy vết** Main · FR-08, AC-F06-03/04 · UC-06/07/11  
**Thực hiện** Nghiệm thu PA4 · Tay staging

| Field | Specification |
| --- | --- |
| **Test Case** | TC-11-07 — Thông báo do job thật hiện cho đúng người |
| **Related Use Case** | UC-11 |
| **Context** | Staging có hai tài khoản thử và SCR-07 đã gắn. Cron/evaluator chạy được với fixture cô lập. |
| **Input Data** | A đặt ngưỡng 100 cho L1. L1 có giá trị 101 hợp lệ. B không có ngưỡng tương ứng. |
| **Expected Output** | Job tạo 1 notice chưa đọc cho A. B không thấy notice. A đánh dấu đã đọc và trạng thái còn sau khi mở lại. |
| **Test Steps** | 1. Tạo ngưỡng.<br>2. Đưa fixture vào staging.<br>3. Quan sát scheduler/job.<br>4. Mở SCR-07 của A/B và thao tác đánh dấu. |

## UC-15 · Xem trang giới thiệu

Must · FR-14 · SCR-01

### TC-15-01 · Khách thấy mục đích, chức năng và điều kiện đăng nhập

**Truy vết** Main · AC-FR14-01  
**Thực hiện** CI Web

| Field | Specification |
| --- | --- |
| **Test Case** | TC-15-01 — Khách thấy mục đích, chức năng và điều kiện đăng nhập |
| **Related Use Case** | UC-15 |
| **Context** | Khách chưa đăng nhập, tải root / thành công. |
| **Input Data** | URL / và các phần nội dung công khai của UC-15 do người dùng cung cấp. |
| **Expected Output** | Trang giới thiệu hỗ trợ quyết định ra ngoài ở TP.HCM, mô tả AQI/PM2.5, thời tiết/lời khuyên, lịch sử/dự báo và ngưỡng/thông báo. Nội dung nêu rõ demo minh họa và yêu cầu đăng nhập để dùng tính năng. |
| **Test Steps** | 1. Mở / ở ngữ cảnh trình duyệt mới.<br>2. Duyệt các phần giới thiệu.<br>3. Kiểm có nút Đăng nhập. |

### TC-15-02 · Thử ba trạng thái minh họa và hai kỳ biểu đồ

**Truy vết** A1 · FR-14  
**Thực hiện** CI Web

| Field | Specification |
| --- | --- |
| **Test Case** | TC-15-02 — Thử ba trạng thái minh họa và hai kỳ biểu đồ |
| **Related Use Case** | UC-15 |
| **Context** | Khách ở SCR-01. Chặn mọi yêu cầu dữ liệu live trong bài kiểm tra. |
| **Input Data** | Chọn Tốt, Xấu, Thiếu dữ liệu. Chọn 24 giờ qua và 24 giờ tới. |
| **Expected Output** | Giá trị/nhãn đổi theo fixture demo. Trạng thái thiếu hiển thị AQI — và PM2.5 Chưa có dữ liệu. Hai kỳ được gắn nhãn tương ứng, URL vẫn ở landing, không gửi yêu cầu đọc dữ liệu live hoặc ghi account. |
| **Test Steps** | 1. Mở demo.<br>2. Chạy từng nút trạng thái và kỳ.<br>3. Đối chiếu UI, URL và network log. |

### TC-15-03 · Đi tới đăng nhập và mở chế độ tạo tài khoản

**Truy vết** A2 · AC-FR14-01 · nối UC-04  
**Thực hiện** CI Web

| Field | Specification |
| --- | --- |
| **Test Case** | TC-15-03 — Đi tới đăng nhập và mở chế độ tạo tài khoản |
| **Related Use Case** | UC-15 |
| **Context** | Khách ở SCR-01. |
| **Input Data** | Điểm vào Đăng nhập và lựa chọn Tạo tài khoản. |
| **Expected Output** | Đăng nhập mở /auth ở chế độ đăng nhập. Tạo tài khoản đổi form sang đăng ký. Tại bước điều hướng chưa gửi dữ liệu đăng ký. |
| **Test Steps** | 1. Bấm Đăng nhập.<br>2. Kiểm path và form.<br>3. Bấm Tạo tài khoản.<br>4. Kiểm tiêu đề/trường của form. |

### TC-15-04 · Định tuyến theo trạng thái phiên trên landing

**Truy vết** A3/E1/E2 · FR-14, FR-06  
**Thực hiện** CI Web

| Field | Specification |
| --- | --- |
| **Test Case** | TC-15-04 — Định tuyến theo trạng thái phiên trên landing |
| **Related Use Case** | UC-15 |
| **Context** | Dùng các ngữ cảnh A, ADM, phiên hết hạn refresh thất bại, và khách thuần. |
| **Input Data** | Mở / ở ba ngữ cảnh đầu. Mở /app với khách. |
| **Expected Output** | A tới /app. ADM tới /admin. Phiên hết hạn với refresh thất bại thấy landing công khai. Khách vào /app tới /auth?next=/app và không thấy dashboard. |
| **Test Steps** | 1. Mở từng URL độc lập.<br>2. Kiểm URL cuối, content và vùng bảo vệ. |

## NFR · Kiểm tra xuyên use case

NFR-01 đến NFR-08 · Kiểm theo persona và bề mặt liên quan

### TC-NFR-01 · Kiểm tra tương phản và điều khiển bằng bàn phím

**Truy vết** NFR-04 · D-11 · SCR-01–07  
**Thực hiện** Tay trình duyệt + CI Web hỗ trợ

| Field | Specification |
| --- | --- |
| **Test Case** | TC-NFR-01 — Kiểm tra tương phản và điều khiển bằng bàn phím |
| **Related Use Case** | Các use case liên quan ghi ở dòng truy vết |
| **Context** | Có các màn hình đã triển khai, trạng thái mặc định, focus, được chọn và lỗi. |
| **Input Data** | Các cặp màu chữ/nền thật và điều khiển hiển thị tại 390/1440 px, bao gồm landing. Thao tác Tab, Enter và Space theo từng control. |
| **Expected Output** | Tương phản chữ thường ≥4.5:1, chữ lớn và chỉ dấu thành phần áp dụng ≥3:1. Thấy focus, kích hoạt được các điều khiển cần thiết và trạng thái có nhãn đọc được. |
| **Test Steps** | 1. Dùng bàn phím với luồng chính.<br>2. Đo từng cặp màu bằng devtools/công cụ contrast.<br>3. Ghi màn hình, control và tỷ lệ. |

### TC-NFR-02 · Kiểm tra tràn ngang ở hai viewport

**Truy vết** NFR-07 · SCR-01–07  
**Thực hiện** CI Web + Tay kiểm xác nhận

| Field | Specification |
| --- | --- |
| **Test Case** | TC-NFR-02 — Kiểm tra tràn ngang ở hai viewport |
| **Related Use Case** | Các use case liên quan ghi ở dòng truy vết |
| **Context** | Landing, Auth, dashboard, các card và các panel có trong build đã triển khai. |
| **Input Data** | Chromium 390 và 1440 px, dữ liệu thường và nhãn dài, các trạng thái lỗi hoặc empty liên quan. |
| **Expected Output** | Trang không có tràn ngang do bố cục. Thao tác chính vẫn thấy được. Ghi màn hình/viewport có vấn đề. Vùng bản đồ tương tác có thể pan trong canvas như chủ đích. |
| **Test Steps** | 1. Mở từng màn trong matrix.<br>2. Đo document scrollWidth so với clientWidth và kiểm bố cục.<br>3. Lặp với trạng thái lỗi/empty. |

### TC-NFR-03 · Đo độ trễ dashboard với cache có sẵn

**Truy vết** NFR-01 · UC-01 · Mục tiêu đề xuất PA2  
**Thực hiện** Tay staging · k6 đề xuất

| Field | Specification |
| --- | --- |
| **Test Case** | TC-NFR-03 — Đo độ trễ dashboard với cache có sẵn |
| **Related Use Case** | Các use case liên quan ghi ở dòng truy vết |
| **Context** | Staging cho phép chạy tải và dữ liệu đã warm cache. |
| **Input Data** | 50 người dùng mô phỏng. Đo GET /api/air-quality/current?locationId=L1 và GET /api/map/snapshot theo hai lượt độc lập. Chạy lặp 3 lần, ghi môi trường và tỷ lệ lỗi. |
| **Expected Output** | So với P95 ≤2 giây theo PA2. Báo P95 từng lần và error rate, tách thời gian refresh provider khỏi phép đo. Mục tiêu vẫn đề xuất đến khi duyệt. |
| **Test Steps** | 1. Warm cache.<br>2. Chạy tải theo đợt đã cấu hình.<br>3. Lưu kịch bản/thời lượng và thống kê từng lượt. |

### TC-NFR-04 · Quan sát chọn khu vực và đọc AQI

**Truy vết** NFR-03 · UC-01 · Mục tiêu đề xuất PA2  
**Thực hiện** Tay UAT có điều phối

| Field | Specification |
| --- | --- |
| **Test Case** | TC-NFR-04 — Quan sát chọn khu vực và đọc AQI |
| **Related Use Case** | Các use case liên quan ghi ở dòng truy vết |
| **Context** | 5 người đại diện, có đồng ý tham gia, dùng build staging cùng cấu hình. |
| **Input Data** | Yêu cầu chọn L2 và đọc AQI đúng, không hướng dẫn thao tác cụ thể. |
| **Expected Output** | Ít nhất 4/5 hoàn thành đúng không cần trợ giúp trong ≤60 giây theo PA2. Ghi thời gian và vướng mắc từng lượt. |
| **Test Steps** | 1. Cấp nhiệm vụ với cùng kịch bản.<br>2. Bấm giờ.<br>3. Ghi outcome ẩn danh và tổng hợp. |

### TC-NFR-05 · Kiểm tra RLS bằng danh tính A và B trên Cloud

**Truy vết** NFR-02, NFR-08 · BR-06 · UC-04/05/06/07  
**Thực hiện** Tích hợp Cloud trong PA4 · Ghi Blocked riêng cho saved-location CRUD nếu thiếu chức năng hoặc dữ liệu thử

| Field | Specification |
| --- | --- |
| **Test Case** | TC-NFR-05 — Kiểm tra RLS bằng danh tính A và B trên Cloud |
| **Related Use Case** | Các use case liên quan ghi ở dòng truy vết |
| **Context** | Staging có tài khoản A và B, mỗi bên có bản ghi riêng. Phiên kiểm tra dùng quyền người dùng. |
| **Input Data** | Profile, vị trí đã lưu, ngưỡng và thông báo của A. User B đọc phạm vi của mình và xác minh chính sách update/delete trên cài đặt được phép test. |
| **Expected Output** | B chỉ đọc được dữ liệu được phép. Cài đặt và notice của A vẫn giữ nguyên. Ghi nhận riêng kết quả route và RLS để xác định tầng đã kiểm. |
| **Test Steps** | 1. Đọc bằng A để lấy baseline.<br>2. Chạy ma trận quyền từ phiên B vào Supabase staging.<br>3. Kiểm lại bằng A.<br>4. Dọn đúng fixture của lượt. |

## Ca tham chiếu ngoài phạm vi chạy

Ba ca dưới đây mô tả phần Should/Could đã có trong sản phẩm. Bộ chạy PA4 loại các ca có nhãn `@optional`.

### UC-13 · Xem hướng dẫn AQI tổng quát

Could · FR-12 · SCR-02

#### TC-13-01 · Hiển thị lời khuyên phù hợp với nhóm US AQI

**Truy vết** Draft · AC-F08-01  
**Thực hiện** Tham chiếu

| Field | Specification |
| --- | --- |
| **Test Case** | TC-13-01 — Hiển thị lời khuyên phù hợp với nhóm US AQI |
| **Related Use Case** | UC-13 |
| **Context** | A ở SCR-02, fixture advice gắn với mức AQI và nhóm mưa/UV. |
| **Input Data** | US AQI 151. Fixture lời khuyên chung, không y khoa. Lượt staging dùng một response thực đã lọc. |
| **Expected Output** | UI giữ giá trị 151, nhóm Xấu và lời khuyên tương ứng. Ở lượt staging người kiểm tra xác nhận nội dung tổng quát, không có chẩn đoán hoặc hướng dẫn điều trị. Không đối chiếu câu chữ cố định. |
| **Test Steps** | 1. Mở card.<br>2. So dữ liệu/nhóm.<br>3. Rà nội dung của lượt staging. |

#### TC-13-02 · Không tạo hướng dẫn kiểu AQI tốt khi thiếu dữ liệu

**Truy vết** Draft · AC-F08-02  
**Thực hiện** Tham chiếu

| Field | Specification |
| --- | --- |
| **Test Case** | TC-13-02 — Không tạo hướng dẫn kiểu AQI tốt khi thiếu dữ liệu |
| **Related Use Case** | UC-13 |
| **Context** | A ở SCR-02 và có fixture trạng thái thiếu AQI hoặc chuẩn không nhận dạng. |
| **Input Data** | US AQI=null. Lượt khác cấp chuẩn không xác định qua fixture tầng dữ liệu khi có hợp đồng trường. |
| **Expected Output** | Trạng thái phân loại không khả dụng. Không hiển thị nhãn Tốt hoặc lời khuyên hàm ý AQI Tốt. |
| **Test Steps** | 1. Cấp từng biến thể.<br>2. Quan sát nhóm AQI và nội dung advice. |

### UC-14 · Theo dõi chất lượng dữ liệu và dự báo

Should · FR-13 · Trang quản trị hiện hữu

#### TC-14-01 · Quyền truy cập màn quản trị

**Truy vết** Draft · AC-F09-02 · Kiểm tra shell hiện hữu  
**Thực hiện** Tham chiếu

| Field | Specification |
| --- | --- |
| **Test Case** | TC-14-01 — Quyền truy cập màn quản trị |
| **Related Use Case** | UC-14 |
| **Context** | Có ngữ cảnh khách, A thường và ADM. |
| **Input Data** | Mỗi ngữ cảnh mở /admin. |
| **Expected Output** | Khách đi qua đăng nhập. A đến trang từ chối. ADM thấy shell. Không suy ra widget monitoring từ shell. |
| **Test Steps** | 1. Mở /admin ở từng ngữ cảnh.<br>2. Đọc URL và nội dung được phép. |
