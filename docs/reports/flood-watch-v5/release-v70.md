# FloodNet V7.0 · Bản đồ xếp hạng thử nghiệm PA5

Ngày 16/12/2026 · [Đặc tả đã duyệt](../../specs/2026-12-16-flood-v7.md) · [Bản vẽ](../../specs/2026-12-16-flood-v7.html) · [Bảng theo tháng](summary-v68.csv) · [SHA-256](manifest-v68.json)

## Chế độ bản đồ V7

[Đồng bộ demo, local, live](../../specs/2026-12-16-flood-mode-parity.md). Đặt `NEXT_PUBLIC_FLOOD_MODE` trước khi chạy dev hoặc [trước khi build](https://nextjs.org/docs/app/guides/environment-variables). Mở `/app#app-map` sau khi đăng nhập. Cả ba chế độ có cùng công cụ tìm khu vực, GPS, hai khung và cụm.

- `demo`: thử tìm **Sài Gòn**. Hai khung minh họa 12–15h và 15–18h ngày 09/11/2026. Các ước tính giả lập chỉ dùng cho giao diện. Bốn đoạn mẫu lấy tọa độ V7 và nguyên nhân lịch sử theo ID trong chỉ mục IRD. Không gọi API ngập.
- `local`: Trend thật khi phát triển. `live`: cùng nguồn và điều kiện kiểm tra, kể cả khi chạy bản build. API live chỉ mở thêm truy vấn Trend gần tâm sau đăng nhập. Giữ giao thức V4.1 cho client cũ.
- Máy chủ live cần quyền đọc `didung-flood-ml/reports/flood-watch-v5/v70/` và `v62/forecasts/<ngày>/freeze.json` từ cùng thư mục `flood-watch-v5/`, tương đối với thư mục chạy Next.js. Kho này do lịch V7 cập nhật, [không đóng gói cây nghiên cứu](https://nextjs.org/docs/app/api-reference/config/next-config-js/output) vào bản phát hành. Nếu thiếu phiên, live báo thiếu dự báo. Chỉ đổi biến trên máy khác không chuyển kho phiên qua đó.
- Kiểm tra: `FLOOD_E2E=demo npx playwright test -g 'Flood V7'`, thay `demo` bằng `live` hoặc `local` để kiểm hai chế độ còn lại. Chạy lần lượt, tắt dev cùng thư mục trước ca `local`. Dùng Supabase giả lập, nền bản đồ trống, phản hồi mẫu cho UI; kiểm riêng API Trend bằng phiên khả dụng tại máy.

## Chạy tại máy

1. Dùng kho dữ liệu đã tải, môi trường `.venv` và `v58-runtime` như [V6.3](daily-v63.md). `npm run flood:daily` chạy một lượt V6.3, sau đó [xuất V7](../../../didung-flood-ml/src/flood_map_v70.py). `-- --prepare` vẫn chuyển cho bộ chuẩn bị PCA V6.3. Không chạy huấn luyện khi mở bản đồ.
2. `NEXT_PUBLIC_FLOOD_MODE=local` trong `.env.local`, chạy `npm run dev`, đăng nhập, mở `http://localhost:3000/app#app-map`, chọn **Nguy cơ ngập**. [Tìm khu vực](../../specs/2026-12-16-location-search.html) (ví dụ `binh thanh`), chọn gợi ý hoặc bấm **Dùng vị trí của tôi** để dùng GPS. Chọn khung hiện tại hoặc kế tiếp, bấm cụm trên bản đồ để xem chi tiết.
3. Timer [V6.3](daily-v63.md) giữ lịch cũ, service đã trỏ đến bước xuất V7. Trên máy đã liên kết template cũ, nạp lại bằng `systemctl --user daemon-reload`. Máy phải hoạt động và nguồn phải về trước khung. Xem `systemctl --user list-timers --all 'didung-flood-v63*'`. Quay lui: dùng V5.3 và gọi thẳng `didung-flood-ml/.venv/bin/python didung-flood-ml/src/flood_daily_v63.py` thay trình xuất V7 trong service, nạp lại systemd.

`GET /api/map/flood?ranking=1&model=trend&nearby=1&window=current` dùng cho local và live, yêu cầu đăng nhập. API kiểm đủ 25.681 đoạn rồi chỉ trả ước tính chưa làm tròn **từ 30% trở lên**. Trình duyệt lọc 10 km, không gửi tọa độ thiết bị đến API ngập. Cả 7 khung hợp lệ ngày 16/12/2026 đều trả `items: []` vì mức cao nhất toàn mạng là 2,00735%. Khi đó [bản đồ theo cụm](../../specs/2026-12-16-flood-areas.html) chỉ hiện nền và vị trí. Khi có kết quả, chọn cụm để xem đoạn có mức cao nhất. Điểm đại diện là điểm trên đoạn gần tâm đã chọn nhất; vòng màu không phải ranh giới ngập. Màu [nội suy](https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/Values/color_value/color-mix) xanh lá (30%), vàng (65%), đỏ (100%) theo ước tính, không phụ thuộc mật độ đường. [Mapbox Marker](https://docs.mapbox.com/mapbox-gl-js/api/markers/).

Khi tìm theo danh mục, thêm `&locationId=<UUID>` để lấy tâm và trạng thái có đoạn dự báo trong 10 km. Đối chiếu [168 tọa độ seed](../../../supabase/migrations/20261022170757_seed_locations_hcmc.sql) với hình học V7: 124 tâm có ít nhất một đoạn, 44 tâm không có đoạn. Đây là phạm vi quanh điểm đại diện, không phải mức phủ toàn địa giới. Tìm [không dấu](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/String/normalize) vẫn tách Thanh An và Thạnh An theo ID; [bàn phím](https://www.w3.org/WAI/ARIA/apg/patterns/combobox/) dùng ↑/↓, Enter và Escape.

`decision` dùng đổi khung; `ready_ict` là lúc lưu phiên thực tế, có thể sau nửa đêm. Kiểm khóa phiên, trọng số, mạng, giờ chốt, thứ hạng và cộng Shapley trước xuất. Máy chủ đọc `v70/roads.json` WGS84 (~12 MiB, dùng chung), `v70/<ngày>/manifest.json` và `<slot>.json` (~19 MiB cho 7 khung). API kiểm hash hình học khi nạp, hash phiên và tệp khung khi đọc. Bản 16/12 dùng mã đóng băng cũ, chỉ chấp nhận đúng SHA-256 `freeze.json` đã khóa. Thiếu, trễ hoặc sai hash trả `null`. Không ghi Supabase Local hay Cloud.

**Kiểm tra bộ lọc 10 km sau khi bỏ Top 1%:** Khung 06–09h ICT 16/12/2026, ba tâm mẫu (kinh độ, vĩ độ) `(106.7, 10.78)`, `(106.59743, 10.70286)`, `(106.8, 10.85)` cho 16.761, 6.520 và 5.007 đoạn, khớp số lượng khi tính độc lập bằng GeoPandas trên Parquet gốc. Đây là số đoạn có dự báo, không phải số đoạn ngập thực tế. Nguồn: [Geolocation](https://developer.mozilla.org/en-US/docs/Web/API/Geolocation/getCurrentPosition), [PROJ](https://proj.org/en/stable/operations/projections/aeqd.html), [Turf](https://github.com/Turfjs/turf/blob/master/packages/turf-helpers/index.ts), [Mapbox](https://docs.mapbox.com/mapbox-gl-js/example/fitbounds/), [React](https://react.dev/learn/manipulating-the-dom-with-refs), [WAI-ARIA](https://www.w3.org/WAI/ARIA/apg/patterns/listbox/).

**Ước tính chưa hiệu chỉnh:** `rawEstimate = 1 / (1 + exp(-logit))`, với `logit = -9.06700611114502 + spatial + rain + hydro + clock`. So với 179.767 logit gốc, sai khác tuyệt đối tối đa 3,56 × 10⁻¹⁵. Ước tính phụ thuộc giả định π=0,001, không dùng làm tần suất ngập thực tế hoặc kết luận an toàn. Xem [sigmoid](https://docs.pytorch.org/docs/stable/generated/torch.nn.Sigmoid.html) và [hiệu chỉnh xác suất](https://scikit-learn.org/stable/modules/calibration.html).

**Lịch sử:** Hardy, Sebastien & Radziute, Gintaré (2026), [Historical database of urban flooding in Ho Chi Minh City, Vietnam (2002–2026)](https://doi.org/10.23708/8Y16HU), DataSuds, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Chạy `didung-flood-ml/.venv/bin/python didung-flood-ml/src/flood_details_v70.py` để tái tạo [chỉ mục](../../../src/lib/flood/trend-details.json). Dùng FID GeoPackage vì `Obs_239` trùng. Lọc điểm cấp đường, khớp tên sau chuẩn hóa và [khoảng cách](https://geopandas.org/en/stable/docs/reference/api/geopandas.GeoSeries.distance.html) ≤ 100 m. Có 270/425 điểm ghép được, một điểm có thể gần nhiều đoạn cùng tên. Trong 304 đoạn có lịch sử, 134 chỉ có mưa, 94 chỉ có triều cường, 76 có cả hai (cùng hoặc khác đợt). Đây là thông tin lịch sử có sai số vị trí, không phải nguyên nhân dự đoán cho khung hiện tại. Không đưa IRD vào mô hình.

**Đối chiếu 16/12:** lượt tự động 08:10:23 của V6.3 thành công; đã chạy trực tiếp service sau cập nhật V7 lúc 08:34. Phiên 01:23:14 ICT đủ 7 khung từ 03:00. Khớp 179.767/179.767 khóa, tên đường và hạng; sai khác tuyệt đối lớn nhất khi xuất đóng góp sang JSON dưới 9 × 10⁻¹⁶. Khung 00–03h trả trống kể cả khi chọn từ tối hôm trước. Đọc được khung kế tiếp và tìm `duong pham huu lau` qua Model. API chưa đăng nhập trả 401. Chưa kiểm trực tiếp UI đã đăng nhập, lượt tự tải ngày mới hoặc nguồn gián đoạn.

## V6.4–V6.8 · Kết quả offline

Tái lập từ gốc repo: `OPENBLAS_NUM_THREADS=1 didung-flood-ml/reports/flood-watch-v5/v58-runtime/bin/python didung-flood-ml/src/flood_review_v68.py`. [Mã phân tích](../../../didung-flood-ml/src/flood_review_v68.py) tạo `didung-flood-ml/reports/flood-watch-v5/v68/`; chạy lại đối chiếu 11 tệp và manifest, không ghi đè.

- **V6.4:** 5.043 ứng viên Phú An, 243 Nhà Bè, 0 xác minh. Loại Cầu Kinh Hóc Môn khỏi đối chiếu quận 7. Sáu cống chưa xác nhận hệ tọa độ, hai thiếu tọa độ. Chưa gán lưu vực, cống hay trạm cho đoạn. Với 1.392 hàng học và 2.384 hàng ngoài kỳ đủ dữ liệu, MSE tái tạo chuẩn hóa ngoài kỳ: PCA 0,64085; AE 0,64344 / 0,59034 / 0,64227 theo seed 17/29/43. Hai trong ba seed kém PCA. Giữ PCA; phép đo này không đánh giá ngập.
- **V6.5:** `positive.csv` gồm 40 P học 09–11/2025 và 22 P hồi cứu từ [V6.0](evidence-v60.csv) và [V6.1](evidence-v61.csv). Mã ca có tiền tố nguồn, tránh trùng `P05`; loại hai ca V6.0 suy giờ. Chưa có nhãn mới. 14 ghi nhận khô yếu không đạt Negative, 448 lượt [khảo sát](survey-v62.md) vẫn đang chờ tại mốc chốt. Nền học gồm toàn bộ 18.695.768 đoạn–khung, kể cả 40 P.
- **V6.6–6.7:** 10D tách giờ khỏi thủy văn, không có chiều triều/cống chưa xác minh. 7 cấu hình × 3 seed, 4.200 bước Adam, π giả định 0,001. Mô hình `split10` có một lớp ẩn 4 nút; `wide10` 8 nút; `deep10` 8 và 4 nút; `drop10` 4 nút, dropout 20%. Ba cấu hình bỏ giờ, thủy văn hoặc cả hai. Giữ trọng số riêng. Runoff thiếu toàn bộ từ 06–11/2026; mặt nạ thiếu không khôi phục thông tin đã mất.
- **V6.8:** 22 ca thuộc 13 đợt, 6 tháng có ca; 858 hàng thứ hạng (13 phương pháp × 3 phép so × 22), 220 giải thích Shapley trên logit. Phát lại đúng 204 cặp hạng và đồng hạng V6.1. Không có nhãn đại diện hai lớp, prior thực, tập hiệu chỉnh hay kiểm định độc lập. Chặn hiệu chỉnh và chỉ số phân loại, giữ `probability=null`, `cause=null`.

### Tỷ lệ đối tượng xếp trước ca ngập, trung bình đều theo đợt

Thấp hơn tốt hơn. So sánh các đoạn cùng khung, các khung cùng đoạn trong tháng, rồi các ngày cùng giờ cùng đoạn trong tháng. Đồng hạng chia đều. Các đối tượng so sánh chưa biết nhãn.

| Phương pháp | Đoạn | Khung | Ngày cùng giờ |
|---|---:|---:|---:|
| Tĩnh | 2,34% | 50,00% | 50,00% |
| IFS | 51,50% | 37,49% | 42,92% |
| E4-refit | 2,39% | 19,92% | 41,91% |
| Trend | 2,38% | 19,48% | 41,66% |
| split10 | 3,28% | 16,28% | 35,68% |
| wide10 | 2,51% | 15,48% | 40,96% |
| deep10 | 8,62% | 23,27% | 47,95% |

`split10` đạt top 10% theo đoạn/khung/ngày cùng giờ ở 20/22, 10/22, 3/22 ca; Trend đạt 22/22, 6/22, 3/22. Tĩnh cũng đạt 22/22 theo đoạn. Không ứng viên mới nào vượt cả tĩnh và IFS trên cả ba phép so gộp. Mẫu báo chí đã xem có thiên lệch; không dùng kết quả này để thay Trend hoặc tuyên bố độ chính xác. Bước cần dữ liệu thực: quan sát độc lập, giữ cả lượt mất quan sát và khoảng gián đoạn, xác nhận khô toàn đoạn đủ 180 phút.

Nguồn kỹ thuật: [nnPU](https://arxiv.org/abs/1703.00593), [PyTorch Sequential](https://docs.pytorch.org/docs/2.9/generated/torch.nn.Sequential.html), [Adam](https://docs.pytorch.org/docs/2.9/generated/torch.optim.Adam.html), [NumPy SVD](https://numpy.org/doc/stable/reference/generated/numpy.linalg.svd.html), [pandas](https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.merge.html), [GeoPandas](https://geopandas.org/en/stable/docs/reference/api/geopandas.GeoDataFrame.to_crs.html), [Python](https://docs.python.org/3/library/tempfile.html), [systemd](https://www.freedesktop.org/software/systemd/man/latest/systemd.service.html), [Next.js](https://nextjs.org/docs/app/getting-started/route-handlers), [Node.js](https://nodejs.org/docs/latest-v22.x/api/crypto.html), [React](https://react.dev/reference/react/useState), [MDN](https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/Properties/box-shadow).
