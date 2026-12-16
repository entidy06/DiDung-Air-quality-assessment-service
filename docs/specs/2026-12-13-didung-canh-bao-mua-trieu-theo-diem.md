# DiDung · Dự báo đỉnh triều và cảnh báo theo điểm từng ngập

> **Cập nhật 13/12/2026 · [Bản đồ kết hợp V4.1 đã duyệt](2026-12-13-flood-watch-v4.md)** — Đề xuất nối Open-Meteo, Ridge V2, quy tắc theo đường, Supabase và lớp GeoJSON trên Mapbox. Xem [quy tắc](2026-12-13-flood-watch-v4/04-decision.md) và [bản vẽ](2026-12-13-flood-watch-v4/preview.html). V4.1 thay các mục 2, 3 và 5 cho bản thử theo điểm. Phần dưới lưu phạm vi ban đầu và kết quả hồi quy V1.

**V1 ngoại tuyến · Đã duyệt và triển khai ngày 13/12/2026.** Đã chạy đủ sáu module và chấm tháng 11/2025 một lần sau khi khóa lựa chọn. Kết quả tại Phú An và Nhà Bè cho thấy nên giữ bản tin gốc. [Báo cáo và số liệu](../reports/tide-d1-v1/README.md) · [Cách chạy](../../didung-flood-ml/README.md)

## Phạm vi đã duyệt

**Một mẫu** là một trạm và một ngày đích D. Chốt thông tin lúc 12:00 ngày D−1 theo giờ Việt Nam. Dự đoán sai số có dấu bằng đỉnh thực đo trừ đỉnh dự báo, cùng đơn vị mét. Cộng sai số dự đoán vào bản tin gốc. Mô hình chỉ hiệu chỉnh độ cao đỉnh lớn nhất trong ngày. Không suy ra giờ đỉnh, đường nào ngập hoặc độ sâu nước trên đường.

| Module và spec riêng | Đầu ra chính | Điều kiện chuyển bước |
|---|---|---|
| [01 · Làm sạch và ghép dự báo với thực đo](2026-12-13-tide-regression/01-clean-data.md) | Bảng sạch, nhật ký loại, báo cáo chất lượng | Giải trình toàn bộ 182 khóa dự kiến |
| [02 · EDA và kiểm tra độ đại diện](2026-12-13-tide-regression/02-eda.md) | Báo cáo Markdown, bảng và hình có diễn giải | Chỉ khám phá giá trị trên tập train |
| [03 · Feature engineering và chia theo thời gian](2026-12-13-tide-regression/03-features-split.md) | Ba đặc trưng, nhãn, danh sách khóa từng tập | Mọi thông tin học được phải có trước giờ chốt |
| [04 · Các chiến lược dự đoán sai số](2026-12-13-tide-regression/04-strategies.md) | Bốn chiến lược dùng chung giao diện | Không lấy nhãn tương lai, cùng tập chấm |
| [05 · Script điều phối và benchmark](2026-12-13-tide-regression/05-cli-benchmark.md) | Một script để chọn từng phương pháp hoặc so sánh | Khóa lựa chọn bằng validation trước khi mở tháng 11 |
| [06 · Đánh giá, xuất mô hình và bàn giao](2026-12-13-tide-regression/06-evaluation-export.md) | Bảng điểm, dự báo từng dòng, JSON và kết luận | Đối chiếu với dự báo gốc, giữ nguyên nếu chưa đủ bằng chứng |

**Phạm vi thực hiện** — Viết các module và script trong `didung-flood-ml/src/`, dùng hai Parquet có sẵn, chạy clean → EDA → features → benchmark → đánh giá cuối, lưu đầu ra có phiên bản và hướng dẫn tái lập. Dùng Python 3.12 và thư viện sẵn trong [requirements.txt](../../didung-flood-ml/requirements.txt). NumPy giải Ridge bằng Cholesky, không thêm scikit-learn. Đo fit và suy luận trên CPU. Không tạo bộ test phần mềm mới.

**Ngoài V1** — Các mục 2, 3 và 5 dưới đây giữ làm hướng nghiên cứu sau, gồm cảnh báo ngập theo điểm, tích hợp mưa, hiệu chỉnh từng đỉnh, thu thập nhãn mới và vận hành thực tế. Chưa thay đổi UI, API, database, cron, Jira, nguồn dữ liệu, dependency hay tiêu chí PA5. Không dùng kết quả một mùa để phát cảnh báo cho người dùng.

**Cách đọc** — Nếu thời gian ngắn, xem bảng trên, mục 4 và spec 05–06. Các quyết định về thời gian, mẫu số, cách chọn mô hình và trạng thái dữ liệu thiếu nằm trong từng spec. Nếu cần thay đổi hợp đồng đã duyệt, cập nhật spec trước khi sửa mã theo [AGENTS.md](../../AGENTS.md).

## 1. Quyết định và căn cứ

Tách hai câu hỏi có nguồn kiểm chứng khác nhau.

1. **Đỉnh triều tiếp theo tại trạm vào lúc nào, cao bao nhiêu?** Lấy dự báo từ bản tin, đối chiếu số đo công bố sau đó. Thử học phần sai số nếu đủ cặp.
2. **Tại địa điểm người dùng quan tâm, khi nào có điều kiện đáng lưu ý?** Ghép địa điểm đã được cảnh báo với mưa dự báo, bản tin thủy văn và thời gian hiệu lực. Nêu lý do và mức độ đầy đủ dữ liệu. Không suy diễn xác suất, độ sâu, thời điểm đường bắt đầu ngập hoặc khả năng lưu thông.

[Quy trình cũ](2026-12-06-hcm-cu-ra-ngap-ifs-truoc.md) ưu tiên vùng mưa IFS rồi chọn ô. Kết quả cục bộ trong thư mục [processed](../../didung-flood-ml/data/processed/) cho thấy ba phép kiểm khác nhau.

| Tệp | Quan sát | Hàm ý |
|---|---|---|
| hcm_old_3h_v3/quality_report.json | 92 ô–khung ngập thuộc 10 nhóm sự kiện, 0 khô, 5 chưa rõ | Hai đợt chiếm 54/92. Không thể coi mỗi ô là một đợt độc lập |
| hcm_old_zone_review_v15/quality_report.json | 80 ô–khung ngập, 11 nằm trong vùng được chọn, 0 vào danh sách ô ưu tiên | Cách chọn vùng rồi chọn ô làm mất ca đã biết. Đây là độ trùng với bằng chứng hiện có, không phải tỷ lệ phát hiện toàn thành phố |
| thanh_da_pilot_v2/quality_report.json | 342 cực trị thực đo Phú An và 343 Nhà Bè trong kỳ 01/09–30/11/2025 | Gồm cả đỉnh và chân. Cần lọc đỉnh, ghép đúng sự kiện và mốc dự báo trước khi đếm mẫu học |

Các bảng có mục tiêu, thời điểm dựng và cách lọc khác nhau. Không cộng số nhãn. Xem thêm [quy ước dữ liệu](../../didung-flood-ml/README.md). Không biến một khung không có tin báo, mưa bằng 0, ảnh khô tức thời hoặc điểm xếp hạng thấp thành nhãn khô ba giờ.

## 2. Phạm vi thử và lựa chọn dữ liệu

- Thử 6 vị trí, gồm 3 điểm mưa và 3 điểm triều trong địa giới TP.HCM cũ. Chọn đoạn đường có hai đầu rõ hoặc một giao lộ, ghi nguồn, ngày công bố, loại tác động, khoảng đường và tình trạng định vị. Giữ phạm vi không chắc chắn ở cấp khu vực. Không kéo kết luận cho cả phường.
- [CSGT TP.HCM ngày 06/10/2026](https://congan.hochiminhcity.gov.vn/wps/portal/Home/trang-chu/noi-dung-chi-tiet/tin-chuyen-nganh/tin%2Bhoat%2Bdong/phong%2Bcsgt%2Bcanh%2Bbao%2B122%2Bdiem%2Bngap%2Bnuoc%2Btren%2Bdia%2Bban%2Btphcm?WCM_Page.CATP_Menu_TinTucChiTiet_Related=1) phân nhóm 83 điểm mưa, 39 điểm triều. Ví dụ mưa tại ngã tư Bảy Hiền, triều tại bờ kè Lô F cư xá Thanh Đa và đoạn Trần Xuân Soạn từ Huỳnh Tấn Phát đến Lâm Văn Bền. Lọc địa giới và rà vị trí trước khi dùng. Danh sách là thông tin về nơi dễ bị ảnh hưởng, không chứng minh hiện trạng và không được dùng làm đầu vào giả định có sẵn năm 2025.
- Dùng [mã đọc bản tin hiện có](../../didung-flood-ml/src/hcm_old_tide.py) và [đọc quan trắc](../../didung-flood-ml/src/hcm_old_pilot_gauges.py) làm tài liệu đối chiếu. Trạm Phú An và Nhà Bè hiển thị độc lập. Chỉ gắn trạm với điểm khi có căn cứ thủy văn hoặc bản tin địa phương nêu rõ vùng ảnh hưởng. Trạm gần nhất theo đường thẳng chưa đủ căn cứ.
- Dùng lại 16 vùng mưa và [Open-Meteo Single Runs](https://open-meteo.com/en/docs/single-runs-api). IFS khoảng 9 km, chỉ mô tả bối cảnh vùng. Lưu thời điểm khởi tạo, khả dụng và giờ hiệu lực. Nếu chỉ có ước lượng độ trễ, ghi giả định và kiểm tra độ nhạy. Không lấy mưa sau giờ phát làm đầu vào.
- Địa hình, lớp phủ và khoảng cách sông rạch hỗ trợ rà vị trí. Không lấy mực nước trạm trừ trực tiếp cao độ ô để suy ra độ ngập đường. Chưa xác minh cùng mốc cao độ, liên thông, bờ bao, cống và thoát nước.

## 3. Thiết kế quyết định cho bản thử

Mỗi lần chốt phát thông tin cho hai khung ba giờ sắp tới theo giờ Việt Nam. Dùng các khung có sẵn khi chạy lại dữ liệu cũ. Nếu chạy trực tiếp, ghi rõ đầu và cuối từng khung. Giữ nguồn và giờ cập nhật riêng cho từng tín hiệu.

| Tình huống | Kết quả có thể đưa ra |
|---|---|
| Bản tin hiệu lực nêu đúng đoạn đường hoặc vùng | Trích nội dung cảnh báo có dẫn nguồn, thời gian và đúng phạm vi |
| Có điểm nhạy triều, trạm liên quan được xác nhận và đỉnh chạm cấp báo động trong khung | Nêu cấp tại trạm, giờ dự kiến và lý do theo dõi điểm. Giữ nhãn nhận định của DiDung riêng với cảnh báo chính thức |
| Điểm nhạy mưa, dự báo mưa đáng chú ý tại vùng | Nêu tổng mưa dự báo và khung giờ. Chỉ gọi là tín hiệu thử nghiệm nếu dùng quy tắc nội bộ |
| Hai tín hiệu cùng phù hợp với địa điểm và thời gian | Nêu cả hai nguyên nhân. Không bắt buộc có cả hai mới hiển thị |
| Chỉ có số liệu trạm mà chưa xác minh liên hệ với đường | Hiển thị riêng bối cảnh trạm. Không gán cảnh báo triều cho đường |
| Nguồn lỗi, cũ hoặc thiếu | Giữ nguồn hợp lệ, đánh dấu phần thiếu. Không có cực trị trong khung không đồng nghĩa nước thấp |
| Không có tín hiệu theo quy tắc | Ghi “Chưa ghi nhận tín hiệu theo tiêu chí đang dùng”, không kết luận đường khô hay an toàn |

**Ngưỡng thí điểm.** Đọc cấp báo động theo đúng trạm và bản tin. [Bản tin ngày 03/11/2026](https://www.phongchonglutbaotphcm.gov.vn/phocadownload/2026/11-2026/HCMC_TVHN_20261103.pdf) ghi 1,40 / 1,50 / 1,60 m cho Phú An và Nhà Bè. Đây là cấp tại trạm. Với mưa, ưu tiên cảnh báo đúng địa bàn của cơ quan chuyên môn. Khi chỉ có dự báo số, thử ngoại tuyến phân vị 90 của tổng mưa ba giờ trên các khung có mưa trước thời điểm chốt, cùng vùng và mùa. So sánh phân vị 85, 90, 95 theo số khung bị gắn cờ. Nếu lịch sử mỏng hoặc phân vị không ổn định, chỉ hiển thị số mm. Các phân vị này là giả thuyết để đo mức độ thường xuyên, không phải ngưỡng ngập hay tiêu chuẩn cảnh báo chính thức.

## 4. Hiệu chỉnh đỉnh triều ngày mai bằng hồi quy

- **Dữ liệu.** Kiểm kê sơ bộ có 179/182 khóa trạm–ngày ghép được, 171 khóa có dự báo phát D−1, 150 khóa có hai đỉnh ở mỗi phía, trải trên 77 ngày. Đây là số trước làm sạch, không phải chỉ tiêu phải đạt. Loại ngày chỉ có một đỉnh có thể gây thiên lệch. Bắt buộc báo số bị loại và độ phủ từng trạm.
- **Đầu vào.** Dùng chung hai trạm với ba biến gồm đỉnh dự báo cao nhất, mã trạm và chênh lệch hai độ cao đỉnh dự báo. Không dùng nhãn ngập hoặc mực nước thực đo ngày D làm feature.
- **So sánh.** M0 giữ bản tin gốc, M1 dùng trung vị sai số theo trạm, M2 hồi quy tuyến tính bình phương tối thiểu (OLS), M3 Ridge với α thuộc {0,01, 0,1, 1, 10, 100}. Cùng mẫu đánh giá và quy ước đơn vị. Số liệu bấm giờ giả lập trước đây không phải kết quả train thật.
- **Chia thời gian.** Train 01–29/09, validation 01–30/10, đánh giá cuối 01–30/11/2025. Để riêng 30/09 và 31/10 vì kết quả thực đo của ngày đó chưa được công bố khi phát dự báo đầu tập sau. Refit trước tháng 11 được dùng lại 30/09 nếu đã có nhãn lúc chốt. Mọi mốc kiểm tra theo ngày công bố thực tế. V1 dùng một lần chia cố định để tiết kiệm thời gian, chưa tuyên bố kiểm chứng qua các mùa hoặc các đợt triều độc lập.
- **Quyết định.** Chọn theo MAE trên validation, so RMSE, thời gian và sai lệch cấp trạm. Khóa phương pháp trước khi xem kết quả cuối. Nếu kết quả không cải thiện ổn định, giữ bản tin gốc. Không dùng tháng 11 để chỉnh lại alpha hay đổi mô hình thắng cuộc.

**Ví dụ minh họa ghép cùng ngày, không thuộc thí nghiệm ngày mai.** [Bản tin 09:10 ngày 23/10/2025](https://phongchonglutbaotphcm.gov.vn/phocadownload/2025/10-2025/HCMC_TVHN_20251023%20%281%29.pdf) dự báo đỉnh chiều Phú An 1,65 m lúc 18:30. [Bản tin 24/10](https://www.phongchonglutbaotphcm.gov.vn/phocadownload/2025/10-2025/HCMC_TVHN_20251024.pdf) ghi thực đo 1,77 m lúc 18:00. Dự báo thấp hơn 12 cm và muộn 30 phút. [PC07 ghi nhận ngập ở Bình Quới](https://pccc-congan.hochiminhcity.gov.vn/w/tphcm-canh-sat-dam-nuoc-cong-nguoi-di-chuyen-do-dac-vuot-trieu-cuong-2) cùng buổi tối. Ghi nhận này không chứng minh quan hệ nhân quả hay độ trễ cố định đến đường.

## 5. Đánh giá và tích lũy nhãn sau này

- Đánh giá dự báo trạm độc lập với cảnh báo đường. Với năm 2025, chỉ dùng thông tin địa điểm đã có trước ngày đánh giá, hoặc gọi đó là minh họa hồi cứu. Giữ các đợt cùng sự kiện trong cùng tập. Báo riêng số đợt có ghi nhận được cảnh báo trước và số giờ báo trước khi thời điểm bắt đầu đủ rõ. Giờ đăng báo hay giờ nhận cuộc gọi không mặc định là giờ bắt đầu ngập.
- So mưa riêng, triều riêng và kết hợp trên cùng địa điểm, kỳ và độ phủ nguồn. Ghi thêm số giờ bị cảnh báo trên mỗi điểm mỗi tuần, số khung thiếu nguồn. Chưa có dữ liệu âm đại diện thì không ước lượng tỷ lệ báo sai, xác suất ngập hoặc độ chính xác toàn thành phố.
- Lập lịch quan sát cố định ở các điểm được phép, gồm cả lúc có và không có tín hiệu. Ghi thời gian, đoạn quan sát được, trạng thái ngập, khô hay không rõ, nguồn, chất lượng và người kiểm tra. Không yêu cầu ai đi vào khu vực nguy hiểm. Tránh lưu ảnh định danh.
- Nếu chỉ có ảnh tại một thời điểm, lưu nhãn điểm–thời điểm riêng. Muốn xác nhận khô suốt ba giờ cần chuỗi đủ phủ hoặc nhật ký vận hành phù hợp. Chỉ cân nhắc mô hình phân loại khi có đủ hai trạng thái qua nhiều đợt độc lập và đánh giá được trên đợt chưa dùng để chọn quy tắc.

## 6. Tác động, giới hạn và quyết định

**Đầu ra V1** — Tệp có thể chạy lại ngoại tuyến, dữ liệu sạch và giải trình loại mẫu, EDA, bảng đặc trưng, so sánh sai số và tốc độ, kết luận cùng mô hình ứng viên nếu đủ điều kiện. Lưu riêng mỗi lần chạy. Có thể bỏ qua thư mục kết quả mới để quay lại quy trình cũ.

**Rủi ro còn lại** — Nguồn chỉ có ba tháng, hai trạm cùng chịu tác động theo thời gian. Chỉ giữ đủ hai đỉnh có thể bỏ qua ngày hợp lệ khác. Giờ in trên bản tin là đại diện cho lúc khả dụng, chưa xác minh được độ trễ công bố trên web. Đầu ra dùng cho nghiên cứu.

**Quyết định** — Đã duyệt đủ sáu module và một lần chấm tháng 11. Các quyết định về sáu điểm ngập, trạm liên quan và tích hợp web thuộc giai đoạn sau.
