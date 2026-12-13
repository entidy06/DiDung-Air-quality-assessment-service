# 07 · Đánh giá và bàn giao

[Tổng quan](../2026-12-13-flood-watch-v4.md) · Đã duyệt

## Câu hỏi cần trả lời

Kết hợp hai nguồn có giúp nhận ra thêm đợt từng ghi nhận ngập tại đúng điểm, và người dùng phải theo dõi thêm bao nhiêu giờ? [Kiểm kê ban đầu](../2026-12-13-didung-canh-bao-mua-trieu-theo-diem.md#1-quyết-định-và-căn-cứ) có 92 ô–khung dương thuộc 10 nhóm sự kiện, 0 mẫu khô và 5 ô–khung chưa rõ. Đây là dữ liệu toàn bộ nghiên cứu cũ. Chưa biết bao nhiêu nhóm khớp sáu ứng viên.

## Tách ba loại dữ liệu

| Loại | Điều kiện | Được phép báo cáo |
|---|---|---|
| Phát lại có căn cứ tại T | Hồ sơ điểm, liên hệ, phiên dự báo, ngưỡng đều có thể xác lập ở T theo từng nhánh | Độ phủ, thời lượng theo dõi và đối chiếu sự kiện có bằng chứng độc lập |
| Minh họa hồi cứu | Dùng thông tin có sau T, ví dụ danh mục năm 2026 cho khung năm 2025 | Mô tả luồng và lý do chưa đủ điều kiện. Loại khỏi chỉ số dự báo |
| Giả lập | Số hoặc liên hệ được dựng để minh họa, gồm điểm A | Chỉ xem trạng thái UI. Loại khỏi toàn bộ chỉ số thực nghiệm |

Danh sách sáu điểm được chọn sau mùa 2025 nên kết quả có thiên lệch chọn mẫu kể cả khi rà được hồ sơ cũ. Không coi đây là tập kiểm tra độc lập. Không mở lại tập kiểm tra Ridge 02–12/12/2026 để chọn ngưỡng.

## Quy trình đối chiếu

1. Khóa danh mục, tiêu chí ghép, ngưỡng, phiên nguồn và quy tắc trước khi xem kết quả. Tạo bảng đủ khóa điểm × T × khung đích kể cả khi thiếu nguồn. Trong mùa có 728 lần chốt mỗi điểm, mỗi lần hai khung, một khung cuối vượt phạm vi. Đối soát 6 × (728 × 2 − 1) = 8.730 khóa trong mùa. Đây là lượt quyết định, không phải các sự kiện độc lập.
2. Giữ mã nhóm sự kiện gốc. Chỉ ghép khi chứng cứ độc lập xác nhận đúng điểm hoặc đúng đoạn và có thời gian đủ gán cho một khung. Dùng giờ quan sát, không dùng giờ đăng bài. Trường hợp chỉ biết ngày, vị trí mơ hồ, khoảng giờ không phân giải được hoặc dùng chính sự kiện để xác lập điểm thì ghi lý do loại. Nhiều ảnh cùng đợt không làm tăng số đợt.
3. Chạy ba cách trên cùng dữ liệu đã khóa. Mưa riêng dùng cờ mưa, triều riêng dùng cờ triều, kết hợp theo dõi khi ít nhất một cờ bật. Báo riêng giao của hai cờ trong **cùng khung**. Tách thông tin chính thức khỏi phép so sánh này để tránh tính công của bản tin cho quy tắc.
4. So sánh chính trên **cùng tập điểm–khung đủ điều kiện cho cả hai nhánh**, tách hạn 0–3 giờ và 3–6 giờ. Đếm một nhóm tối đa một lần mỗi hạn nếu có ít nhất một cặp đúng điểm và khung trong nhóm được gắn cờ. Báo tử số, mẫu số, mã nhóm chỉ mưa bắt được, chỉ triều bắt được và cả hai cùng bỏ sót. Không cộng số nhóm của hai hạn.
5. Báo vận hành riêng trên toàn bộ khóa trong mùa. Đếm khung đủ dữ liệu, thiếu từng nguồn, chưa xác minh liên hệ, chưa đủ lịch sử, số trường hợp chỉ một nhánh hoạt động và số có cả hai tín hiệu. Với mỗi điểm và tuần, hợp các khung đích được theo dõi từ hai lần chốt trước khi nhân ba giờ. Tách tuần thiếu ngày, báo cả tổng số giờ có thể đánh giá.
6. So sánh P85/P90/P95 và giả định nguồn trễ thêm ba giờ trên độ phủ và thời lượng. Không tối ưu lại theo các sự kiện này. Nếu mẫu số bằng 0, báo “Chưa đánh giá được” cùng lý do. Khi không có mẫu khô xác nhận, không tính precision, tỷ lệ báo sai hoặc độ chính xác toàn thành phố. Một khung không có báo cáo ngập vẫn là chưa biết.

## Đầu ra và quyết định tiếp theo

- **Giai đoạn A** — Đề xuất lưu báo cáo tại `docs/reports/flood-watch-v4/` gồm danh mục và trạng thái sáu điểm, kiểm kê nguồn, bảng quyết định và lý do loại, bảng so sánh, cấu hình khóa, giới hạn và hướng dẫn tái lập. Chỉ đóng gói lát cắt cần thiết cho demo.
- **Giai đoạn B và C** — Bàn giao API trực tiếp, bản đồ và gói minh họa độc lập có nhãn tương ứng. Có thể hoàn tất bản thử khi chưa có cặp trạm–điểm nào được xác nhận, với điều kiện không gắn cờ triều tại điểm thật và ghi rõ giới hạn.
- **Trước khi phát hành rộng** — Muốn kiểm chứng tiếp cần theo dõi một giai đoạn tương lai sau khi khóa quy tắc, thu thập cả xác nhận ngập và khô đúng điểm, đúng giờ. Việc này cần phạm vi riêng. Không tạo bộ test phần mềm trong đề xuất này.

## Bổ sung bắt buộc cho V4.1

- Giữ đánh giá hai khung năm 2025 ở trên để xem giới hạn dữ liệu. Không đưa hệ số V2 đã học cả năm 2025 vào phép chấm ấy. Giai đoạn B xây dựng dịch vụ theo [05](05-integration.md), gói minh họa thuộc giai đoạn C và tách khỏi API vận hành.
- **Mức trạm** — Đối chiếu đầu ra suy luận từ hệ số V2 với [dự báo đã lưu](../../reports/tide-d1-v2/final/predictions.csv) trên 161 khóa, kiểm tra mã trạm, đơn vị và độ lệch số học ở mức 10⁻⁸ m. Đây là kiểm tra tái lập, không phải kỳ kiểm tra độc lập mới. Không dùng để chỉnh hệ số.
- **Mức đường theo ngày** — Tách mưa, bản tin gốc, mưa + bản tin gốc, mưa + bản tin + V2. Cùng mẫu số điểm–ngày có đủ dữ liệu phù hợp và liên hệ đã xác minh. Báo riêng số lần chỉ V2 làm bật cờ, đợt bắt thêm, số ngày theo dõi tăng và thiếu liên hệ. Muốn đánh giá mưa theo cùng phiên cần nạp thêm IFS 00 UTC tương ứng, kiểm tra ngày bắt đầu có bằng chứng địa điểm. Mùa 2026 đã được xem trong nghiên cứu, chỉ dùng hồi cứu. Nếu thiếu nhãn, chỉ báo độ phủ và thay đổi tín hiệu.
- **Mức giao sản phẩm** — Liệt kê ứng viên đã có tọa độ, đã khớp vùng, đã khớp trạm, lên API, hiện đúng trên bản đồ và lý do loại. Xác nhận số ID trong danh sách bằng số feature, thời gian và tên khớp DB. Kiểm tra thủ công bản đồ 360 và 728 px, mất token, trống và lỗi. Không tự tạo bộ test phần mềm.
- Chỉ công bố lớp thử nghiệm có dữ liệu trực tiếp khi ít nhất một điểm đã xác minh đầy đủ cho một nhánh và đã đối chiếu từ nguồn đến bản đồ. Không đặt chỉ tiêu phải có điểm sáng màu trong mỗi phiên. Không suy ra tác dụng thực tế chỉ từ độ chính xác tại trạm.
