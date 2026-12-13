# DiDung V4.1 · Kết quả triển khai và giới hạn

**13/12/2026** · [Spec đã duyệt](../../specs/2026-12-13-flood-watch-v4.md) · [Cách chạy và vận hành](operations.md) · [Số liệu](benchmark.json) · [Danh mục](sites.json)

Đã có bộ quyết định chung cho web và phát lại, ba migration, API và giao diện Mapbox. Máy phát triển dùng chế độ minh họa. Chưa áp dụng migration, nạp dữ liệu, bật lịch hoặc phát hành lên Cloud. Chưa kiểm chứng bản đồ tải nền Mapbox thật trên máy này.

## Hiển thị đường nào?

| Tệp có thể mở | Nội dung | Giới hạn |
|---|---|---|
| [Phát lại 28/11/2026](replay-2026-11-28.geojson) | Giao lộ Huỳnh Tấn Phát – Phú Thuận tại [106.7319535, 10.7307983]. IFS 13,4 mm trong khung 12–15 giờ, ngưỡng 5,75 mm | Chỉ đánh dấu do mưa. Các số Phú An và Nhà Bè là bối cảnh. Chưa kết luận ngập thật |
| [Minh họa UI](demo.geojson) | Hai ghim giao lộ và một LineString Trần Xuân Soạn, gồm cả mưa và triều | Liên hệ trạm, độ nhạy bổ sung, mưa và các trạng thái đều phục vụ minh họa. Không đưa vào DB vận hành |

Dữ liệu đường [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright) ngày 01/06/2026 được đối chiếu với danh mục [CSGT TP.HCM](https://congan.hochiminhcity.gov.vn/wps/portal/Home/trang-chu/noi-dung-chi-tiet/tin-chuyen-nganh/tin%2Bhoat%2Bdong/phong%2Bcsgt%2Bcanh%2Bbao%2B122%2Bdiem%2Bngap%2Bnuoc%2Btren%2Bdia%2Bban%2Btphcm?WCM_Page.CATP_Menu_TinTucChiTiet_Related=1). Ba trong sáu địa điểm ghép được hình học, cùng vùng IFS. Đã kiểm tra tên đường, nút chung, chuỗi way, điểm neo và ô lưới. Chưa khảo sát tại chỗ. Bảy Hiền, Mai Chí Thọ – Tố Hữu và kè lô F Thanh Đa chờ xác minh. Chưa có cặp trạm–đường được xác nhận. T2 và T3 chỉ có bằng chứng nhạy triều nên vẫn thiếu cơ sở bật cờ trực tiếp.

## A · Kết quả ngoại tuyến

- **Ridge V2** dùng lại [tệp hệ số 316 mẫu](../tide-d1-v2/final/model.json). Tái lập 161 dòng dự báo bằng TypeScript, sai khác lớn nhất **2,22 × 10⁻¹⁶ m**. Đây là kiểm tra triển khai công thức. MAE gốc và giới hạn của kỳ kiểm tra đã công bố trong [báo cáo V2](../tide-d1-v2/README.md). Không huấn luyện lại và không mở kỳ đánh giá mới.
- **Mưa** có 11.648 khóa vùng–khung năm 2025. Đã tải thêm 299 phiên [Open-Meteo Single Runs](https://open-meteo.com/en/docs/single-runs-api) cho vùng chứa ba vị trí. Phiên 00 UTC phục vụ ngày mai và lịch sử 90 ngày. Phiên 06 UTC phục vụ hai khung ngắn. Kiểm tra giờ khởi tạo, đơn vị, tọa độ và từng giờ kết thúc. Thời điểm tải hồi cứu không chứng minh dữ liệu đã có đúng giờ trong quá khứ.
- **Triều** đọc 186 bản tin đã đối chiếu mã băm, tương ứng 372 phiên trạm của 2025 và 2026. Khi giả định đăng trễ thêm ba giờ, số lượt có bản tin trạm cho khung hiện tại năm 2025 giảm từ 1.428 xuống 1.276, khung kế từ 1.426 xuống 1.274. Một lượt tính theo trạm và thời điểm chốt.
- **Phát lại 2025** có 4.368 lượt khung hiện tại và 4.362 lượt khung kế tiếp. Loại 6 khung đích sau 30/11. P90 tạo 25 và 26 cờ mưa tương ứng. Gộp trùng được 26 khung, tức 78 giờ theo dõi tại R3. P85 tạo 111 giờ và P95 tạo 24 giờ. Đây là khảo sát ngưỡng, không dùng để chọn lại theo nhãn.
- **Ngày mai năm 2026** có 91 ngày × 3 địa điểm đã định vị. Có 22 ngày R3 đạt ngưỡng mưa trong minh họa hồi cứu. Không có lần nào riêng V2 làm vượt mốc I tại trạm. Nghiên cứu đã dùng các kỳ này trước đó nên không gọi là tập độc lập mới.

### Có cải thiện khả năng nhận ra ngập đường không?

Chưa đánh giá được. Ba ô–khung ứng viên R3 thuộc hai nhóm sự kiện trong dữ liệu 2025 có trước danh mục CSGT tháng 10/2026. Bộ phát lại minh họa giả định đã biết danh mục để khảo sát thời lượng, không dùng để chấm độ chính xác. Tập so sánh cùng điểm có đủ hai nhánh gồm **0 điểm–ngày**. Các bộ đếm 0 trong commonDenominator không biểu thị 0% hiệu quả. Không có nhãn khô độc lập để tính tỷ lệ báo sai. Bảng phân rã lý do và thời lượng từng tuần nằm trong [benchmark.json](benchmark.json).

## Có thể học tiếp sau V4.1

1. **Tại trạm** tiếp tục lưu bản tin thực sự nhận được trước 12 giờ ngày trước và đỉnh thực đo được công bố sau ngày đích. Giữ nguyên đặc trưng, đơn vị, mã trạm, mã băm và phiên nguồn. Tách giai đoạn tương lai theo thời gian trước khi so Ridge mới với V2 và bản tin. Tính MAE, Balanced MAE khi đủ cấp, sai số theo trạm, bỏ sót và báo dư cấp III. Dữ liệu ngoài mùa cần đánh giá riêng.
2. **Trên đường** lưu quan sát độc lập có giờ, đúng đoạn, nguồn và mã đợt. Cần cả ngập và khô được xác nhận. Một điểm không có tin tức hoặc không được đánh dấu vẫn chưa biết. Các cờ do quy tắc sinh ra chỉ là dự báo. Không dùng làm nhãn thật để huấn luyện.
3. **Đổi model** sau khi có kết quả tốt hơn trên dữ liệu chưa xem, cập nhật phiên và mã băm theo spec mới. Hệ thống hiện không tự huấn luyện hoặc tự thay hệ số. Bảng nhãn đường, nếu cần, phải có spec và migration riêng.
