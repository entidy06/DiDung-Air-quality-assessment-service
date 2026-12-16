# DiDung · V4.3–V4.7 và V5.0 thử nghiệm theo đoạn đường

**Đã duyệt: V4.3–V4.7 và V5.0 xếp hạng thử nghiệm.** Mục tiêu phiên đêm 13–14/12/2026: chạy được trên máy phát triển, có dữ liệu nguồn, trọng số và kết quả tái lập. Tách bản thử xếp hạng khỏi mục tiêu V5.0 phân loại ngập/khô.

## Dữ liệu và quyết định cần duyệt

Rà ngày 13/12 trong `didung-flood-ml/data/processed/hcm_old_zone_review_v15/`:

- `labeled_cell_examples_3h.parquet`: 80 ô–khung dương, 60 ô, 22 ngày, 14 nhóm sự kiện. Tất cả `target=1`. Đây không phải 80 đoạn đường.
- `flood_observation_log.parquet`: lọc `target=1` và hình học `LINESTRING`, đếm duy nhất theo hình học WGS84, ngày và khung được 17 khóa, 13 hình học khác nhau, 7 nhóm sự kiện **trước** rà trùng hình học, phạm vi và nguồn. Một đoạn có thể đi qua nhiều ô. Không nhân nhãn theo số ô.
- `dry_surface_observations.parquet`: 4 ghi nhận khô tại một thời điểm, cả 4 thiếu `target`. Ba dòng `flood_label=0` trong `data/interim/label_reviews.csv` đều là `observed_partial`. [Quy tắc nhãn](../../didung-flood-ml/README.md#L129) yêu cầu quan sát đủ khung. Không cộng các bản dữ liệu chồng lặp.

**Đề xuất:** huấn luyện mô hình xếp hạng nơi có điều kiện giống các ca ngập đã ghi nhận. Điểm xếp hạng chỉ phục vụ rà soát, không phải xác suất, độ sâu hay kết luận có/không ngập. Chưa đủ nhãn cho bộ phân loại hai lớp. Không lấy nơi thiếu tin, mưa bằng 0, dự báo của V4 hoặc danh sách CSGT làm nhãn khô/ngập.

## Phạm vi và thiết kế

1. **V4.3–4.5 · Danh mục.** Lưu bản nguồn [Công an TP.HCM, 06/10/2026](https://congan.hochiminhcity.gov.vn/wps/portal/Home/trang-chu/noi-dung-chi-tiet/tin-chuyen-nganh/tin%2Bhoat%2Bdong/phong%2Bcsgt%2Bcanh%2Bbao%2B122%2Bdiem%2Bngap%2Bnuoc%2Btren%2Bdia%2Bban%2Btphcm?WCM_Page.CATP_Menu_TinTucChiTiet_Related=1), thời điểm và mã băm. Tách 83 mục mưa, 39 mục triều theo tiêu đề và dòng con; lưu nguyên văn, nguồn, hướng, địa giới, mốc. Đối soát tổng số, báo chênh lệch thay vì bù dòng. Hỗ trợ văn bản cùng cấu trúc. Dùng `read_roads`, `EvidenceLocator` và [nút OSM chung](https://wiki.openstreetmap.org/wiki/Node#Nodes_on_ways) để tìm giao lộ cùng mức và cắt đường liên tục giữa hai mốc. Giữ ID sáu hồ sơ V4. Địa danh, nhiều đáp án, thiếu mốc hoặc ngoài ranh TP.HCM cũ có trạng thái và lý do riêng. Không đoán tọa độ. Chỉ dùng hình học đã rà ở lớp dự báo.
2. **V4.6 · Ghép không gian.** Nối hình học với lưới, vùng IFS và địa hình V15; xuất nguồn của từng liên kết. Đoạn qua nhiều vùng tách ở ranh khi đủ bằng chứng, nếu không ghi thiếu. Liên kết lịch sử theo đúng phạm vi; giữ ngày xảy ra và ngày nguồn khả dụng. Không suy trạm đại diện từ khoảng cách.
3. **V4.7 · Local.** Lệnh cục bộ tạo bản kết quả có phiên và thời hạn cho `current`, `next`, `tomorrow` theo UTC+7. Dùng [Open-Meteo IFS Single Runs](https://open-meteo.com/en/docs/single-runs-api) theo từng vùng đã xác minh, lịch sử P90 và bản tin thủy văn đã rà. Tái dùng `assess`, Ridge V2 và điều kiện theo mùa V4.1. Tháng 12 chỉ dùng bản tin gốc cho vận hành. Phiên tải sau giờ chốt chỉ dùng hồi cứu, ghi rõ thời gian và tách khỏi dự báo hiện hành. Thiếu dữ liệu trả trạng thái chưa đủ, không tự chuyển demo. `NEXT_PUBLIC_FLOOD_MODE=local` chỉ cho dev; dùng API nội bộ có xác thực hiện tại, đọc file cố định của server, không cần khóa quản trị Supabase cho ngập. Giữ cấu trúc GeoJSON, ViewModel và giao diện V4.2 đã duyệt. Không đổi chế độ mặc định của nhóm.
4. **V5.0 thử nghiệm · Xếp hạng.** Dùng Python/NumPy hiện có. Chỉ nhận đoạn–khung có bằng chứng đường, giờ và hình học khớp; ghép về tập đoạn OSM độc lập với nhãn. Lưu lý do loại và mẫu số sau ghép. Mẫu nền là đoạn–khung trong vùng nghiên cứu có đủ đầu vào, không gán là khô. Học mô hình log-tuyến tính [presence–background](https://pmc.ncbi.nlm.nih.gov/articles/PMC4258396/) có phạt L2 cố định, chuẩn hóa trên tập học. Biến đầu vào: mưa dự báo 3 giờ, độ trũng tương đối, khoảng cách tới thủy hệ; tổng hợp địa hình theo chiều dài phần đường trong ô. Không dùng tên đường, số báo cáo hay nhãn V4 làm biến. Xuất hệ số, chuẩn hóa, danh sách khóa và GeoJSON xếp hạng riêng. Không tự nâng điểm xếp hạng thành cảnh báo Mapbox.
5. **V5.0 phân loại · Điều kiện mở.** Cần ngập và khô xác minh trên cùng đơn vị đoạn–khung 3 giờ, có nguồn, giờ, độ phủ, nhiều đợt độc lập ở cả tập học và tập đánh giá. Khi đạt điều kiện, huấn luyện logistic có phạt L2, đối chiếu V4 cùng phạm vi và báo số TP/FP/FN/TN, precision, recall theo đợt trước khi xét thay thế. Nếu thiếu trả `blocked_missing_labels` kèm kiểm kê, không sinh trọng số phân loại giả.

## Đánh giá và bàn giao

- Khóa đầu vào, loại trùng và chia theo thời gian, giữ nguyên cả đợt. Học tháng 9–10/2025, đánh giá tháng 11/2025. Không dùng danh mục 2026, dữ liệu sau thời điểm chốt hoặc Ridge học năm 2025 làm biến hồi cứu. Bản đồ OSM 2026 chỉ dùng tái dựng hình học, báo rõ sai lệch thời gian. Tách đoạn đã gặp và chưa gặp. Không có tập độc lập đủ điều kiện thì báo chưa đánh giá được.
- Trong cùng khung và tập ứng viên, báo số ca đã ghi nhận nằm trong 10% hạng đầu, mẫu số, xử lý đồng hạng theo tỷ lệ và so với chỉ xếp theo mưa. Báo riêng số ca ngoài phạm vi. Không suy độ chính xác toàn thành phố từ mẫu chỉ có ca ngập. Nếu không đủ mẫu ghép hoặc tối ưu không hội tụ thì dừng và ghi lý do.
- Bàn giao danh mục kiểm kê, bảng ghép, lệnh tái lập, mô hình nếu đủ điều kiện, kết quả local và báo cáo dưới `docs/reports/flood-watch-v5/`. Kiểm tra kiểu, lint, build và bộ kiểm tra sẵn có. Không thêm bộ test phần mềm.

## Tác động, rủi ro và hoàn tác

Giới hạn ở xử lý dữ liệu offline và chế độ dev của DiDung. Không đổi schema, auth, cron, nền tảng, UI hay phát hành Cloud. Bản V4 và dữ liệu gốc giữ riêng. Trở lại mode cũ và khởi động lại dev để hoàn tác. Nguồn 122 điểm có địa bàn ngoài ranh cũ; 122 mục không đồng nghĩa 122 ghim. Ít đợt, thiếu quan sát khô, thiên lệch báo chí và mùa ngoài tập học giới hạn suy rộng.

**Câu hỏi mở:** Nhóm có dữ liệu theo dõi đoạn đường liên tục đủ 3 giờ kèm thời gian, vị trí và nguồn để bổ sung không?
