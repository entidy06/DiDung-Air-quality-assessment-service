# 03 · Đỉnh triều và cảnh báo chính thức

[Tổng quan](../2026-12-13-flood-watch-v4.md) · Đã duyệt

## Chọn đúng thông tin tại T

- Đối chiếu [danh sách nguồn V2](../../reports/tide-d1-v2/validation/sources.csv) với PDF lưu sẵn của mùa 2025 và [bộ đọc bản tin](../../../didung-flood-ml/src/hcm_old_tide.py). Giữ nguồn, mã băm, số bản tin, thời gian phát, thời điểm khả dụng và khoảng dự báo. [Bảng ba giờ hiện có](../../../didung-flood-ml/src/hcm_old_3h_evidence.py) chốt lúc đầu ngày, chỉ dùng đối chiếu khi cùng phiên.
- Với từng trạm và khung, chọn bản tin dự báo mới nhất đã khả dụng ≤ T, bao phủ cả khung. Đề xuất giới hạn tuổi 24 giờ tính từ giờ phát đến T để tránh dùng bản tin cũ khi thiếu phiên. Giờ phát đại diện cho giờ khả dụng nếu thiếu giờ đăng, ghi rõ giả định và tính lại độ phủ khi trễ ba giờ. Nếu phiên mới thay thế bị lỗi, ghi thiếu thay vì âm thầm dùng phiên cũ.
- Chỉ đọc cột **dự báo**. Giữ từng đỉnh có giờ, ngày và cao độ hợp lệ. Đổi 24:00 thành 00:00 ngày sau. Đỉnh đúng cuối khung chuyển sang khung tiếp. Có một đỉnh vẫn dùng được nếu bảng nguồn đầy đủ. Hai đỉnh trong một khung thì liệt kê cả hai và dùng cấp cao nhất. Bản ghi trùng mâu thuẫn, giờ mơ hồ hoặc thiếu ô cần thiết phải được rà.
- Bản tin đủ dữ liệu nhưng không ghi đỉnh trong khung có trạng thái riêng. Không nội suy mực nước giữa hai đỉnh, kéo dài cảnh báo sang khung khác hay kết luận nước thấp.

## Cấp tại trạm và điều kiện áp dụng

Tra ngưỡng theo trạm và phiên có hiệu lực ở ngày phát lại. Ví dụ [bản tin ngày 03/11/2026](https://www.phongchonglutbaotphcm.gov.vn/phocadownload/2026/11-2026/HCMC_TVHN_20261103.pdf) ghi các mốc 1,40 / 1,50 / 1,60 m cho Phú An và Nhà Bè. Với các mốc đó, 1,50 m thuộc BĐ II và 1,60 m thuộc BĐ III. Lấy cấp cao nhất đã chạm, so trước khi làm tròn. Không áp mốc năm 2026 cho năm 2025 nếu chưa xác nhận từ nguồn có hiệu lực khi đó.

Chỉ bật tín hiệu tại điểm khi đỉnh đạt ít nhất BĐ I, điểm nhạy triều và cặp trạm–điểm đã được xác nhận theo [01](01-sites.md). Mức BĐ thuộc trạm. Thiếu mốc thì giữ số đo dự báo và giờ, để cấp chưa biết. Thiếu liên hệ thì hiển thị bối cảnh từng trạm sẵn có riêng biệt. Không suy độ sâu nước đường từ độ cao đỉnh. Ridge V3 chỉ dự báo sai số cực đại ngày, không áp vào từng đỉnh.

## Bản tin có cảnh báo địa bàn

Chỉ dùng mục cảnh báo được rà thủ công có đơn vị phát, liên kết gốc, giờ phát, thời gian hiệu lực, phạm vi, nội dung và trạng thái thay thế hoặc thu hồi. Chỉ trình bày khi đã có ở T và hiệu lực giao khung đang xem. Nêu đúng đoạn đường nếu được chỉ đích danh. Nếu chỉ nêu địa bàn bao trùm điểm, giữ nguyên tên và cấp địa bàn. Không biến bảng số trạm thành cảnh báo chính thức cho đường.

**Nghiệm thu** — Phân biệt được có đỉnh dưới mốc, có đỉnh đạt mốc, không có đỉnh trong khung, thiếu nguồn, thiếu ngưỡng và chưa xác minh trạm. Thiếu kho cảnh báo chỉ có nghĩa chưa đối chiếu được.

## V4.1 · Ridge V2 tham gia quyết định ngày mai

Quy tắc không hiệu chỉnh từng đỉnh ở trên vẫn giữ nguyên. Thêm một nhánh riêng cho ngày D, chốt **12:00 ngày D−1** theo giờ Việt Nam. Sử dụng [hệ số đã khóa của V2](../../reports/tide-d1-v2/final/model.json), không thay bằng tệp refit V3. Lưu mã băm tệp, phiên bản và thời điểm chốt.

1. Chọn bản tin đúng ngày D−1, có sẵn lúc chốt và đủ đúng hai đỉnh dự báo khác giờ trong ngày D. Kiểm tra mã trạm, đơn vị mét, giờ hiệu lực, thứ tự và tính đầy đủ. Chỉ dùng cho Phú An (0) hoặc Nhà Bè (1). Giữ đỉnh gốc hợp lệ nếu không đủ điều kiện Ridge.
2. Tạo ba biến theo thứ tự trong tệp gồm đỉnh cao nhất, mã trạm và chênh lệch đỉnh lớn trừ đỉnh nhỏ. Chuẩn hóa từng biến bằng mean và scale đã lưu. Phần dư bằng intercept_m cộng tổng tích từng biến chuẩn hóa với coefficients_m tương ứng. Cực đại V2 bằng cực đại bản tin cộng phần dư. Không chuẩn hóa lại theo lô web.
3. Phạm vi đã học là 01/09–30/11. Ngoài mùa, bản đồ vẫn dùng mưa và bản tin gốc, ghi V2 ngoài phạm vi. Không gán V2 cho dữ liệu 2025 thuộc tập huấn luyện hoặc lấy mẫu trong tập kiểm tra để chỉnh hệ số.
4. Trả giá trị gốc, giá trị V2, chênh lệch và trạng thái so mốc riêng. V2 có thể bổ sung lý do theo dõi trong ngày khi vượt mốc theo [04](04-decision.md), không đổi cấp do cơ quan phát hoặc giờ đỉnh. Thiếu dữ liệu, sai mã băm, sai số biến hoặc scale bất hợp lệ thì bỏ nhánh Ridge và ghi lý do.

**Đối chiếu có sẵn** — [Dòng Nhà Bè ngày 10/11/2026](../../reports/tide-d1-v2/final/predictions.csv) có cực đại bản tin 1,570 m và dự báo V2 xấp xỉ 1,5734 m. Đây là dữ liệu trạm. Không có suy luận đường cụ thể từ dòng này.

**Nguồn vận hành** — Đợt đầu dùng lại bộ đọc PDF Python qua lệnh nhập có người rà. Lưu phiên, trạm, thông số, tệp băm, giờ phát và giờ hệ thống nhận. Không truyền khóa quản trị cho trình duyệt. Nếu người rà chưa nạp kịp thì chỉ dùng các nhánh hợp lệ khác.
