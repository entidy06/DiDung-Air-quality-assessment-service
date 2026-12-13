# 01 · Danh mục điểm và bằng chứng

[Tổng quan](../2026-12-13-flood-watch-v4.md) · Đã duyệt

## Sáu ứng viên trong TP.HCM cũ

[Thông tin CSGT TP.HCM ngày 06/10/2026](https://congan.hochiminhcity.gov.vn/wps/portal/Home/trang-chu/noi-dung-chi-tiet/tin-chuyen-nganh/tin%2Bhoat%2Bdong/phong%2Bcsgt%2Bcanh%2Bbao%2B122%2Bdiem%2Bngap%2Bnuoc%2Btren%2Bdia%2Bban%2Btphcm?WCM_Page.CATP_Menu_TinTucChiTiet_Related=1) chia 122 vị trí thành 83 điểm liên quan mưa và 39 điểm liên quan triều. Chọn thử sáu địa điểm có mốc mô tả cụ thể, ba từ mỗi nhóm. Tên rút gọn dưới đây phục vụ đối chiếu. Tọa độ, vùng IFS và trạm đại diện đều chờ rà soát.

| Mã | Phạm vi đề xuất | Nhóm ban đầu | Căn cứ cần rà thêm |
|---|---|---|---|
| R1 | Ngã tư Bảy Hiền | Mưa | Phạm vi giao lộ, không gán cho các tuyến nối dài |
| R2 | Nút Mai Chí Thọ – Tố Hữu | Mưa | Phân biệt với các điểm khác trên Mai Chí Thọ |
| R3 | Nút Huỳnh Tấn Phát – Phú Thuận | Mưa | Ứng viên đối chiếu thêm triều theo quan sát năm 2025 |
| T1 | Kè cạnh lô F, khu cư xá Thanh Đa | Triều | Tách khỏi hẻm 178 và các đoạn khác của Bình Quới |
| T2 | Trần Xuân Soạn giữa hai đường Lâm Văn Bền và Huỳnh Tấn Phát | Triều | Rà hai đầu đoạn và vị trí từng quan sát |
| T3 | Nút Nguyễn Thị Thập – Tân Mỹ | Triều | Tránh nhầm nút giao Lê Văn Lương |

R3 là nơi đáng kiểm tra khả năng phối hợp hai tín hiệu. [Hồ sơ HOT-1107-HTP](../../../didung-flood-ml/config/hcm_old_tidal_hotspots_public_2025.json) và [bài ghi nhận ngày 07/11/2025](https://tuoitre.vn/nld/trieu-cuong-dang-cao-nhieu-tuyen-duong-tp-hcm-ngap-sau-196251107203504968.htm) cung cấp đầu mối về một đợt triều. Không chuyển giờ ghi ở Trần Xuân Soạn sang R3. Chưa có cơ sở gán trạm Nhà Bè cho giao lộ chỉ nhờ bài này. Với T1, [hồ sơ Thanh Đa](../../../didung-flood-ml/config/thanh_da_pilot_evidence.json) cũng cần phân biệt đúng đoạn.

## Hồ sơ phải có sau triển khai

- Lưu mã ổn định, tên, loại hình học, giao lộ hoặc hai đầu đoạn, địa giới, nguồn, ngày công bố, phạm vi, loại chứng cứ, người rà, ngày rà, phiên bản và trạng thái. Phân biệt được cảnh báo, từng quan sát ngập và xác nhận hiện tại.
- Xác minh riêng từng thuộc tính gồm vị trí, nhạy mưa, nhạy triều, vùng mưa và cặp trạm–điểm. Nhạy mưa và nhạy triều có thể cùng đúng khi từng loại có bằng chứng riêng. Giá trị chưa xác nhận giữ là chưa biết.
- Xác định vùng mưa qua lớp tra cứu ô–vùng của dự án sau khi định vị. Nếu đường qua nhiều vùng thì tách đoạn được kiểm chứng hoặc hiển thị riêng từng vùng. Không chọn vùng mưa lớn nhất thay cho cả đoạn.
- Cặp trạm–điểm phải có bằng chứng nêu rõ trạm hoặc liên hệ thủy văn được rà, kèm tài liệu, phạm vi và ngày hiệu lực. Khoảng cách, tên quận, trùng thời gian hoặc cùng đợt ngập không tự tạo liên hệ. Thiếu bằng chứng thì chỉ hiển thị trạm riêng.
- Không lấy đợt đang chấm làm đầu vào để xác lập chính điểm đó. Với quyết định lịch sử tại T, dùng chứng cứ có trước hoặc đúng T. Nếu chỉ biết ngày công bố, coi là khả dụng từ 00:00 ngày hôm sau theo giờ Việt Nam. Danh mục CSGT năm 2026 chỉ hỗ trợ chọn điểm minh họa cho 2025.

**Nghiệm thu** — Sáu hồ sơ đều có trạng thái và nguồn, kể cả khi chưa thể bật tín hiệu. Bảng công bố ghi rõ điểm đủ điều kiện nào, thời gian nào và căn cứ. Không xuất tọa độ tự đoán.

## Định vị phục vụ bản đồ V4.1

Đã đối chiếu tên đường và ID nút chung trong `didung-flood-ml/data/raw/osm/hcm_old_roads.overpass.json`, bản dữ liệu 01/06/2026 08:52:28 UTC. Nguồn [© OpenStreetMap contributors, ODbL](https://www.openstreetmap.org/copyright). Tọa độ dưới đây là ứng viên hình học theo thứ tự kinh độ, vĩ độ. Cần rà hiện trường hoặc nguồn mô tả phạm vi trước khi xuất bản. Ngày của bộ đường cũng phải được ghi khi đánh giá hồi cứu.

| Điểm | Hình học tìm thấy | Việc cần xác nhận |
|---|---|---|
| R3 | [Nút 1768341197](https://www.openstreetmap.org/node/1768341197) tại [106.7319535, 10.7307983], cùng hai tên đường | Có nhiều nút thuộc hai chiều, gồm 2304474790 và 2345118592. Chọn một ghim đại diện đã rà cho cả nút giao |
| T3 | [Nút 2304554792](https://www.openstreetmap.org/node/2304554792) tại [106.7183624, 10.7381708] | Đối chiếu nút 2345127334 ở chiều còn lại, tránh hai ghim trùng |
| T2 | Từ [nút 366466532](https://www.openstreetmap.org/node/366466532) tại [106.7158332, 10.7518694] đến [nút 1767857978](https://www.openstreetmap.org/node/1767857978) tại [106.7212772, 10.7558794] | Cắt đúng phần đường nằm giữa Lâm Văn Bền và Huỳnh Tấn Phát, kiểm tra đoạn thay đổi tên hoặc cầu |
| R1, R2, T1 | Chưa chốt hình học | Rà thủ công phạm vi. Chỉ giữ tên trong danh mục chờ |

Chuỗi way ứng viên cho T2 theo thứ tự là 1218673270 (cắt tại nút đầu), 1294874724, 1267828446, 718322231, 1267582544, 395926804, 1267582546 và 1267582545. Đảo hướng từng phần để khớp nút, bỏ đỉnh lặp ở mối nối, giữ các đỉnh uốn. Chỉ vẽ đoạn khi liên tục, đúng tên, cùng mức đường và đúng ranh bằng chứng. Nếu thiếu một phần, không nối thẳng hai đầu.

Mỗi phiên địa điểm có tên hiển thị, tên đường chính, giao lộ hoặc hai mốc, hình học WGS84, điểm neo nằm trên hình học, mã nguồn OSM, ngày rà và mã vùng. Không dùng tâm phường, tọa độ trạm hoặc tâm lưới làm điểm ngập. Khi một đoạn đi qua nhiều vùng, chia thành các đoạn con có ID riêng trước khi đánh giá. Kiểm tra trùng tên ở các địa bàn, giao cắt khác cao độ, đảo kinh/vĩ, dữ liệu ngoài ranh. Không geocode lại ở trình duyệt.
