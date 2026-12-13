# 03 · Ma trận 19 yêu cầu và trạng thái tính năng

[Mục lục](README.md) · [Phân công](00-jira.md) · [Mẫu PA5](https://docs.google.com/document/d/1s3f8w0kwpWyAgqMwN6V7FojXWpLVFCXLqXEu658bB-8/edit?tab=t.0)

**T1, T2, T4** · Tiến đối chiếu [PA4 §5](https://docs.google.com/document/d/1CMeGU2wBpRw5DwQc1rka08P59ONGcgq4y1z0GUK0pM8/edit) với [sổ kết quả](17-so-34-ca.md). Các mã dưới đây được lấy từ ma trận đã lập. Dấu — nghĩa là chưa kết luận trên bản PA5.

| Yêu cầu | Cần chứng minh | Ca PA4 liên quan | Trạng thái và link |
|---|---|---|---|
| FR-01 | Thu thập dữ liệu không khí và thời tiết theo lịch, truy được khu vực và nguồn | TC-T-01, TC-T-02, TC-T-03 | — |
| FR-02 | Dữ liệu hợp lệ được lưu, giữ số 0, phân biệt dữ liệu thiếu, lỗi hoặc cũ | TC-T-01, TC-T-02, TC-T-05, TC-B-05, TC-UI-11 | — |
| FR-03 | AQI, PM2.5 đúng khu vực, nhãn mô hình, thời gian và trạng thái | TC-T-06, TC-UI-04, TC-UI-09, TC-UI-10, TC-UI-11 | — |
| FR-04 | Bản đồ cùng khu vực với lịch sử 24h, 48h và 7 ngày | TC-T-08, TC-UI-06, TC-UI-12 | — |
| FR-05 | PM2.5 mặc định +1…+6 từ giờ phát hành đã xác minh, có nguồn và đơn vị | TC-T-05, TC-UI-07, TC-UI-08 | — |
| FR-06 | Đăng ký, xác thực, xử lý phiên và bảo vệ trang riêng | TC-T-04, TC-T-07, TC-T-09, TC-UI-02, TC-UI-03, TC-Q-03 | — |
| FR-07 | Lưu, sửa, xóa khu vực và ngưỡng đúng chủ sở hữu | TC-T-04, TC-B-01, TC-B-02, TC-B-07 | — |
| FR-08 | Chỉ tạo thông báo với dữ liệu đủ điều kiện, đúng ngày Việt Nam | TC-T-03, TC-B-03, TC-B-04, TC-B-05 | — |
| FR-09 | Xem và đánh dấu đã đọc theo từng tài khoản | TC-T-04, TC-B-06 | — |
| FR-10 | Phân biệt đang tải, rỗng, cũ, lỗi và thử lại | TC-UI-05, TC-UI-08, TC-UI-09, TC-UI-10, TC-UI-11 | — |
| FR-14 | Trang công khai nêu công dụng, điều kiện truy cập và đường dẫn tài khoản | TC-UI-01 | — |
| NFR-01 | P95 từng API có cache ≤ 2 giây với 50 người đồng thời | TC-Q-01 | — |
| NFR-02 | Đúng quyền và phản hồi cho toàn bộ ca bảo vệ đã liệt kê | TC-T-03, TC-T-04, TC-T-07, TC-T-09, TC-B-02, TC-Q-03 | — |
| NFR-03 | Ít nhất 4/5 người chọn khu vực và đọc AQI trong 60 giây không trợ giúp | TC-Q-02 | — |
| NFR-04 | Kiểm tra bàn phím, tương phản và PA3 P1–P7 | TC-UI-14 | — |
| NFR-05 | Mọi lỗi nguồn đã mô phỏng đều có trạng thái đúng | TC-T-02, TC-T-09, TC-B-05, TC-UI-08, TC-UI-09, TC-Q-03 | — |
| NFR-06 | Giữ nguồn và mốc thời gian ở mọi ca dữ liệu tổng hợp liên quan | TC-T-01, TC-T-02, TC-T-05, TC-T-06, TC-T-08, TC-UI-04 | — |
| NFR-07 | Không tràn ngang do bố cục tại 390 và 1440 px | TC-UI-13 | — |
| NFR-08 | Hai tài khoản cách ly dữ liệu, minh chứng được ẩn danh | TC-T-04, TC-T-07, TC-B-01, TC-B-06 | — |

## Bảng Feature Status cho báo cáo

| Use case | Priority | Nguồn cần đọc | Done / Partial / Not done | Minh chứng, giới hạn |
|---|---|---|---|---|
| UC-01 Xem hiện trạng | Must | FR-03, FR-10 | — | — |
| UC-02 Dự báo PM2.5 | Must | FR-05, D-07 | — | — |
| UC-03 Bản đồ và lịch sử | Must | FR-04, D-09 | — | — |
| UC-04 Tài khoản | Must | FR-06 | — | — |
| UC-05 Lưu khu vực | Must | FR-07 | — | — |
| UC-06 Đặt ngưỡng | Must | FR-07 | — | — |
| UC-07 Thông báo | Must | FR-09 | — | — |
| UC-08 Nạp và kiểm tra dữ liệu | Must | FR-01/02 | — | — |
| UC-09 Nguồn, thời gian và nhãn dữ liệu | Must | FR-03/04/05 | — | — |
| UC-10 Xử lý dữ liệu không khả dụng | Must | FR-10 | — | — |
| UC-11 Đánh giá ngưỡng | Must | FR-08, D-08 | — | — |
| UC-15 Landing page | Must | FR-14 | — | — |
| UC-12 So sánh ML | Should | FR-11, D-10 | — | Hoãn theo thiết kế |
| UC-13 Lời khuyên | Could | FR-12 | — | TC-C-01 tính riêng |
| UC-14 Giám sát quản trị | Should | FR-13, D-10 | — | Hoãn, vẫn kiểm soát quyền |

**Quy ước nhóm đề xuất** — Done khi có đủ hành vi và bằng chứng. Partial khi mới đáp ứng một phần. Not done khi chưa triển khai. Nếu chưa thể kiểm tra, ghi rõ phần thiếu ở Notes và giữ kết luận mở đến lúc rà soát. Ví dụ, có API nhận khoảng 7 ngày nhưng người dùng chỉ chọn được 24 giờ thì UC-03 còn Partial.

## Các quyết định ảnh hưởng trực tiếp đến kết luận

- D-06 giữ số AQI gốc, hiển thị bốn nhóm 0–50, 51–100, 101–150, từ 151. Đừng gọi bốn nhóm này là toàn bộ thang phân loại EPA.
- D-07 coi quá 3 giờ là cũ. Phân biệt giờ hiệu lực, giờ phát hành mô hình và giờ hệ thống tải về. Thiếu giờ phát hành thì giữ trạng thái chưa xác minh.
- D-08 áp dụng giá trị ≥ ngưỡng. Tối đa một thông báo mỗi ngưỡng mỗi ngày lịch Asia/Ho_Chi_Minh. Bản ghi thiếu, cũ hoặc không hợp lệ bị loại.
- TC-T-04 yêu cầu 401 theo quyết định BA ở PA4 Drive. [Ca kỹ thuật TC-05-04](https://github.com/entidy06/DiDung-Air-quality-assessment-service/blob/4aa13ac/tests/requirements.pa4-api.ts#L169-L181) kỳ vọng 404. Ghi nhận sai khác hợp đồng và kiểm tra độc lập việc bảo toàn dữ liệu. H2 bàn giao bằng chứng, Tiến xác nhận kết luận.
